# OptiMesh 작업 상태

## 2026-12-07 최종 로컬 검증

공개 Apache Kafka Jira와 Confluence의 읽기 전용 조회, 로컬 담당자 변경안과 묶음 충돌 검증을 완료했다. 현재 구현과 실계정 미검증 범위는 [README](README.md)에 정리했다.

## 2026-11-18 배포 구성 검증 당시 기록

**프롬프트 6 배포 구성의 로컬 검증(2026-11-18).** 기존 Docker/Uvicorn/BFF/Vercel 설정을 재사용하고 Render Blueprint, Railway config, FRONTEND_URL의 선택적 정확한 HTTPS CORS와 worker/정상 종료 대기 옵션, DEVOPS.md를 추가했다. 기존 API/DDL 계약과 프런트는 유지했다. Backend461/SQL14 통과, 기존 경고13개 유지. 호스팅 설정은 로컬 구조/경로 검사이며 원격 provider schema 승인이나 실제 배포가 아니다.

최신 근거는 `docs/step6/ACCEPTANCE.md`, 최초 구축 순서는 `DEVOPS.md`다. 계정/비밀/도메인과 Docker/호스팅 CLI를 사용하지 않아 실제 SaaS/Auth/TLS/컨테이너/클라우드는 미검증이다. 다음은 사용자 검토 후 호스팅 하나를 선택하고 계정과 비밀을 준비해 첫 Preview를 수락하는 것이다. 최초 검증 전에 자동 공개 배포를 켜지 않으며 기존 서버 사전 등록 연결 결정과 과거 제한을 유지한다. WSL은 사용하지 않았다.

## Step5 마감 시점 역사 기록

**이전: 프롬프트 5 로컬 구현과 배포 준비 패키지 검증(2026-11-18).** 랜딩, 사용자 가정 ROI, `/dashboard` 분리, 서버와 분리된 공개 브라우저 모의 데모, 서버 등록 연결 선택 모달, 암호화 운영 세션 쿠키와 Docker/Vercel 배포 파일을 추가했다. 사용자는 기존 계약 유지와 서버 사전 등록 연결을 선택했다. 브라우저 PAT/Service Key 수집, OAuth, 새 연결 API, mock_mode 필드는 추가하지 않았다. 기존 4POST, 원본 계약과 migration은 불변이다.

Windows의 실제 결과는 backend457, frontend39, 타입/production build, SQL14 통과다. 최종 브라우저 모의55/100/55, 감사5/10, 업무API0, 새로고침55/감사0, PM HIGH 차단, 설정 모달 Escape 초점 복귀와375px 가로 넘침 없음을 확인했다. 실제 SaaS/운영 Auth/TLS/배포 검증이 아니며 Docker CLI도 없어 이미지 빌드는 미검증이다. 현재 근거는 `docs/step5/ACCEPTANCE.md`, 운영 설정은 `DEPLOYMENT.md`다. 다음은 사용자 검토와 명시적 후속 지시이며 자동 공개 배포나 실계정 쓰기를 시작하지 않는다. 과거 StageB와 roadmap 한계는 유지한다. Hermes/WSL은 사용하지 않았다.

## Step4 마감 시점 역사 기록

**이전: 프롬프트4 / Step4 LOCAL PASS(2026-11-17).** `backend/tests/test_governance_scenarios.py`에 정확히5개 BA 기준선을 추가하고 포트폴리오 README를 작성했다. 생산자/부모/독립 focused5 모두 PASS, 부모/생산자 full452·SQL14 PASS이며 중복 실행 수는 합산하지 않는다. 실제 DB의 case별 점수100/80/55/55/55, 감사5/3/0/10/0을 대조했다. 실제 checkbox3개 선택 및 Reject→명시적 feedback→새 PENDING2 브라우저 보완2개도 검토했다. 독립판정은 `docs/step4/QA_REPORT.md`, 최종권위는 `docs/step4/ACCEPTANCE.md`다.

README QuickStart는 현재 CSP와 충돌한 dev 대신 기존 production build/start와 명시적 loopback opt-in을 사용한다. 보안정책은 바꾸지 않았다. favicon404는 비차단 누락으로 분류했고 parent browser2/3의 부가 assertion RC1은 그대로 보존한다. Prepared dependencies 환경 검증이지 clean install/live/배포 수락이 아니다. 기존4POST·권한·계약·DDL·locks·production code·원래 테스트는 불변이다. 화면Reject/PENDING·규칙feedback/observed metadata 경계를 유지한다.

