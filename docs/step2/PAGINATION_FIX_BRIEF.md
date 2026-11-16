# Step2 candidate-1 pagination defect — bounded repair

## Dispatch prerequisite / scope

Parent must confirm original independent QA has finished and candidate-1 verdict/evidence are preserved before sending this. Reuse existing backend owner `7a1ba1e7-c1f3-4c86-b8ac-bc84a7137f88` on host `127.0.0.1:6768`, root `/home/jhheo51/projects/optimesh`; unchanged runtime. No new project/agent, installs, credentials, live network writes, branch writes or roadmap work. Parent owns root documents and Git. Independent QA remains read-only and must not repair production.

## Actual reproduction / observed cause

Original fixed73-file candidate tree `7826c70fccfeedbfea071a4f4414f3289e375b20c19827733b7e4c9515a0e810` has a real independent failure:

`/home/jhheo51/.hermes/cache/scratch/optimesh-step2-20261116/independent-qa/test_acceptance.py::test_gh02_short_page_explicit_next_not_complete`.

Raw `independent.stdout` lines95–108 shows behavioral assertion failure: `GH-02 safe_candidate despite explicit unconsumed Link rel=next hiding a draft PR`. GET trace never consumes page2. GitHubAdapter._pages currently returns as soon as `len(rows)<100`, ignoring a Link next relation. World fixture returns a short/empty first open-PR page with an explicit same-repository page2 link; page2 contains a draft open PR attached to the candidate branch. Current code calls that branch safe_candidate incorrectly. This is not branch deletion: all branch-write entry points remain blocked.

The same initial independent run has a separate GH-01 fixture mistake (branch diagnostics enabled during a PR-only bool assertion); QA is correcting only fixture setup in a separate preserved copy. Do not fix production for that harness issue or edit QA-owned files/assertions. Original failure/evidence and the initial candidate manifest must never be overwritten.

## Allowed repair

- Follow systematic debugging + TDD. Read the actual independent reproducer and write a **portable new regression test first**, watch behavioral RED against current code, then fix only pagination completeness at the existing GitHub REST seam.
- Allowed production file: `backend/app/adapters/github_adapter.py` (only necessary pagination logic). New portable test: `backend/tests/test_step2_pagination.py`. No rewriting original tests/contract/auth/durable/migrations/other adapters or frontend.
- Page continuation cannot be inferred solely from body length when an explicit next relation exists. Consume the necessary same-resource pages or refuse to certify complete evidence. Never follow an arbitrary remote Link URL or leak Authorization to another origin; build requests from the fixed GitHub API origin and allowed resource/filters. Reject untrusted/malformed/nonprogressing/inconsistent pagination metadata as appropriate rather than reporting a healthy complete scan.
- Preserve bounded page/time limits and safe error redaction. An outstanding next relation at the cap or later error/rate limit must not return partial data as healthy. Retain legacy no-Link short-page behavior and existing full-page pagination compatibility.
- Cover open PR pagination affecting GH-02 exclusion (including draft PR), branch list pagination and GH-01 list pagination at the same helper, cap/error behavior, no external/branch mutation and transport origin boundaries. Do not introduce unrelated capabilities or schema changes.

## Evidence / handoff

Use fresh ignored evidence labels `fix1-*` with existing recorder; preserve old s00–s33/manifest-final/protected-before/parent-candidate and QA evidence. Run new regression RED/GREEN, all producer Step2 tests (original52 + new counted from pytest), unchanged275 backend regression, original SQL14, actual HTTP55→100→55. Do not fabricate counts or sum repeated runs. Record exact RC/stdout/stderr and a fresh changed-file hash manifest.

Write a new `docs/step2/PAGINATION_FIX_REPORT.md` only; keep original REPORT/CAPABILITIES/SETUP and candidate-1 QA report intact for parent acceptance/history. Record minimal source diff, root cause, official pagination semantics if consulted, tests and remaining live-account exclusions. No commit/push. Stop after delivery for parent to freeze candidate2 and independent QA to recheck it.
