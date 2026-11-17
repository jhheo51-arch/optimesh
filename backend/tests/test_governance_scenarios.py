"""Five BA baselines through authenticated in-process FastAPI and durable Mock SQLite.

These are characterization tests, not native checkbox/Reject/browser execution.
The explicit rule planner accepts ``fix all`` / ``fix ids: ...``, not semantic AI.
"""
from collections import Counter
from copy import deepcopy
from datetime import datetime
import json
import secrets
from uuid import UUID, uuid4

from fastapi.testclient import TestClient
import pytest

from app.api import create_app
from app.auth import Settings, issue_local_token
from app.adapters.mock_adapter import MockSandboxAdapter
from app.integration import IntegratedStore

# Independent contract oracle; the actual fixture is provisioned by Store, not here.
EXPECTED = {
    'pr-1': ('github', 'Medium', 'GitHub stale PR', {'closed': False}, {'closed': True}),
    'pr-2': ('github', 'Medium', 'GitHub stale PR', {'closed': False}, {'closed': True}),
    'table-1': ('supabase', 'Critical', 'Supabase table without RLS', {'rls': False}, {'rls': True}),
    'table-2': ('supabase', 'Critical', 'Supabase table without RLS', {'rls': False}, {'rls': True}),
    'page-1': ('notion', 'Medium', 'Notion page without owner', {'owner': None}, {'owner': 'sandbox-owner'}),
}
TABLE_ORDER = {
    'workspaces': 'id', 'execution_plans': 'id', 'audit_logs': 'id',
    'optimesh_resources': 'workspace_id,id', 'optimesh_control': 'plan_id',
}


class _Scenario:
    def __repr__(self):
        return '<isolated authenticated Mock fixture; private identity omitted>'

    def __init__(self, app, client, settings, owner_id, workspace_id):
        self.app, self.client, self.settings = app, client, settings
        self.store, self.owner_id, self.workspace_id = app.state.store, owner_id, workspace_id

    def post(self, path, body, role='ADMIN'):
        # Token exists only in this local request. Never include it in assert text.
        return self.client.post('/api/v1/' + path, json=body, headers={
            'Authorization': 'Bearer ' + issue_local_token(self.settings, self.owner_id, role),
        })

    def ok(self, path, body, role='ADMIN'):
        response = self.post(path, body, role)
        assert response.status_code == 200, f'{path}: unexpected HTTP {response.status_code}'
        return response.json()

    def scan(self, role='ADMIN'):
        return self.ok('scan', {'workspace_id': self.workspace_id}, role)

    def plan(self, prompt='fix all', role='ADMIN'):
        return self.ok('plan', {'workspace_id': self.workspace_id, 'user_prompt': prompt}, role)

    def approve(self, plan, selected, role='ADMIN'):
        return self.ok('plan/' + plan['plan_id'] + '/approve', {
            'approved_item_ids': selected, 'actor_role': role,
        }, role)

    def state(self):
        # Static internal table names, never client-provided SQL. Read-only observation.
        with self.store.tx() as db:
            return {table: [dict(row) for row in db.execute(
                f'SELECT * FROM {table} ORDER BY {order}').fetchall()]
                for table, order in TABLE_ORDER.items()}

    def resources(self):
        return {row['id']: json.loads(row['metadata']) for row in self.state()['optimesh_resources']}

    def records(self, plan_id):
        state = self.state()
        plan = next(row for row in state['execution_plans'] if row['id'] == plan_id)
        control = next(row for row in state['optimesh_control'] if row['plan_id'] == plan_id)
        return plan, control, json.loads(control['data'])


@pytest.fixture
def scenario(tmp_path, monkeypatch):
    monkeypatch.setenv('OPTIMESH_PLANNER_MODE', 'rule')
    settings = Settings(auth_mode='local', database=str(tmp_path / 'governance.sqlite'),
                        local_secret=secrets.token_urlsafe(48))
    app = create_app(settings)
    owner_id, workspace_id = str(uuid4()), str(uuid4())
    app.state.store.create_workspace(owner_id, workspace_id)
    assert isinstance(app.state.store, IntegratedStore) and not app.state.store.pg
    assert app.state.store.scopes == {'PM': {'notion'}, 'DEV': {'github', 'supabase'},
                                     'ADMIN': {'github', 'supabase', 'notion'}}
    with app.state.store.tx() as db:
        assert isinstance(app.state.store.registry.resolve(app.state.store, db, workspace_id), MockSandboxAdapter)
    with TestClient(app, client=('127.0.0.1', 17004)) as client:
        yield _Scenario(app, client, settings, owner_id, workspace_id)


