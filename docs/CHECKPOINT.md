# OptiMesh development checkpoint — 2026-11-17

## 최신 한정 구현: 프롬프트 6, 2026-11-18

기존 배포 자산을 유지하고 루트 Render Blueprint, backend Railway config, 정확한 HTTPS FRONTEND_URL CORS, 운영 worker/종료 대기 옵션과 DEVOPS.md를 추가했다. Backend461/SQL14 통과, 원본 계약/DDL과 프런트 불변. 실제 Docker/호스팅/계정 연결과 원격 schema 승인은 미검증이다. 최신 근거는 `step6/ACCEPTANCE.md`, 최초 구축은 루트 `DEVOPS.md`다. 계정과 비밀 준비 후 Preview에서 인증/소유권/실제 읽기 진단을 수락하기 전 라이브 완료로 표시하지 않는다.

## 이전 한정 구현: 프롬프트 5, 2026-11-18

랜딩, 사용자 가정 ROI와 공개 브라우저 모의 데모, `/dashboard` 이동, 서버 등록 연결 선택 UI와 운영 암호화 쿠키를 구현했다. Dockerfile/requirements, Vercel 설정과 DEPLOYMENT 가이드를 추가했다. 사용자가 기존 계약 유지를 선택해 브라우저 PAT/Service Key 입력, OAuth, 새 연결 API와 mock_mode 필드는 추가하지 않았다. Backend457/frontend39/type/build/SQL14 및 실제 브라우저 모의55/100/55를 확인했다. 실제 SaaS와 클라우드, Docker 이미지 실행은 미검증이며 배포 완료가 아니다. 최신 근거는 `step5/ACCEPTANCE.md`와 루트 `DEPLOYMENT.md`다. 기존 계약/DDL과 과거 원문은 보존한다. 원시 화면과 임시 자료는 ignored 경로에만 둔다.

## Prior Step4 bounded acceptance (historical)

**Step4 LOCAL PASS (2026-11-17).** Exactly5 BA scenarios were added at `backend/tests/test_governance_scenarios.py`; root portfolio README covers problem/formula/HITL/QuickStart/results/limits. Producer, parent and independent focused5 passed; producer/parent full452 and SQL14 passed separately. Native UI2 confirms three-item checkbox execution and local Reject→explicit feedback→new PENDING. Current authority: [Step4 acceptance](step4/ACCEPTANCE.md), [independent QA](step4/QA_REPORT.md). No production/contracts/DDL/deps/locks/original-test changes. README production build/start replaces dev/CSP mismatch without relaxing CSP. Missing favicon404 is declared nonblocking; parent browser2/3 auxiliary RC1 retained, not a full zero-console/browser-wrapper PASS. Prepared-dependency local QuickStart only, not clean install/live/deployment. Raw/private runtime artifacts stay local. Whole product/old StageB remain PARTIAL/PAUSED; after reviewed PRIVATE/main sync and remote verification, await new instruction.

## Prior Step3 acceptance (historical)

**Current: Step3 frontend LOCAL PASS (2026-11-17)** in addition to accepted Step2 backend. Three-panel dashboard, multi-SaaS/risk JSON Diff, partial approval, local-only Reject, server-verified Mock role switching, observed metadata/current-context server audit and guarded manual rollback were implemented. Candidate1 FAIL3 defects were retained and repaired by the original FE owner; candidate2 source120 and independent static/full local gates passed. Frontend35/type/build, backend447/SQL14 replay, original independent5, new49 and canonical browser36 are separate evidence groups, not a combined unique total. Real PM60/DEV95/ADMIN100 and exact55 restorations plus partial60→guarded UI rollback55 were checked. See [Step3 acceptance](step3/ACCEPTANCE.md), [independent recheck](step3/QA_RECHECK.md) and [preserved initial FAIL](step3/QA_REPORT.md).

This remains PRIVATE source-checkpoint synchronization, not release/deployment/live-provider acceptance. Real SaaS/Auth/JWKS/TLS/live LLM/production multisession remain unexecuted; whole product and old StageB remain PARTIAL/PAUSED. Natural request input is rule-based locally; no true push/global inventory/audit immutability/durable Reject is claimed. Original backend4POST, role scopes and GH-02 deletion/restoration ban are unchanged. New Prompt3 independently authorized only this frontend/local acceptance scope, not roadmap-wide implementation. AGENTS final-state editing was not retried after its earlier approval timeout. Current README/STATE/Step3 acceptance are authoritative. After the reviewed private checkpoint and remote verification, wait for new instruction.

## Prior Step2 status and upload boundary (historical)

**Current: Step2 backend LOCAL PASS (2026-11-16).** Prompt2 was received and reconciled; adapter ABC/five methods, real GitHub REST GH-01, diagnostic-only GH-02, token-free-SaaS Mock55→100→55 and compatible four-route packaging are implemented. User explicitly chose no branch deletion/restoration. Candidate1's pagination FAIL is preserved; bounded repair and candidate2 independent recheck passed. Existing275, producerStep2 172, unchanged independent51, extra independent security10, isolated SQL14 and actual parent HTTP9 workflows passed, with source74-file hashes checked. Frontend unit10/type passed; old combined browser QA was not resumed. Read [current acceptance](step2/ACCEPTANCE.md) and [independent recheck](step2/QA_RECHECK.md). `PROMPT2_READINESS.md` is historical readiness, not a still-missing prompt.

**Direction preserved (2026-11-16):** Read `PROJECT_DIRECTION.md` before further work: **Jira Cloud + Confluence Cloud owner/task/document policy operations product (1) + Salesforce CRM application/career evidence (+1)**, preserving the original MeshMesh-inspired approval loop. The Salesforce-first/Jira-Confluence-deferred advice is superseded. Hyundai AutoEver is a new-graduate recruitment goal; a different experienced posting's 3-year condition does not apply. NAVER WORKS remains mandatory before submission. `CLI_DESIGN.md` proposes a thin shared-API CLI without replacing Web; current CLI has init/serve only. These new roadmap integrations/business commands/semantic AI are not part of this Step2. Earlier direction-only synchronization is not current implementation status.

This is the current source checkpoint, **not a production release and not the original Step 1-only tree**.

- Prompt 0 contracts/preparation and Prompt 1 DB/TypedDict/LangGraph/health utilities: local revalidation PASS (43 focused Python tests, 14 isolated SQL runtime checks, demo partial55→60/full55→100 with no duplicate writes).
- API/auth/durable execution/rollback, frontend and adapter/optional LLM integration are later work. Producer tests exist, but combined independent Stage B QA is **PARTIAL / PAUSED at the user's request**.
- The independent browser collection observed missing focus return to the approval button after closing its Dialog with Escape. A subsequent dependent rollback row did not run through its prerequisite; it is not counted as a separate rollback defect. No repair was performed at upload time.
- Real Supabase/JWKS/TLS/production PostgreSQL concurrency, live SaaS/LLM operations and deployment remain unexecuted. Local SQLite/PGlite and explicit transport doubles are not live-service evidence.
- Original upload authorization was private-checkpoint-only. Later Prompt2 separately authorized this bounded implementation and local recheck. The current reviewed source checkpoint still does not authorize a release, public visibility, deployment, remote migrations, old browser-QA repair or automatic next-phase implementation.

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
- [Current Step2 acceptance](step2/ACCEPTANCE.md) and [preserved initial FAIL](step2/QA_REPORT.md)
- [Current orchestration state and preserved pauses](../STATE.md)