현재 후속은 정제 test/README/문서의 기존 PRIVATE/main 체크포인트 감사·동기화·원격확인 후 새 사용자 지시 대기다. 전체제품/옛StageB PARTIAL/PAUSED 및 외부연결/배포/로드맵 미검증을 해제하지 않는다. AGENTS의 과거 최종편집 차단도 재시도하지 않았다.

### Step3 마감 시점 역사 기록

**이전: 프롬프트3 / Step3 frontend LOCAL PASS(2026-11-17).** 3단 UI·멀티SaaS/위험도/JSON Diff·부분 승인·화면 내 Reject·서버 검증 Mock 역할 전환·관찰 메타데이터/서버 감사·수동 롤백을 구현했다. candidate1 독립 FAIL3건과 원문을 보존한 채 원래 FE owner가3제품파일만 한정 수리했고, 부모 고정 candidate2 120파일/tree `e75cbf1dc42add35d1421517d47abc116978c5abc1bd41f0d2f02577364b7d04`를 독립 재수락했다. 프런트35/type/build·backend447/SQL14 회귀, 원래 독립5·신규49·canonical browser36 PASS는 각각의 근거이며 합산 고유 총계가 아니다. 실제 PM55→60→55 / DEV55→95→55 / ADMIN55→100→55, 확정 부분 실행55→60→명시적 UI복구55와 실제 DB/감사를 대조했다. 최신 권위는 `docs/step3/ACCEPTANCE.md`, `QA_RECHECK.md`, `STATIC_REVIEW_C2.md`다.

현재는 검토 소스·정제 문서의 PRIVATE/main 체크포인트 감사·동기화·원격SHA 확인 후 새 지시를 기다린다. 배포/실제 SaaS·Auth/JWKS/TLS/live LLM/운영 다중세션은 미실행이다. Reject=화면 검토 거절/서버 PENDING, 메타데이터=관찰 범위, 감사=현재 컨텍스트 read-only/응답 기반이며 push/전역 불변성을 주장하지 않는다. 기존4POST·권한 범위·GH-02 삭제/복원 차단은 유지했다. 전체제품·옛 StageB는 PARTIAL/PAUSED이고 다음 로드맵 구현을 자동 시작하지 않는다. AGENTS 최종상태 수정의 과거 차단은 재시도하지 않았다.

### Step2 마감 시점 역사 기록

**이전: 프롬프트2 / Step2 backend LOCAL PASS(2026-11-16).** 추상 어댑터5메서드·GitHub GH-01 REST·진단 전용 GH-02·실제 registry의 Mock55→100→55·호환4POST routes를 구현했다. **사용자 확인대로 GH-02 브랜치 삭제·복원은 차단**한다. 최초 독립 QA가 다음 PR 페이지 누락을 발견하여 candidate1 FAIL을 보존하고 GitHub 소스 하나만 제한 수리했다. 부모 고정 candidate2 74파일과 별도 QA의 동일51개+추가보안10, 기존275/Step2 172/SQL14/부모 실제HTTP9가 모두 통과했다. 부모는 원문·실제RC·동일assertion·해시를 대조했고 수정본 독립 정적 리뷰도 통과했다. 프런트 unit10/타입만 이번에 재확인했으며 과거 브라우저 QA를 재개하지 않았다. 최종 기준은 `docs/step2/ACCEPTANCE.md`, `QA_RECHECK.md`다.

다음은 검토한 소스·정제 보고의 비공개 체크포인트 동기화 및 원격 SHA 확인이고, 이후 새 사용자 지시를 기다린다. 실제 GitHub 계정·Link 별칭 호환·Supabase/JWKS/TLS/live LLM/배포는 미검증이다. Jira/Confluence·Salesforce·NAVER WORKS 연동, 업무CLI, 의미 기반 AI, 기존 결합 브라우저 QA 수리는 자동 시작하지 않는다. 전체 제품 및 옛 Stage B 결합 QA는 PARTIAL/PAUSED다.

### 프롬프트2 수신 전 준비 기록

**수신 전 역사: 프롬프트2 접수·대조 준비 완료(2026-11-16).** 사용자 승인 기준은 1+1·Web + CLI다. `docs/PROMPT2_READINESS.md`에 이번 실제 실행 결과(Python43/기존13 warnings, SQL14, 승인 데모, frontend unit10/type/build, CLI help 모두 RC0), 4POST AST 대조·원래 계약/001 불변, 세션3개 closed/archived=false/pending0를 기록했다. 사전 검사 후 추적 파일127개 불변을 확인하고 문서만 갱신했다. 프롬프트2 원문은 아직 수신하지 않았고 신규 기능·독립 결합 QA·원격 변경·배포는 시작하지 않았다. 다음은 원문 요구사항을 기존 구현/계약/보류 사항과 대조하는 것이다.