def _assert_initial(case, scan):
    assert scan['workspace_id'] == case.workspace_id
    assert scan['health_score'] == scan['raw_health_score'] == 55
    issues = {item['id']: item for item in scan['issues']}
    assert len(scan['issues']) == 5 and set(issues) == set(EXPECTED)
    assert Counter((i['resource_ref']['saas_type'], i['severity']) for i in issues.values()) == {
        ('github', 'Medium'): 2, ('supabase', 'Critical'): 2, ('notion', 'Medium'): 1,
    }
    resource_oracle = {}
    for rid, (provider, severity, kind, before, after) in EXPECTED.items():
        item = issues[rid]
        assert item['target_resource'] == rid and item['action_type'] == 'REMEDIATE'
        assert item['resource_ref'] == {'workspace_id': case.workspace_id, 'saas_type': provider, 'id': rid}
        assert (item['severity'], item['kind'], item['before'], item['after']) == (severity, kind, before, after)
        resource_oracle[rid] = {'id': rid, 'saas_type': provider, 'severity': severity,
                                'kind': kind, 'value': before, 'desired': after}
    assert case.resources() == resource_oracle


def _assert_pending(case, plan, original_state, ids, prompt='fix all'):
    assert plan['status'] == 'PENDING' and plan['workspace_id'] == case.workspace_id
    assert len(plan['plan']) == len(ids) and {i['id'] for i in plan['plan']} == set(ids)
    assert all(plan[key] == [] for key in ('approved_item_ids', 'execution_results', 'rollback_results', 'audit', 'errors'))
    for item in plan['plan']:
        rid = item['id']; provider, _, _, before, after = EXPECTED[rid]
        assert item == {'id': rid, 'target_resource': rid, 'action_type': 'REMEDIATE',
                        'before': before, 'after': after,
                        'resource_ref': {'workspace_id': case.workspace_id, 'saas_type': provider, 'id': rid}}
    row, control, data = case.records(plan['plan_id'])
    assert row['status'] == 'PENDING' and row['rollback_snapshot'] is None
    assert row['user_prompt'] == prompt and json.loads(row['plan_json']) == plan['plan']
    assert control['phase'] == 'NEW' and control['token'] == '' and control['lease_until'] == 0
    assert all(data[key] == [] for key in ('selected', 'receipts', 'rollback_results', 'errors'))
    current = case.state()
    for table in ('workspaces', 'optimesh_resources', 'audit_logs'):
        assert current[table] == original_state[table]


def _assert_receipts(receipts, ids, expected_values):
    assert len(receipts) == len(ids) and {r['item_id'] for r in receipts} == set(ids)
    for receipt in receipts:
        rid = receipt['item_id']
        assert receipt['target_resource'] == rid
        assert receipt['attempted'] is True and receipt['write_ok'] is True and receipt['verified'] is True
        assert not receipt.get('unknown', False) and not receipt.get('error')
        assert receipt['actual'] == expected_values[rid]


def _assert_audit(case, entries, plan_id, ids, action):
    assert len(entries) == len(ids) and len({e['id'] for e in entries}) == len(ids)
    assert Counter(e['target_resource'] for e in entries) == Counter(ids)
    for entry in entries:
        assert str(UUID(entry['id'])) == entry['id']
        assert entry['plan_id'] == plan_id and entry['actor_id'] == case.owner_id
        assert entry['actor_role'] == 'ADMIN' and entry['action_type'] == action
        assert entry['result_status'] == 'SUCCESS'
        assert datetime.fromisoformat(entry['executed_at']).utcoffset() is not None
    db_entries = {e['id']: e for e in case.state()['audit_logs']}
    assert all(db_entries[e['id']] == e for e in entries)


