# Step2 independent backend acceptance brief

## Dispatch gate

Parent must inspect delivery and create `docs/step2/evidence/parent-candidate.json` before sending this brief. The candidate contains sorted path/SHA-256/bytes of the actual backend/config/contracts/migrations and relevant wire schema. This is a hash-fixed original tree, not a copied snapshot. Do not start against an unfrozen changing target.

Root `/home/jhheo51/projects/optimesh`; host `127.0.0.1:6768`; existing independent QA owner `ef0df773-a93b-4d20-8b8b-ca993589da3b`. This is a **new Step2 backend gate**, not resumption of the paused Stage B browser collection. Do not touch old QA/evidence, frontend, contracts, migrations or production code. Use existing runtime and local dependencies only.

Read AGENTS.md, step2/IMPLEMENTATION_BRIEF.md, producer REPORT.md/CAPABILITIES.md and frozen candidate. User clarification is binding: GH-02 only diagnoses nondefault/unprotected candidates with no open PR and confirmed merged tip; no branch deletion or restoration. No real provider credentials, gh auth token reuse, SaaS writes, remote DDL, deployment or installs.

## Ownership

Only write new tests/harness/raw evidence under `/home/jhheo51/.hermes/cache/scratch/optimesh-step2-20261116/independent-qa/` and a sanitized `docs/step2/QA_REPORT.md`. Keep cache/temp DBs under owned scratch; no overwriting old run paths. Disable bytecode/pytest cache writes where needed. Recompute target hashes before and after. If unexpected source drift occurs, stop and report rather than modifying the manifest.

## Acceptance matrix

1. ABC: real abstract BaseSaaSAdapter, all five requested methods; actual GitHub/Mock implementations satisfy it. Existing low-level integrations retain compatible behavior. No unused facade disconnected from real registry/API.
2. Import/wire: app.api.routes exists and actually wires four routes; legacy `from app.api import create_app`, model shapes, monkeypatch seams, original auth and paths remain compatible. No duplicate/shadow API implementation.
3. Mock: direct token-free-SaaS construction and five-method semantics per documented signatures; real API resolves requested mock. Initial2PR/2RLS/1owner=55; pending no mutation; full100; exact55 rollback; partial60->55 and untouched items; duplicate approve/rollback; independent instances/workspaces; unknown IDs, role mismatch and foreign owner rejected.
4. GH-01: exact >=30-day timezone-aware inactivity boundary; recent/merged/foreign/malformed resources not mutated; pagination and error handling; approved PR close/restore with stale and conflict checks and existing durable mutation gate. No raw secret/error bodies in responses.
5. GH-02: positive confirmed-merged safe candidate plus default, protected, open-PR, unmerged/diverged, missing/malformed protection/PR/ancestry evidence exclusions. Inspect the comparison direction and fixed commit identities, not just any successful compare status. Incomplete pagination, token denial and rate limits cannot manufacture a complete healthy result. An open draft PR still counts as open; repository identity must not be guessed from branch name alone.
6. GH-02 enforcement: visible diagnostic-only on the actual configured registry/API path; no executable branch remediation plan. Craft a branch item/selection, direct execute_plan/write/restore/restore_snapshot calls as signatures permit, and require rejection before HTTP mutation. Record methods/paths and assert **zero branch DELETE/PATCH/POST**, including allow_writes=true and ADMIN. Do not count refusal of an unauthorized case as proof of an authorized restoration feature; restoration is deliberately excluded here.
7. Health/plan consistency: GH-02 diagnostic-only representation is honest, not a fabricated deletion after-image; health counting is consistent and mock55 remains unchanged. Rule and opt-in LLM paths cannot promote diagnostics to remediation. No public enum/schema drift.
8. Real loopback HTTP: use a fresh local directory and port0, actual subprocess server, real signed local identity and new DB. Check scan55->pending->selected approval->100->rollback55 and exact before-state; partial and idempotency; unknown IDs and owner/role denial. Parent's independent helper is `/home/jhheo51/.hermes/cache/scratch/optimesh-step2-20261116/step2_http_acceptance.py`; parent may run it separately. If replayed, label it parent-harness replay, not new independent coverage. Never output generated JWT/key files.
9. Regression: replay full existing backend suite separately from new independent tests; original SQL14 separately from HTTP cases. Original tests, contracts, 001 migration and old reports must be unchanged. Do not edit product/tests to force a pass. New finding -> report exact case for original producer.

## Evidence and verdict

Preserve raw stdout/stderr and child RC per run. Report producer replay, genuinely new independent cases, SQL checks and HTTP workflows separately; reconcile counts programmatically, no repeated-run sums advertised as unique tests. Include tested/not-tested matrix, exact file/operation findings, manifest before/after, owned-process cleanup and blocker severity. Real GitHub account acceptance remains UNVERIFIED even with correct official REST transport doubles. Frontend focus issue and entire-product acceptance remain PARTIAL/PAUSED; this gate cannot clear them.

Only issue Step2 LOCAL PASS if all stated Step2 checks are actually satisfied. A source/harness/permission blocker is not a product success. Do not commit/push or start another project phase.
