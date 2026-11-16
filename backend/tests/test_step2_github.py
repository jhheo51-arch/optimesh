"""Official GitHub REST transport doubles; no real target or credential."""
from datetime import datetime,timedelta,timezone
import importlib
from inspect import isabstract
import httpx
import pytest
from app.adapters.github import GitHubAdapter
from app.adapters.base import BaseSaaSAdapter
from app.durable import DomainError

NOW=datetime(2026,11,16,0,0,tzinfo=timezone.utc)
def config(**kw):return {'kind':'github','token':'explicit-transport-double','owner':'team','repo':'project','stale_days':30,'planner_mode':'rule','allow_writes':True,**kw}
def pr(number=1,**kw):return {'number':number,'state':'open','merged':False,'merged_at':None,'updated_at':(NOW-timedelta(days=30)).isoformat(),**kw}

def test_github_concrete_abc_and_exact_aware_boundary():
    assert issubclass(GitHubAdapter,BaseSaaSAdapter), 'Existing GitHub import must resolve to the concrete requested ABC'
    new=importlib.import_module('app.adapters.github_adapter').GitHubAdapter
    assert GitHubAdapter is new and not isabstract(new)
    calls=[]
    rows=[pr(1),pr(2,updated_at=(NOW-timedelta(days=30)+timedelta(microseconds=1)).isoformat()),pr(3,updated_at=(NOW-timedelta(days=31)).isoformat()),pr(4,merged_at='2026-01-01T00:00:00Z')]
    def handler(req):
        calls.append(req)
        assert req.method=='GET' and req.url.path=='/repos/team/project/pulls'
        return httpx.Response(200,json=rows)
    a=new(config(),lambda:httpx.Client(transport=httpx.MockTransport(handler)),clock=lambda:NOW)
    assert [r['id'] for r in a.run_diagnostics()]==['github:pr:1','github:pr:3']
    assert all('GH-01' in r['kind'] for r in a.run_diagnostics())
    assert all(req.method=='GET' for req in calls)

@pytest.mark.parametrize('when',['2026-10-16T00:00:00',True,'malformed',None])
def test_gh01_rejects_uncertain_clock(when):
    # Existing low-level API exercised even before the new class import exists.
    a=GitHubAdapter(config(),lambda:httpx.Client(transport=httpx.MockTransport(lambda req:httpx.Response(200,json=[pr(updated_at=when)]))))
    with pytest.raises(DomainError):a.collect()

@pytest.mark.parametrize('row',[pr(updated_at=NOW.isoformat()),pr(merged=True),pr(base={'repo':{'full_name':'another/repository'}}),pr(merged='unknown')])
def test_gh01_rechecks_live_metadata_before_approved_close(row):
    calls=[]
    def handler(req):
        calls.append(req.method)
        return httpx.Response(200,json=row)
    a=GitHubAdapter(config(),lambda:httpx.Client(transport=httpx.MockTransport(handler)),clock=lambda:NOW)
    a.http.before_mutation=lambda:None  # Explicit local test fence; production uses durable claim.
    with pytest.raises(DomainError):a.write('github:pr:1',{'state':'closed'})
    assert calls and all(method=='GET' for method in calls)


def test_gh01_foreign_response_never_diagnosed():
    rows=[pr(base={'repo':{'full_name':'other/repo'}})]
    transport=httpx.MockTransport(lambda req:httpx.Response(200,json=rows))
    a=GitHubAdapter(config(),lambda:httpx.Client(transport=transport),clock=lambda:NOW)
    with pytest.raises(DomainError):a.fetch_metadata()

@pytest.mark.parametrize('case',['oversized_page','duplicate_pr'])
def test_gh01_incomplete_or_duplicate_collection_fails_closed(case):
    calls=[]
    def handler(req):
        calls.append(req.method)
        row={'number':1,'state':'open','updated_at':'2020-01-01T00:00:00Z','merged_at':None}
        return httpx.Response(200,json=[row]*(101 if case=='oversized_page' else 2))
    a=GitHubAdapter(config(),lambda:httpx.Client(transport=httpx.MockTransport(handler)),clock=lambda:NOW)
    with pytest.raises(DomainError) as exc:a.collect()
    assert exc.value.code=='adapter_response_invalid'
    assert calls==['GET']

def test_gh01_missing_live_merge_status_never_authorizes_close():
    row=pr();row.pop('merged');calls=[]
    def handler(req):calls.append(req.method);return httpx.Response(200,json=row)
    a=GitHubAdapter(config(),lambda:httpx.Client(transport=httpx.MockTransport(handler)),clock=lambda:NOW)
    a.http.before_mutation=lambda:None
    with pytest.raises(DomainError):a.write('github:pr:1',{'state':'closed'})
    assert calls==['GET']