def _assert_executed(case, pending, result, ids, original_resources):
    assert result['status'] == 'EXECUTED' and result['plan'] == pending['plan']
    assert result['plan_id'] == pending['plan_id'] and result['approved_item_ids'] == ids
    assert result['rollback_results'] == result['errors'] == []
    after = {rid: EXPECTED[rid][4] for rid in ids}
    _assert_receipts(result['execution_results'], ids, after)
    _assert_audit(case, result['audit'], pending['plan_id'], ids, 'REMEDIATE')
    expected = deepcopy(original_resources)
    for rid in ids:
        expected[rid]['value'] = deepcopy(after[rid])
    assert case.resources() == expected
    row, control, data = case.records(pending['plan_id'])
    assert row['status'] == control['phase'] == 'EXECUTED'
    assert json.loads(row['plan_json']) == pending['plan']
    assert json.loads(row['rollback_snapshot']) == {rid: original_resources[rid]['value'] for rid in ids}
    assert data['selected'] == ids and data['actor'] == {'id': case.owner_id, 'role': 'ADMIN'}
    _assert_receipts(data['receipts'], ids, after)
    assert all(r['actor'] == data['actor'] for r in data['receipts'])
    assert {e['id']: e for e in result['audit']} == {e['id']: e for e in case.state()['audit_logs']}


def test_case1_full_diagnose_pending_approve_verify(scenario):
    case = scenario; original_state = case.state(); original = case.resources()
    _assert_initial(case, case.scan())
    assert case.state() == original_state  # Diagnosis is read-only, including workspace/plan/audit.
    pending = case.plan()
    _assert_pending(case, pending, original_state, EXPECTED)
    assert len(case.state()['execution_plans']) == len(case.state()['optimesh_control']) == 1
    ids = [i['id'] for i in pending['plan']]
    executed = case.approve(pending, ids)
    _assert_executed(case, pending, executed, ids, original)
    scan = case.scan()
    assert scan['health_score'] == scan['raw_health_score'] == 100 and scan['issues'] == []
    assert case.state()['workspaces'][0]['last_health_score'] == 100


def test_case2_exact_three_provider_selection(scenario):
    case = scenario; original_state = case.state(); original = case.resources()
    _assert_initial(case, case.scan())
    pending = case.plan()
    _assert_pending(case, pending, original_state, EXPECTED)
    # API payload counterpart of checkboxes; Python does not click browser controls.
    selected = ['page-1', 'pr-1', 'table-1']
    assert {EXPECTED[rid][0] for rid in selected} == {'github', 'supabase', 'notion'}
    executed = case.approve(pending, selected)
    _assert_executed(case, pending, executed, selected, original)
    remaining = {'pr-2', 'table-2'}
    before_rows = {r['id']: r for r in original_state['optimesh_resources']}
    after_rows = {r['id']: r for r in case.state()['optimesh_resources']}
    assert {rid for rid in before_rows if before_rows[rid] != after_rows[rid]} == set(selected)
    assert all(after_rows[rid] == before_rows[rid] for rid in remaining)
    scan = case.scan()
    assert scan['health_score'] == scan['raw_health_score'] == 80
    assert {i['id'] for i in scan['issues']} == remaining and len(scan['issues']) == 2
    assert case.state()['workspaces'][0]['last_health_score'] == 80


def test_case3_pending_review_feedback_creates_distinct_scoped_plan(scenario):
    """API seam after screen-local Reject; native Reject/textarea proof belongs to parent."""
    case = scenario; original_state = case.state()
    original_plan = case.plan()
    _assert_pending(case, original_plan, original_state, EXPECTED)
    old_records = deepcopy(case.records(original_plan['plan_id']))
    # No reject endpoint/approve([]), no artificial local flag, no semantic feedback claim.
    prompt = 'fix ids: pr-2, table-2'
    revised = case.plan(prompt)
    assert revised['plan_id'] != original_plan['plan_id']
    _assert_pending(case, revised, original_state, ['pr-2', 'table-2'], prompt)
    assert case.records(original_plan['plan_id']) == old_records
    assert case.store.view(original_plan['plan_id']) == original_plan
    state = case.state()
    assert len(state['execution_plans']) == len(state['optimesh_control']) == 2
    assert {p['status'] for p in state['execution_plans']} == {'PENDING'}
    assert state['audit_logs'] == []
    _assert_initial(case, case.scan())