### 앞선 방향 정정 기록

**2026-11-16 사용자 정정 반영:** 현재 권위는 `docs/PROJECT_DIRECTION.md`다. **Jira Cloud + Confluence Cloud 본제품 + Salesforce CRM 응용의 1+1**이며 담당자·업무·문서 정책 점검과 사람의 선택 승인·검증·조건부 복원이라는 원래 MeshMesh 벤치마킹 루프를 유지한다. 직전 Salesforce-first/Jira-Confluence 보류 제안은 철회됐다. 사용자는 현대오토에버 **신입공채**를 목표로 하므로 별도 경력공고의 3년 요건을 적용하지 않는다. **NAVER WORKS는 최종 제출 전 필수.** `docs/CLI_DESIGN.md`에는 Web/API 공통 코어를 쓰는 운영 CLI를 제안했으며, 실제 `app.cli --help` RC0에서 현재 명령은 init/serve뿐임을 확인했다. 신규 서비스·업무 CLI는 미구현이다. 이번에는 방향/CLI 문서와 진입점만 갱신·비공개 GitHub 동기화한다. 코드/CONTRACTS.json/마이그레이션은 변경하지 않고 후속 QA도 PAUSED로 유지한다. **다음 트리거는 프롬프트2 수신 후 기존 구현·계약·보류 상태와의 대조이지, 이 문서만을 근거로 한 자동 구현 재개가 아니다.**

### 아래는 2026-11-15 중단 시점의 구현 상태 기록

2026-11-15 22:54 KST 사용자 지시로 오늘 작업 종료. **프롬프트0 준비/계약 및 프롬프트1은 재검증 PASS**: 원래43테스트/SQL14/부분55→60·전체55→100 데모 모두 RC0. 보고서 docs/verify-step0-step1/REPORT.md. **후속 StageB는 PARTIAL/PAUSED, 최종 독립 수락 없음**. 독립 QA의 승인 Dialog Escape 후 포커스 복귀 관측은 미수리 보류이며 docs/stage-b-qa/run-1/PAUSED.md에 실패·중단 증거 보존. backend/frontend/QA 세션 모두 idle·pending permission0 확인. 사용자 새 지시 전 자동 개발·수리·추가 QA·배포·GitHub 생성/업로드를 시작하지 않는다. 작업 중단 당시 GitHub는 제안만 했고 .git은 미초기화였다. 이후 사용자가 **별도 private 저장소 생성·커밋·업로드만 허용**했으므로 해당 소스 체크포인트 업로드는 예외로 수행한다. 이는 개발·수리·추가 QA 재개나 배포 승인이 아니다. 저장소 내용/보류 상태는 docs/CHECKPOINT.md를 따른다.

아래 내용은 이전 StageA/repair 시점의 **역사 기록**이며 최신 상태·다음 단계의 권위가 아니다. 최신 단계는 docs/CONTINUATION_PLAN.md와 위 재검증/중단 보고서를 참조한다.

## 계약과 구현

CONTRACTS.json, 001 migration, Step1 증거 및 manifest 변경 없음. StateGraph + MemorySaver, interrupt_before=["executor"], callable tool_executor 유지. DB 원본 plan UUID로 복원하는 선택적 persisted_plan_id seam만 기존 코어에 추가했다. 공개 상태 enum에 FAILED/AUDITED/UNKNOWN을 추가하지 않았다.

FastAPI의 scan/plan/approve/rollback 구현. JWT identity에서 actor UUID·server app_metadata 역할을 유도하고 소유권을 모든 endpoint에서 검사한다. PM notion / DEV github+supabase / ADMIN 전체라는 기본 서버 정책과 body_role mismatch 거부를 적용한다. local mode는 명시적·서명 token·loopback 전용이다.

SQLite dev/test 또는 실제 psycopg PostgreSQL 저장소를 제공한다. 추가 002 내부 테이블에 sandbox 자원·claim·선택·영수증·오류를 영속 저장한다. 원본 hash와 live before-image를 검사하고 snapshot을 먼저 commit한다. 쓰기/재조회/감사 실패는 EXECUTED 금지. 만료 claim은 fence하고 UNKNOWN 내부 결과를 기록하며 쓰기를 재생하지 않는다. rollback은 실제 시도/변경 영수증과 snapshot으로 제한하고 후속 변경 충돌을 거부하며 검증 성공 때만 ROLLED_BACK이다.

## 실제 실행 증거

