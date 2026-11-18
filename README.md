# OptiMesh (옵티메시)

SaaS 설정 변경을 **진단 → 계획 → 사람의 선택 승인 → 실행·검증 → 조건부 복구**로 통제하는 운영 워크벤치입니다.

현재는 로컬 Mock Sandbox에서 승인·권한·복구 흐름을 재현하는 포트폴리오입니다. 실제 SaaS 전체 운영이나 live AI 정책 해석을 완성한 제품으로 소개하지 않습니다. Step2 backend·Step3 frontend에 이어 **Step4 BA 기준선 5개와 이 README도 독립 로컬 수락(LOCAL PASS)**을 마쳤습니다. 실서비스 출시·배포 판정은 아닙니다.

2026-11-18 Windows 보안 수정 후 백엔드 전체 **455개가 통과**했습니다(기존 452개와 새 보안 검사 3개, 의존성 경고 13개). 키 파일은 Windows에서 현재 사용자만 접근하는 ACL로 생성하며 Unix의 `0600` 검사도 유지합니다. 재현 명령과 한계는 [Windows 키 파일 보안 기록](docs/WINDOWS_KEY_SECURITY_2026-11-18_v1.md), Windows 실행법은 [개발 환경 인계](docs/WINDOWS_HANDOFF_2026-11-18_v1.md)를 참고하세요. 이전 인계 기록의 1개 실패는 수정 전 결과입니다.

## 프롬프트 5의 현재 범위

루트 `/`에 다크 모드 랜딩과 가정 입력 ROI를 추가하고 기존 워크벤치를 `/dashboard`로 옮겼습니다. `/dashboard?demo=1`은 가입이나 토큰 없이 쓰는 브라우저 모의 데모이며 실제 서버와 SaaS의 검증 기록을 생성하지 않습니다. 실제 연결은 사용자 선택에 따라 **서버에 암호화 등록된 연결만** 로그인 후 선택합니다. 브라우저의 PAT/Service Key 입력과 OAuth, 새 연결 API는 제공하지 않습니다.

`backend/Dockerfile`, 고정 의존성을 참조하는 `backend/requirements.txt`, `frontend/vercel.json`, 서비스별 환경변수와 [배포 안내](DEPLOYMENT.md)를 추가했습니다. 운영 BFF 세션은 최대 10분의 암호화 쿠키를 사용하며 Vercel 인스턴스 메모리에 의존하지 않습니다. 실제 계정 연결, 컨테이너 실행과 클라우드 배포는 로컬 구현만으로 수락하지 않습니다. 최신 근거와 사용 제한은 [Step5 기록](docs/step5/ACCEPTANCE.md)을 따릅니다.

## 프롬프트 6의 현재 범위

기존 Docker/Uvicorn/BFF/Vercel 설정을 재사용하고 `render.yaml`, `backend/railway.json`, 선택적 정확한 HTTPS Origin CORS와 운영 worker/종료 대기 설정을 추가했습니다. `NEXT_PUBLIC_API_URL` 대신 서버 전용 `OPTIMESH_BACKEND_URL`을 유지합니다. 최초 구축은 [DEVOPS.md](DEVOPS.md), 구조와 연결 등록은 [DEPLOYMENT.md](DEPLOYMENT.md), 범위와 로컬 검증은 [Step6 기록](docs/step6/ACCEPTANCE.md)을 따릅니다. 실제 계정과 비밀 입력, 최초 호스팅 수락은 아직 수행하지 않았습니다.

이번 프롬프트 6 변경 후 Backend 전체 461개와 격리 SQL 14개 검사가 통과했습니다. 기존 의존성 경고 13개는 남아 있습니다. Docker 실행과 클라우드 구축은 미검증입니다.

## 문제 정의

정리할 PR, 접근 통제가 빠진 테이블, 담당자가 없는 문서를 발견해도 바로 수정하면 안 됩니다. 제안이 잘못됐거나 승인 범위를 벗어나면 자동화가 오히려 운영 위험을 만듭니다.

OptiMesh는 다음 질문을 실행 전에 확인합니다.