def test_case4_rollback_restores_resources_and_preserves_audit(scenario):
    case = scenario; original_state = case.state(); original = case.resources()
    _assert_initial(case, case.scan())
    pending = case.plan()
    _assert_pending(case, pending, original_state, EXPECTED)
    ids = [i['id'] for i in pending['plan']]
    executed = case.approve(pending, ids)
    _assert_executed(case, pending, executed, ids, original)
    assert case.scan()['health_score'] == 100 and case.scan()['issues'] == []
    execution_audit = {a['id']: deepcopy(a) for a in executed['audit']}
    restored = case.ok('plan/' + pending['plan_id'] + '/rollback', {'actor_role': 'ADMIN'})
    assert restored['status'] == 'ROLLED_BACK' and restored['errors'] == []
    assert restored['plan'] == pending['plan'] and restored['execution_results'] == executed['execution_results']
    assert restored['approved_item_ids'] == ids
    _assert_receipts(restored['rollback_results'], ids, {rid: original[rid]['value'] for rid in ids})
    assert case.resources() == original
    assert case.state()['optimesh_resources'] == original_state['optimesh_resources']
    _assert_initial(case, case.scan())
    row, control, data = case.records(pending['plan_id'])
    assert row['status'] == control['phase'] == 'ROLLED_BACK'
    assert json.loads(row['rollback_snapshot']) == {rid: original[rid]['value'] for rid in ids}
    assert data['rollback_actor'] == {'id': case.owner_id, 'role': 'ADMIN'}
    _assert_receipts(data['rollback_results'], ids, {rid: original[rid]['value'] for rid in ids})
    assert all(r['actor'] == data['rollback_actor'] for r in data['rollback_results'])
    assert len(restored['audit']) == 10
    _assert_audit(case, [a for a in restored['audit'] if a['action_type'] == 'ROLLBACK'], pending['plan_id'], ids, 'ROLLBACK')
    assert {a['id']: a for a in restored['audit'] if a['id'] in execution_audit} == execution_audit
    assert {a['id']: a for a in restored['audit']} == {a['id']: a for a in case.state()['audit_logs']}
    assert case.state()['workspaces'][0]['last_health_score'] == 55
    before_repeat = case.state()
    repeated = case.ok('plan/' + pending['plan_id'] + '/rollback', {'actor_role': 'ADMIN'})
    assert repeated == restored and case.state() == before_repeat


def test_case5_pm_owner_cannot_approve_high_rls(scenario):
    case = scenario; original_state = case.state()
    scan = case.scan(role='PM')  # Valid signed owner PM is accepted for read, not anonymous401.
    _assert_initial(case, scan)
    pending = case.plan(role='PM')
    _assert_pending(case, pending, original_state, EXPECTED)
    item = next(i for i in pending['plan'] if i['id'] == 'table-1')
    issue = next(i for i in scan['issues'] if i['id'] == item['id'])
    # Canonical Critical RLS false->true is the UI's HIGH operation, not a body-supplied risk label.
    assert issue['severity'] == 'Critical' and item['resource_ref']['saas_type'] == 'supabase'
    assert issue['kind'] == 'Supabase table without RLS' and item['action_type'] == 'REMEDIATE'
    assert item['before'] == {'rls': False} and item['after'] == {'rls': True}
    before_denial = case.state()
    path = 'plan/' + pending['plan_id'] + '/approve'
    response = case.post(path, {'approved_item_ids': ['table-1'], 'actor_role': 'PM'}, role='PM')
    assert response.status_code == 403 and response.reason_phrase == 'Forbidden'
    assert response.json()['error']['code'] == 'scope_forbidden'
    assert case.state() == before_denial
    row, control, _ = case.records(pending['plan_id'])
    assert row['status'] == 'PENDING' and row['rollback_snapshot'] is None and control['phase'] == 'NEW'
    # Secondary guard: body cannot promote the same signed PM identity to ADMIN.
    forged = case.post(path, {'approved_item_ids': ['table-1'], 'actor_role': 'ADMIN'}, role='PM')
    assert forged.status_code == 403 and forged.json()['error']['code'] == 'role_mismatch'
    assert case.state() == before_denial