- 기존 회귀 43 passed / 신규 55 passed, 분리 합계 98. 각 실행의 13 warnings는 의존성의 Python 3.14 deprecation이다.
- 실제 uvicorn loopback HTTP: 부분 55→60→서버 재시작→중복 없음→55, audit 2개. 전체 55→100→55, audit 10개. 익명/교차 소유권/역할 불일치 거부.
- 별도 프로세스 claim 경쟁, 실제 child os._exit(17) 뒤 부분 실행 복구·fencing·rollback, 감사 SQL 실패와 stale diff/손상 snapshot 등을 검증했다.
- PGlite 001 14개 + 002 8개 검사, 실제 psycopg SQL 저장소 + LangGraph 55→100→55 성공. wire probe는 단일 비TLS 연결 재사용이며 원격 PostgreSQL TLS/다중 세션 검증이 아니다.
- 일괄 최종 runner에서 OpenAPI helper import 오류 1건이 있었고 별도 경로 수정 후 생성 RC=0. 변경 없는 테스트를 재실행하지 않았다. 초기 실패와 각 RC를 모두 보존했다.
- 상세 인계: docs/stage-a/API_HANDOFF.md, OpenAPI: docs/stage-a/openapi.json, 증거/RED/GREEN: docs/stage-a/evidence/, 실행 보고: docs/stage-a/EXECUTION_REPORT.md.
- Python 3.14.4; FastAPI 0.163.1, Uvicorn 0.54.0, PyJWT 2.15.1, psycopg 3.3.9, LangGraph 1.2.22. backend venv/lock만 사용했다. 시스템 apt/daemon/Hermes/전역 패키지 변경 없음.

## 외부 차단·한계

실제 Supabase DSN/로그인 권한/CA, issuer/JWKS, auth.users 및 server app_metadata 역할/소유권 provisioning이 없다. 원격 migration·실제 JWT/TLS 연결·배포는 미실행이며 credential은 안전한 환경으로 주입해야 한다. SQLite를 Supabase라고 부르지 않는다. production repository도 현재 DB sandbox metadata만 다루고 실제 SaaS를 호출하지 않는다.

MemorySaver는 영속화하지 않으며 DB 재구성으로 보완한다. DB 손실·관리자 조작·원격 네트워크 exactly-once를 보장하지 않는다. failed/중단 rollback 자동 이어하기와 운영자 재조정 UI/endpoint는 미구현이며 안전하게 차단한다. local token은 1시간이며 refresh endpoint는 없다. 원격 LLM/SaaS adapter와 web client는 QA 뒤 후속 범위다.

## Repair-1 — B1/N1 정책 명확화와 검증

- B1: 모든 업무 endpoint는 검증된 서버 관리 PM/DEV/ADMIN 역할을 요구한다. 누락·null·미인식·잘못된 app_metadata/역할은 API 경계에서 DB 호출 전 정제된 401/403으로 거부한다. user_metadata/body로 대체하지 않는다. 기존 소유권·역할별 자원 범위는 유지한다.
- N1: apply의 attempted marker와 실제 쓰기 각각의 트랜잭션, finish의 감사/완료 트랜잭션에서 authoritative token/phase/lease를 workspace 잠금 아래 검사한다. 만료 시 claim_expired, 묵시 갱신/receipt/자원/audit 쓰기 없음. 유효 claim의 갱신과 기존 recover의 UNKNOWN/fencing/무재생 의미는 유지한다.
- 실제 RED 42 failed/66 passed → 집중 GREEN 108 passed. 기존 회귀 98 passed와 수정하지 않은 원본 QA 10 passed를 수정 후 각각 한 번 실행했다. 각 pytest 실행은 13개 기존 의존성 경고를 포함한다.
- 실제 loopback uvicorn restart/rollback 흐름 1회, PGlite 추가 8 checks + 실제 psycopg/LangGraph 흐름 1회 모두 RC=0. 신규 원문은 docs/stage-a-repair-1/evidence/에만 저장했다.
- QA의 candidate-1 FAIL/verdict, 원본 테스트, 과거 증거/manifest·계약·migration·locks·ignore는 보존한다. 원본 QA 재실행 통과는 독립 재승인이 아니다. 수정 hash/lineage는 docs/stage-a-repair-1/artifacts.json, 보고는 REPORT.md다.
- B1은 교차 tenant/승격 입증이 아닌 read 정책 모호함, N1은 중복 실행 입증이 아닌 expiry 의미 차이였다. 그 외 N2(중단 rollback 자동 이어하기 없음)와 live Supabase/JWKS/TLS/다중 세션/원격 exactly-once 한계는 그대로다. 추가 단계는 시작하지 않았다.
