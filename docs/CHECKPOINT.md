# OptiMesh development checkpoint — 2026-11-15

## Status and upload boundary

**Pre-Prompt-2 preparation (2026-11-16):** `PROMPT2_READINESS.md` is the latest local-check/readiness summary. The user approved the 1+1 and Web + CLI direction. Bounded original Python43, SQL14, demo, current CLI help, frontend unit10/type/build all returned RC0; unchanged contracts and current closed/non-archived sessions were checked. Only documentation is synchronized, not new code/adapters or resumed independent QA. Prompt 2 has not yet been supplied.

**Direction correction (2026-11-16):** Read `PROJECT_DIRECTION.md` before further work: **Jira Cloud + Confluence Cloud owner/task/document policy operations product (1) + Salesforce CRM application/career evidence (+1)**, preserving the original MeshMesh-inspired approval loop. The Salesforce-first/Jira-Confluence-deferred advice is superseded. Hyundai AutoEver is a new-graduate recruitment goal; a different experienced posting's 3-year condition does not apply. NAVER WORKS remains mandatory before submission. `CLI_DESIGN.md` proposes a thin shared-API CLI without replacing Web; current CLI has init/serve only (help RC0). This correction is documentation-only: no new adapters/business CLI, contract migration, QA repair or live validation. Implementation remains paused until Prompt 2 is received and reconciled.

This is the current source checkpoint, **not a production release and not the original Step 1-only tree**.

- Prompt 0 contracts/preparation and Prompt 1 DB/TypedDict/LangGraph/health utilities: local revalidation PASS (43 focused Python tests, 14 isolated SQL runtime checks, demo partial55→60/full55→100 with no duplicate writes).
- API/auth/durable execution/rollback, frontend and adapter/optional LLM integration are later work. Producer tests exist, but combined independent Stage B QA is **PARTIAL / PAUSED at the user's request**.
- The independent browser collection observed missing focus return to the approval button after closing its Dialog with Escape. A subsequent dependent rollback row did not run through its prerequisite; it is not counted as a separate rollback defect. No repair was performed at upload time.
- Real Supabase/JWKS/TLS/production PostgreSQL concurrency, live SaaS/LLM operations and deployment remain unexecuted. Local SQLite/PGlite and explicit transport doubles are not live-service evidence.
- Upload authorization covers private repository creation, this source commit and push only. It does not resume development/QA, create a release, publish publicly, deploy or run remote migrations.

## Included

Backend/frontend application code, dependency lockfiles, placeholder env examples, tests, helper scripts, SQL migrations, original contracts, selected human-readable design/setup/API/status reports and OpenAPI. The repository is a single backend/frontend/migrations monorepo.

Selected reports describe historical executions. Their raw logs, hashes, screenshots, frozen QA candidates and disposable fixtures remain **local-only**; relative references to excluded artifacts do not imply those artifacts were uploaded. Detailed producer verification helpers may reference local reports/manifests or host-specific scratch paths and are not portable CI commands without configuration. No historical Git commits or Step 1 tags were reconstructed.

## Excluded and preserved locally

Real environment/identity/token/key material, local databases, private PDF/source extraction, raw QA logs/screenshots, browser profiles, disposable fixtures, caches, node_modules, virtualenvs and .next build output. `.env.example` files contain configuration names/placeholders only. A private repository is not a reason to commit secrets.

## Local setup

Backend from repository root (Python3.11+ target; prior actual runs used Python3.14):

```sh
python3 -m venv backend/.venv
backend/.venv/bin/python -m pip install -r backend/requirements.lock
cd backend
npm ci --ignore-scripts --no-audit --no-fund
.venv/bin/python -m pytest -q tests/test_score_state.py tests/test_graph.py tests/test_schema.py
.venv/bin/python demo.py
node verify_sql.mjs
.venv/bin/python -m app.cli --local-dir .data init
.venv/bin/python -m app.cli --local-dir .data serve --port 8000
```

Explicit local demo only: bind loopback, do not publish the local token fixture or expose this mode through a public proxy. Keep backend/.data untracked. Environments without ensurepip need an available pip/venv installation; do not reuse another person's absolute workaround paths.

Frontend: follow [frontend README](../frontend/README.md), with a trusted loopback backend URL, explicit local-demo opt-in and a server-only path to the local identity directory. Never paste tokens in browser fields or commit them. In `frontend/`, `npm ci`, `npm test`, `npm run typecheck` and `npm run build` use the checked-in lock/config. Browser runtime downloads/environment prerequisites are separate from source upload.

## Entry points

- [Fixed contracts](../CONTRACTS.json)
- [Original Step 1 explanation](STEP1_IMPLEMENTED.md) — historical scope/limits
- [Latest bounded Step0/Step1 revalidation](verify-step0-step1/REPORT.md)
- [API handoff](stage-a/API_HANDOFF.md) and [OpenAPI](stage-a/openapi.json)
- [Backend configuration and limits](stage-b/backend/SETUP.md)
- [Frontend setup/security limits](../frontend/README.md)
- [Paused orchestration state](../STATE.md)