- 어떤 자원의 어떤 값이 바뀌는가?
- 현재 사용자가 그 변경을 승인할 권한이 있는가?
- 전체 제안 중 실제로 승인한 항목만 실행되는가?
- 실행 결과를 다시 읽어 확인했는가? 실패하거나 불확실한 결과를 성공으로 표시하지 않는가?
- 원본 스냅샷과 충돌 검사를 바탕으로 복구할 수 있는가? 누가 승인하고 실행했는가?

이 포트폴리오의 검증 대상은 이 통제 흐름입니다. 업무 시간 절감률, 고객 수요, 매출 효과는 아직 측정하지 않았습니다.

## 데모에서 확인할 수 있는 것

| 기능 | 현재 구현 |
|---|---|
| 진단 | 모의 GitHub PR 2개, Supabase RLS 테이블 2개, Notion 소유자 누락 페이지 1개 |
| 검토 | 3단 대시보드, SaaS·위험도 배지, Before/After JSON Diff |
| 승인 | 미선택 상태로 시작, 개별 체크박스·부분 승인, 명시적 확인창 |
| 실행 | 서버의 사용자·소유권·역할·선택 항목 재검증, 스냅샷 저장 후 실행·재조회 |
| 거절·피드백 | 화면 내 검토 거절로 기존 계획은 PENDING 유지. 수정 명령으로 새 계획 생성 |
| 복구 | 검증된 변경을 원본과 비교해 명시적으로 복구. 충돌·결과 미확정은 자동 재시도하지 않음 |
| 감사 | 실제 서버 기록의 ID·시각·사용자·역할·결과. 현재 컨텍스트에서 받은 기록을 읽기 전용 표시 |

기존 서버 Mock은 외부 SaaS API 토큰 없이 시작하지만 내부 사용자 인증을 생략하지 않습니다. 서버가 생성한 서명 identity와 loopback 전용 설정이 필요합니다. 프롬프트 5의 공개 브라우저 모의 데모는 이 서버 Mock과 별도이며 실제 인증 또는 DB 검증을 수행하지 않습니다.

## Workspace Health Score

```text
raw_score = 100 - (Critical × 15 + Medium × 5 + Low × 1)
display_score = min(100, max(0, raw_score))
```

원점수는 그대로 보존하고 화면 점수만 0~100으로 제한합니다.

| 초기 이슈 | 심각도 | 건수 | 감점 |
|---|---|---:|---:|
| 방치된 모의 PR | Medium | 2 | 10 |
| RLS 미설정 모의 테이블 | Critical | 2 | 30 |
| 소유자 미지정 모의 페이지 | Medium | 1 | 5 |

초기 점수는 `100 - 45 = 55`입니다. ADMIN으로 5개를 승인하면 재진단은 100, 롤백하면 55와 원래 자원 값으로 돌아옵니다. 점수는 서버의 실제 진단 응답에서 계산하며 UI 타이머로 바꾸지 않습니다. 이는 정의한 메타데이터 정책 점수이지 조직 전체의 보안 수준을 인증하는 지표는 아닙니다.

## HITL 거버넌스 아키텍처

```mermaid
flowchart TD
    UI[Next.js 대시보드: 진단·Diff·선택 승인] --> BFF[서버 BFF: 세션·Origin·CSRF 검증]
    BFF --> API[FastAPI: 인증된 identity·소유권·역할 확인]
    API --> PLAN[LangGraph: context_retriever → action_planner]
    PLAN --> WAIT[PENDING: executor 직전 중단]
    WAIT --> HUMAN[사람이 선택한 item IDs와 승인 확인]
    HUMAN --> CLAIM[서버 claim·권한·원본 Diff 재검증]
    CLAIM --> SNAP[DB 스냅샷 저장·commit]
    SNAP --> EXEC[executor / tool_executor]
    EXEC --> VERIFY[자원 재조회·영수증·서버 감사]
    VERIFY --> DB[(영속 계획·스냅샷·선택·감사)]
    DB --> RB[명시적 Rollback: 원본·현재 값 비교]
    RB --> VERIFY
```

- LangGraph는 `StateGraph + MemorySaver`, `interrupt_before=["executor"]`로 실행 전 중단합니다. MemorySaver 자체는 비영속입니다. API는 DB에 저장한 원래 계획과 영수증을 기준으로 재구성합니다.
- 승인 전에 원본 스냅샷을 저장하고, 실행 후 실제 값을 읽어 확인합니다. HTTP 200만으로 성공을 판단하지 않습니다.
- 실행 claim·lease/fencing·선택 영수증으로 중복 실행을 방어합니다. 원격 서비스까지 포함한 exactly-once를 보장하지는 않습니다.
- 롤백은 감사 기록을 지우는 기능이 아닙니다. 비교 가능한 자원 상태를 복구하고 ROLLBACK 기록을 추가합니다. '100% 원복' 검증도 비교한 Mock 자원 상태에 한정됩니다.

