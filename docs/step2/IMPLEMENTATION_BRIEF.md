# Prompt 2 / Step 2 — bounded implementation brief

## Authority and scope

User has now supplied Prompt 2 and authorized this Step 2 implementation. Root: `/home/jhheo51/projects/optimesh`; Paseo host `127.0.0.1:6768`, project `prj_96ed1d6510c3048f`, workspace `wks_e619415517da936f`. Reuse backend owner `7a1ba1e7-c1f3-4c86-b8ac-bc84a7137f88` with its existing runtime; do not create duplicate agents or alter runtime profiles. Baseline source/doc HEAD: `7f0532d046056c8ef6a8a25ba582c9acf34c6132`.

Read AGENTS.md, PROJECT_DIRECTION.md, STATE.md, CONTINUATION_PLAN.md, CONTRACTS.json and this brief. New direction/code scope is Step 2 only: no Jira/Confluence/Salesforce/NAVER WORKS, business CLI or semantic LLM expansion, no frontend repair, no old Stage B combined QA resumption. Existing whole-product acceptance remains PARTIAL/PAUSED. No deployment, remote migration, real credential use, live PR mutation, branch deletion, installs/upgrades or agent reconfiguration. Parent owns root/shared status and Git publication.

## Exact user requirements

1. `backend/app/adapters/base.py`: abstract `BaseSaaSAdapter` with `fetch_metadata`, `run_diagnostics`, `execute_plan`, `create_snapshot`, `restore_snapshot`.
2. `backend/app/adapters/github_adapter.py`: real official REST or PyGithub implementation of >=30 days inactive PR diagnostic GH-01; orphan branch diagnostic GH-02; approved PR closing.
3. `backend/app/adapters/mock_adapter.py`: `MockSandboxAdapter`, no external SaaS token; initial55 from 2 Medium PRs, 2 Critical RLS tables, 1 Medium ownerless page; full selected approved execution ->100; rollback ->55 exactly.
4. `backend/app/api/routes.py`: wire the contracted four POST endpoints.

## Explicit user clarification: GH-02 is DIAGNOSTIC ONLY

The user chose: **safe candidates are not default/protected branches, have no associated open PR, and their tip is confirmed merged/reachable into the default branch; diagnose only, branch deletion blocked.** No branch has a PR-style closed state. Do not implement or invoke DELETE refs, implicit branch cleanup, branch restore/recreate, or a pretend close. Unknown/malformed/inaccessible protection, PR or ancestry data must never become a confirmed safe candidate. Record exclusions/errors explicitly without making partial pagination look complete. GH-02 must never enter an executable remediation plan, even for ADMIN or with allow_writes=true; forged selected branch IDs must fail. Verify no network writes in every GH-02 test.

## Existing implementation to reuse, not replace blindly

- `base.py` currently defines only a low-level Protocol collect/read_resource/write/restore. Reconcile with the requested real ABC while retaining needed legacy compatibility; do not leave duplicate incompatible definitions.
- Existing `github.py` has constrained official REST PR collection/closing/reopening and `OfficialHTTP` mutation fencing. Preserve old imports/config and centralize new implementation, rather than building an unsafe parallel remote execution path.
- Registry currently has an inline MockAdapter backed by durable Store; integrate the requested MockSandboxAdapter with the actual API/registry as well as making its requested methods callable. No toy fixed scores or isolated demo disconnected from API.
- Mock Sandbox, 4POST, ownership/roles, snapshot/receipts, read-back and rollback already work. Reuse durable orchestration and test the complete 55->100->55 flow from real HTTP.
- `app/api.py` is an existing module; `app/api/routes.py` requires a compatible package migration. Preserve `from app.api import create_app` and existing public models/monkeypatch seams. Keep OpenAPI component schemas and existing paths compatible. Avoid a dead shadowed api.py and duplicate route registrations.
- Current rule planner uses value!=desired to build plans; scan uses the same planner. If adding diagnostic-only GH-02 to scan, ensure it is visible as diagnostic-only while all planning/approval entry points reject mutation. Keep health counts consistent across scan, finish and rescan. Do not invent a branch deletion in after values, change public status/provider enums or silently bypass these constraints.