### 역할과 승인 범위

| 역할 | 허용 자원 | HIGH DB RLS 승인 |
|---|---|---|
| PM | Notion | 403 거부 |
| DEV | GitHub, Supabase | 허용 범위·원본 검증 후 가능 |
| ADMIN | 전체 지원 자원 | 허용 범위·원본 검증 후 가능 |

헤더 역할 전환은 명시적 로컬 Mock에서만 서버 검증 후 가능합니다. Production은 검증된 서버 identity의 역할로 고정됩니다. UI를 조작하거나 요청 body에 다른 역할을 넣어 권한을 올릴 수 없습니다. GitHub GH-02는 사용자 결정에 따라 **후보 진단만 하며 브랜치 삭제·복원은 차단**합니다.

### 계약 API

```text
POST /api/v1/scan
POST /api/v1/plan
POST /api/v1/plan/{plan_id}/approve
POST /api/v1/plan/{plan_id}/rollback
```

Reject를 저장하는 다섯 번째 업무 API는 없습니다. 화면에서 Reject해도 서버 계획은 PENDING으로 남으며 자원이나 감사를 변경하지 않습니다. 수정 피드백은 현재 지원하는 명령으로 다시 입력하고 새 계획 ID를 받아 검토합니다. 임의 자연어 피드백을 의미적으로 해석하는 기능은 아직 검증하지 않았습니다.

## 기술 구성

- Backend: Python 3.11+ 대상, FastAPI, LangGraph, pytest
- Frontend: Next.js App Router, TypeScript, Tailwind CSS, Shadcn/UI
- Local Sandbox: 영속 SQLite 자원·계획·감사
- PostgreSQL: Supabase용 migration·RLS 계약, 격리 PGlite SQL 검사. 실제 Supabase 연결·적용은 별도 단계

현재 로컬 검증 환경은 Python 3.14.4 / Node.js 22.22.1입니다. Python 3.11에서 별도 실행한 결과로 바꿔 말하지 않습니다.

## Quick Start

키 없는 공개 모의 데모만 보려면 `frontend`에서 설치 후 `npm run build`, `npm start -- --port 3100`을 실행하고 `http://127.0.0.1:3100/dashboard?demo=1`을 엽니다. 이 경로에는 Backend나 인증 환경변수가 필요하지 않습니다. 아래 절차는 기존 서버 Mock을 실제 API와 DB로 검증할 때 사용합니다. Windows 명령은 [개발 환경 인계](docs/WINDOWS_HANDOFF_2026-11-18_v1.md)를 참고하세요.

외부 SaaS 계정 없이 로컬에서 실행하는 방법입니다. 저장소 루트에서 시작합니다. 아래 설치 명령은 새 환경용이며, 이미 준비된 환경에서는 생략할 수 있습니다. 데모 모드를 공개 서버·reverse proxy에 노출하지 마세요.

### 1. 의존성 준비

```bash
# 저장소 루트
python3 -m venv backend/.venv
backend/.venv/bin/python -m pip install -r backend/requirements.lock
npm --prefix frontend ci --ignore-scripts --no-audit --no-fund
```

### 2. 터미널 A: 새 Mock DB 생성과 API 실행

```bash
# 저장소 루트
cd backend
.venv/bin/python -m app.cli --local-dir .data/portfolio-demo init
.venv/bin/python -m app.cli --local-dir .data/portfolio-demo serve --port 8100
```

`init`은 기존 초기화 디렉터리를 덮어쓰지 않습니다. 이미 있으면 기존 DB를 지우지 말고 새 디렉터리를 선택한 뒤 아래 프런트 경로에도 같은 디렉터리를 지정하세요. identity·키·JWT는 ignored `.data/`에 저장하며 출력하거나 브라우저에 붙여 넣지 않습니다. 최초 토큰이 만료되면 새 전용 fixture를 준비해야 합니다.

### 3. 터미널 B: 웹 실행