## Safety/compatibility requirements

- CONTRACTS.json, original 001 migration, original score formula, executor interrupt, original Step1 tests/evidence, frontend and all historical reports/raw evidence stay unchanged. No new public providers or states. Internal additive configuration is allowed only if validated, backward compatible and documented.
- GH-01 clock semantics: timezone-aware updated_at inactivity; >=30-day boundary; do not auto-close merged, recent, malformed, foreign or unselected resources. Check before-image/activity just before approved PR write. Closing/reopening is not a guarantee to undo notifications or all side effects.
- Original API identity/owner/role checks remain mandatory. No-SaaS-token mock is not anonymous production access. Local fixture identity can still be generated by explicit local quick start.
- Use least metadata, no PR bodies/free text/secrets in logs or LLM; no credential reuse from gh auth or another profile. Any real GitHub target/credential is UNVERIFIED; official HTTP code + transport-double validation are separate from live acceptance.
- Bound pagination/timeouts and fail closed on rate limits, errors or partial collection. Preserve external mutation fencing, UNKNOWN handling, idempotency and conflict-safe restoration.
- If legacy connections need an opt-in for branch diagnostics, document and test the compatible default plus a real registry/API path with GH-02 enabled; do not merely hide GH-02 in an unreachable helper.

## Ownership and TDD

Allowed: backend/** and docs/step2/** only. Parent alone owns STATE.md, AGENTS.md, README.md, docs/CONTINUATION_PLAN.md and Git operations. Do not change dependency pins, CONTRACTS.json, 001 migration, frontend, old QA tests/reports, other profiles or global environment. If a wider change becomes genuinely necessary, report first.

Load and follow test-driven-development. Work in vertical RED->GREEN slices, preserving actual failing assertion output before production edits and GREEN after. Do not erase/rewrite old valid code or tests merely to manufacture RED. New compatibility/API tests should fail for missing behavior, not a typo/collection error. Test doubles for official external HTTP are necessary and must be labelled.

## Required evidence and acceptance

- ABC is genuinely abstract and exposes all five names; concrete mock/GitHub classes satisfy it and preserve legacy integrations.
- GH-01 exact threshold/clock, pagination, merged/recent exclusion, permission/rate/transport failures, selected PR close and guarded restore.
- GH-02 safe candidate; exclusions for default/protected/open PR/unmerged or uncertain data; malformed/pagination failures; branch execution and restoration rejected before any HTTP mutation. Real registry/API diagnostic path tested.
- Mock exact resource counts and initial55, pending causes no resource/audit writes, full100 and rollback55, partial55->60->55, exact nonselected preservation, repeat request no extra writes/audit, rollback conflict/unknown/unauthorized cases preserved.
- Four actual HTTP POST paths via app.api.routes; original create_app import and wire schema compatibility; no anonymous/forged role/foreign owner bypass.
- Full existing backend regression, original SQL14, new focused tests and an actual loopback HTTP quick-start smoke (SaaS-token-free). Use fresh evidence paths. Parent will independently verify, not just accept producer counts.
- Write `docs/step2/REPORT.md` and `CAPABILITIES.md`: file roles, requested-vs-existing reconciliation, clarified GH-02 semantics, executable setup/test commands, raw evidence paths/RC/counts, implemented/local-double/live-unverified distinctions and limitations. Include a changed-file hash manifest in ignored evidence.
- Raw logs/fixture credentials remain under docs/step2/evidence/ (verify ignored) or project scratch/cache, not uploaded. Never print or commit secrets. Do not commit/push.

Complete with exact files, test commands/results and remaining blockers. If execution needs a permission request, identify the exact bounded request; do not treat permission state as completion.