```bash
# 저장소 루트
PROJECT_ROOT="$(pwd)"
cd frontend
npm run build
OPTIMESH_APP_ORIGIN=http://127.0.0.1:3100 \
OPTIMESH_BACKEND_URL=http://127.0.0.1:8100 \
OPTIMESH_LOCAL_DEMO=1 \
OPTIMESH_ALLOW_LOCAL_PRODUCTION_BUILD=1 \
OPTIMESH_LOCAL_DATA_DIR="$PROJECT_ROOT/backend/.data/portfolio-demo" \
npm start -- --port 3100
```

현재 CSP는 개발 모드의 eval을 허용하지 않으므로 이 Quick Start는 `npm run dev` 대신 위 최적화 빌드를 사용합니다. CSP에 `unsafe-eval`을 추가하지 마세요. `OPTIMESH_ALLOW_LOCAL_PRODUCTION_BUILD=1`도 loopback 데모에만 사용합니다.

브라우저에서 `http://127.0.0.1:3100/dashboard`를 엽니다. `localhost`와 `127.0.0.1`을 섞지 마세요. 설정한 Origin·Host가 맞아야 합니다. 포트가 사용 중이면 두 서버의 실제 포트와 환경변수를 함께 바꾸세요.

1. **Mock Sandbox**를 켜고 **Quick Scan**으로 55점·이슈 5개를 확인합니다.
2. `전체 문제 해결`을 입력해 계획을 생성합니다. 아직 자원은 바뀌지 않습니다.
3. ADMIN으로 전체 또는 3개 항목만 선택하고 승인 확인창에서 실행합니다.
4. 실행 영수증·점수·메타데이터·감사를 확인합니다. **1-Click Rollback · 롤백 검토**에서 명시적으로 확인하면 원본으로 복구합니다.
5. 새 계획에서 Reject를 누르면 해당 검토는 실행할 수 없습니다. 명령 입력란에 `fix ids: pr-1,page-1`을 넣고 계획을 다시 생성해 범위를 수정할 수 있습니다.

## BA 기준선 5대 시나리오

자동화 테스트 경로는 `backend/tests/test_governance_scenarios.py`입니다. 각 사례는 새 SQLite·서명 identity를 사용하며 실제 FastAPI/Service/LangGraph/registry를 실행합니다. [최종 수락](docs/step4/ACCEPTANCE.md)과 [독립 검수](docs/step4/QA_REPORT.md)에 실행 출처·원문 경계를 기록했습니다.

| Case | 기준선 | 실제 결과 |
|---|---|---|
| 1 | 전체 스캔55 → 전체 승인 → 재스캔100 | PASS:5개 실행·verified 영수증5·감사5·실제100 |
| 2 | 5개 중 3개 부분 승인 | PASS:선택3개만 변경, 비선택2개 원본 유지, 실제80·감사3 |
| 3 | Reject → 수정 피드백 → 새 계획 | PASS:API의 별도 PENDING2 생성·옛 계획 불변 + 실제 화면 Reject/입력 보완 검증 |
| 4 | 실행 후 Rollback | PASS:원본 자원 정확히 복구55, ROLLBACK 감사5 추가·총10, 중복 효과 없음 |
| 5 | PM의 HIGH DB 승인 시도 | PASS:유효한 owner PM의 정확한403 Forbidden, 자원·계획·감사 불변 |

실제 focused 결과는 `5 passed, 13 warnings`, 전체 backend 회귀는 `452 passed, 13 warnings`, 격리 SQL은 `14 checks` 통과입니다. 독립 검수도 같은5개를 새 fixture에서 실행해 통과했습니다. 452에는5개가 포함되므로 반복 실행 수를 더해 고유 테스트 수로 표시하지 않습니다. 경고13개는 기존 LangSmith deprecation입니다.

백엔드 API 테스트는 checkbox나 Reject 버튼을 실제 클릭했다는 증거가 아닙니다. Case2·3의 화면 조작은 별도 실제 브라우저 보완 검증과 구분합니다. 서버 `REJECTED` 저장이나 live AI 피드백 해석을 테스트했다고 주장하지 않습니다.

```bash
# 저장소 루트
cd backend
.venv/bin/python -m pytest -q -p no:cacheprovider tests/test_governance_scenarios.py
.venv/bin/python -m pytest -q -p no:cacheprovider tests
```

프런트 기본 검사는 `cd frontend && npm test`, `npm run typecheck`, `npm run build`입니다. 일부 과거 검증 helper·테스트는 호스트별 임시 경로나 로컬 증거를 참조하므로 다른 환경에서 그대로 재현되는 portable CI로 보장하지 않습니다. SQL 검사는 backend에서 `npm ci --ignore-scripts --no-audit --no-fund` 후 `node verify_sql.mjs`로 실행합니다. PGlite는 운영 Supabase가 아닙니다.

## 현재 수락과 한계

- [Step2 수락](docs/step2/ACCEPTANCE.md): 어댑터·4POST·Mock. GitHub REST 코드는 transport double 검증이며 실제 계정 close/reopen은 미검증입니다.
- [Step3 수락](docs/step3/ACCEPTANCE.md) / [독립 재검증](docs/step3/QA_RECHECK.md): 대시보드·권한·부분 승인·복구. 첫 후보의 실패와 수정 이력도 보존했습니다.
- [Step4 최종 수락](docs/step4/ACCEPTANCE.md) / [독립 검수](docs/step4/QA_REPORT.md):기준선5개와 준비된 의존성 환경의 production QuickStart·실제 UI2 흐름을 로컬 수락했습니다. 전체 제품과 과거 StageB는 PARTIAL/PAUSED이며 새 단계의 로컬 PASS가 과거 실패 증거를 지우지 않습니다.
- `/favicon.ico`가 없어 콘솔404가 발생합니다. 실제 업무·DB 검증은 통과했지만 부가 console assertion이 실패한 브라우저 실행2·3의 RC1은 보존했습니다. 독립 검수는 이를 비차단 자산 누락으로 분류했으며 browser wrapper 전체가 RC0이라고 주장하지 않습니다. 새 환경의 pip/npm 설치·외부 서비스 연결은 시험하지 않았습니다.
- 로컬 planner는 규칙 기반입니다. 선택적 모델 호출 경로가 있다는 이유로 자유 요청·정책 해석 AI가 완성됐다고 주장하지 않습니다.
- 메타데이터는 관찰한 자원만, 감사는 현재 컨텍스트에서 수신한 서버 기록만 표시합니다. 갱신은 수동 진단·응답 기반이며 true push, 전역 inventory/history, DB 관리자까지 막는 감사 불변성은 지원하지 않습니다.
- 실서비스 Auth/JWKS/TLS·운영 다중 세션·실제 SaaS/LLM·원격 migration·배포는 별도 미검증입니다. 로컬 세션은 프로세스 메모리 기반이고 운영 세션은 Origin에 결합한 암호화 쿠키입니다. refresh와 중앙 강제 폐기 저장소는 없습니다.

## 제품 방향과 저장소

본제품은 **Jira Cloud + Confluence Cloud의 담당자·업무·문서 정책 운영(1)**, 응용은 **Salesforce CRM 직무 역량 검증(+1)**입니다. 최종 제출 전 NAVER WORKS 연동이 필수입니다. 이 신규 연동과 업무 CLI는 아직 구현하지 않았으며 현재 CLI 명령은 `init`, `serve`뿐입니다. 회사 맞춤 CRM 하나로 제품을 바꾸지 않습니다. 방향 결정은 [PROJECT_DIRECTION](docs/PROJECT_DIRECTION.md), 현재 단계·보류는 [STATE](STATE.md), 체크포인트 공개 범위는 [CHECKPOINT](docs/CHECKPOINT.md)를 따릅니다.

```text
backend/app/                 API·인증·LangGraph·저장소·어댑터
backend/tests/               계약·회귀·BA 기준선 테스트
frontend/src/                대시보드·BFF·Diff·승인 UI
supabase/migrations/         PostgreSQL 스키마·RLS 계약
docs/                       설계·단계별 정제 수락 보고
```

비공개 저장소에도 토큰·키·실제 DB·개인 원본·원시 대화·브라우저 프로필을 올리지 않습니다. 원시 테스트 로그·스크린샷·고정 후보·임시 fixture는 로컬 ignored 증거로 보존하므로 일부 보고서의 증거 링크는 원격 저장소에 없습니다. 과거 단계의 세부 기록은 해당 수락 문서에서 확인합니다.
