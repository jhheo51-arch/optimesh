# Step4 BA baseline — 생산자 테스트 전달

2026-11-17 KST. 지정한 `backend/tests/test_governance_scenarios.py`에 **정확히5개 baseline 함수**를 추가했고 첫 실제 실행은 **5 passed, 13 warnings, RC0**이었다. 사용자 지시대로 이미 구현된 동작의 characterization이며, RED를 만들려고 기존 제품/테스트를 바꾸지 않았다. 생산 코드 변경이나 수리는 없다.

기준 HEAD는 전달받고 최초 읽기 검사로 확인한 `73711326e64c649724864d29bec48ea9931475bd`다. 시작 시 부모 입력 `docs/step4/IMPLEMENTATION_BRIEF.md`가 이미 존재했다. 최신 `docs/step2/ACCEPTANCE.md`의 backend LOCAL PASS, `docs/step3/ACCEPTANCE.md`의 frontend candidate2 LOCAL PASS 및 전체 제품/옛 StageB PARTIAL/PAUSED 경계를 읽고 유지했다. 이번 전달은 부모의 Step4 수용/README/브라우저 수용을 대신하지 않는다.

## 전달 파일과 실행 범위

- `backend/tests/test_governance_scenarios.py`: 새 baseline5개, 공통 fixture/assertion helpers. parameterization이나 생성 테스트로 수를 늘리지 않았다.
- `docs/step4/producer/REPORT.md`: 이 보고서.
- `docs/step4/producer/SETUP.md`: 기존 로컬 의존성에서 재실행하는 명령/전제.
- 로컬 전용 증거: `docs/step4/producer/evidence/ba-20261117-01/` (이하 E). 기존 `/docs/**/evidence/` ignore 패턴을 읽어 해당 경로가 제외 대상임을 확인했다. Git publication/index 감사는 부모 소유다.

TDD 스킬을 읽고 적용했으며, 이번 사용자 지시가 허용한 **즉시 GREEN characterization**을 사용했다. 코드 구현을 앞세우거나 최초 실행 결과를 지우지 않았다. 기존 backend/app, frontend, 계약/DDL/lock/dependency, 기존 테스트 및 Step2/Step3 문서는 읽기 전용으로 유지했다. root README/AGENTS/공유 상태 문서를 수정하지 않았다. 새 agent/runtime/profile/permission 변경, 설치/다운로드/배포/commit/push도 없다.

## 실제 구현 경로와 fixture

각 함수마다 function-scoped pytest `tmp_path`에 새 SQLite, owner/workspace UUID, 메모리 내 무작위 local signing secret을 만든다. 실제 `create_app` → FastAPI TestClient → JWT verifier/owner/scope → Service/LangGraph → AdapterRegistry의 `MockSandboxAdapter` → `IntegratedStore`/SQLite 경로다. 점수/receipt/응답을 대역으로 반환하지 않는다. 별도 SaaS 토큰 없이도 **서명된 로컬 identity는 필수**이며 테스트가 API Bearer 인증을 실제 사용한다.

서버 기본 scope가 PM=Notion, DEV=GitHub/Supabase, ADMIN=전체인지 fixture에서 확인한다. planner는 테스트 프로세스에서 명시적으로 rule로 선택하고 기존 `fix all`, `fix ids: ...` 문법만 사용한다. 생산 parser나 모델을 확장하지 않았다. canonical RLS metadata는 backend `Critical`, Supabase, `{"rls":false}→{"rls":true}`이며 현재 UI의 HIGH 표시 대상이다(`frontend/src/lib/review.ts` 읽기 확인). 새 HIGH backend enum/요청 필드를 만들지 않았고 TypeScript riskFor를 Python으로 실행했다고 주장하지 않는다.

환경은 각 child에 PATH/locale/timezone과 필요한 로컬 변수만 전달했다. HOME/TMPDIR/TMP/TEMP/XDG config/data/cache/runtime, npm cache와 pytest basetemp를 모두 E/private/<component>/ 아래에 둔다. provider/credential/proxy/tracing 환경을 상속하지 않았고 PYTHONDONTWRITEBYTECODE=1, pytest no:cacheprovider를 사용했다. 생성 JWT/secret을 출력하거나 공용 문서/코드에 저장하지 않았다. SQLite/private artifacts는 ignored E에만 있다.

## Case1–5 실제 결과

아래 ID의 공통 prefix는 `backend/tests/test_governance_scenarios.py::`다. 첫 focused 실행에서 **각 ID 모두 PASSED**였으며, E/02-focused-first.stdout에 그 원문이 있다. E/case-outcomes.json은 그 첫 실행의 실제 SQLite5개를 read-only로 다시 읽어 만든 저장 결과이며 fabricated API 응답이 아니다.

| Case / test ID | 실제 검증 / 결과 |
| --- | --- |
| 1 — `test_case1_full_diagnose_pending_approve_verify` | 실제 scan55/raw55, 정확히5 이슈: GitHub Medium2, Supabase Critical2, Notion Medium1. ID/kind/provider/ref/Before/After/실제 DB metadata도 oracle와 대조했다. scan은 전체5테이블 row 불변. plan5는 PENDING/NEW, snapshot 없음, 자원/감사/워크스페이스 불변. ADMIN5 승인 후 EXECUTED, 일치하는 verified receipts5/actual5, 선택 원본 snapshot5, server actor의 REMEDIATE SUCCESS 감사5, durable 상태와 score100. 실제 rescan100/issues0. **PASS** |
| 2 — `test_case2_exact_three_provider_selection` | 전체5 제안에서 `page-1, pr-1, table-1` 정확히3개/3 providers를 ADMIN이 승인했다. approved IDs/receipt IDs/targets/snapshot3/감사3이 정확히 일치하고 server actor는 서명 identity owner/ADMIN이다. 선택3의 value만 After로 변경, 비선택 `pr-2, table-2`의 raw metadata row가 그대로다. 최종 실제 score80/issues2. **PASS** |
| 3 — `test_case3_pending_review_feedback_creates_distinct_scoped_plan` | 원래 full5 plan을 PENDING으로 둔 채 `fix ids: pr-2, table-2`로 다른 UUID의 PENDING plan2개 scope를 생성했다. 새 prompt/원본 plan JSON/옛 row·control 완전 불변/양쪽 snapshot 없음/approved·receipt 없음/자원·감사0 변경/score55를 확인했다. 새 plan/control 저장만 발생한다. **PASS (API seam only)** |
| 4 — `test_case4_rollback_restores_resources_and_preserves_audit` | 실제 full5 실행100 후 rollback endpoint 호출. 원래5개 자원의 모든 metadata/value 및 DB resource row가 정확히 복원되고 scan55/issues5다. ROLLED_BACK이 DB/control에 영속화되고 rollback verified receipts5/actual Before5/서버 actor/snapshot을 대조했다. 기존 REMEDIATE 감사5의 ID/내용/시각을 보존하며 올바른 plan/resource/actor/SUCCESS의 ROLLBACK 감사5 추가, 총10과 DB/API 일치. 중복 rollback200은 응답과 모든 저장 row 불변(추가 자원/receipt/audit 효과 없음). **PASS** |
| 5 — `test_case5_pm_owner_cannot_approve_high_rls` | 같은 workspace의 유효한 owner PM 서명 identity로 read/plan 성공 후 canonical Critical/HIGH RLS table-1 승인을 `actor_role=PM`으로 시도했다. **정확히403 Forbidden / scope_forbidden**이다. 익명401/역할불일치/disabled UI를 대신 사용하지 않았다. 자원·감사·status·snapshot·workspace·control 등 전체5테이블 row 불변, PENDING/NEW/snapshot None 유지. 같은 PM 토큰의 body만 ADMIN으로 바꾼 부가 요청도403/role_mismatch이며 승격되지 않는다. **PASS** |

Case2의 selected ID JSON은 브라우저 checkbox가 보낼 payload의 API 대응 검증이다. Python이 native checkbox를 클릭한 증거가 아니다. Case3도 실제 Reject/textarea 조작을 수행하지 않았다. 현재 Reject는 화면 검토만 닫으며 backend는 PENDING인 것이 계약이다. fictitious reject route, approve([]), 로컬 boolean/dict를 Reject 성공 증거로 쓰지 않았다. **부모의 native Case2 checkbox 및 Case3 Reject→textarea 수정→regenerate companion은 별도 대기**다. 임의 자연어 feedback 해석/live AI를 수용하지 않는다.

Case4의 “100% restore”는 비교한 Mock resource state의 정확한 복원이다. 감사 삭제/시간 역전/외부 알림 취소/실제 SaaS의 모든 부수효과 복원을 뜻하지 않는다. PM 차단은 canonical HIGH RLS에 대한 **기본 서버 provider scope 정책**을 검증한 것으로, 별도 backend HIGH enum 기반 범용 권한 모델을 주장하지 않는다.

## 첫 실행 / 전체 회귀 / 수집 수치

모든 cwd는 `/home/jhheo51/projects/optimesh/backend`, Python은 기존 backend/.venv다. 정확한 argv(절대 basetemp 포함), cwd, UTC, 실제 child RC, stdout/stderr 별도 경로는 각 E/<label>.json에 저장했다. stdout/stderr를 합치거나 이전 성공 수를 새 실행으로 재사용하지 않았다.

| 실행 / label | 명령 핵심 | 실제 결과 |
| --- | --- | --- |
| `01-baseline-collection` | `.venv/bin/python -m pytest tests --collect-only -q -p no:cacheprovider` | **447 tests collected**, 13 warnings, RC0. 새 파일 작성 전 원본 수집이며 실행 PASS447로 부르지 않는다. |
| `02-focused-first` | `.venv/bin/python -m pytest tests/test_governance_scenarios.py -v --tb=short -p no:cacheprovider` | **5 collected / 5 passed**, 13 warnings, **RC0**, 1.94s. 첫 실제 실행, 변경 없이 그대로 보존. |
| `03-full-regression` | `.venv/bin/python -m pytest tests -q --tb=short -p no:cacheprovider` | **452 passed**, 13 warnings, **RC0**, 39.25s. 기존447 + 신규5의 전체 backend 실행. |
| `04-sql14` | `node verify_sql.mjs` | **14 checks**, **RC0**, isolated PGlite runtime/auth stand-in. 원본 SQL/원격 DB는 수정하지 않았다. |

전체452에 focused5가 이미 포함되므로 457개의 고유 테스트라고 합산하지 않는다. SQL14는 pytest 수와 별도다. 경고13개는 기존 LangSmith asyncio deprecation이며 설치/핀 변경으로 숨기지 않았다. 실제 요약은 E/results.json, per-case 저장 결과는 E/case-outcomes.json이다. 결과 집계 스크립트는 실제 로그의 수와 case ID, 저장 DB의 최종 score `[100,80,55,55,55]` 및 audit count `[5,3,0,10,0]`를 대조했다.

## 별도 assertion 검증 — baseline 아님

생산 파일이나 baseline assertion을 바꾸지 않고, ignored E/negative_plugin.py를 **별도 child/별도 fixture DB/선택된 한 case**에서만 로드했다. 정상 full run에는 이 plugin/환경을 적용하지 않았다.

| label | 의도적 테스트 fixture 위반 | 실제 기대 실패 |
| --- | --- | --- |
| `05-negative-auth` | 새 Store 인스턴스의 PM 서버 scope에 Supabase를 고의로 추가한다. 토큰/요청 role은 계속 PM이다. | Case5의 실제 승인 응답이200이 되어 **200 == 403 assertion 실패**, 1 failed / RC1. 권한 정책이 잘못 열리면 baseline이 이를 잡는다. |
| `06-negative-restoration` | 실제 rollback endpoint가200/ROLLED_BACK을 반환한 직후 같은 로컬 DB의 table-1 값을 고의로 true로 훼손한다. | Case4의 **case.resources() == original assertion 실패**, 1 failed / RC1. 상태 label만으로 복원 성공을 판단하지 않음을 확인한다. |

두 RC1은 계획된 test-validation fault의 검출이며 **새 baseline2개/제품 결함/자연발생 TDD RED가 아니다**. 숨기거나 RC0으로 정규화하지 않았다. 운영 정책·configuration 파일·migration·영속 제품 코드를 수정하지 않았으며 해당 child가 종료하면 주입은 끝난다. 5 baseline 함수와 전체452의 정상 결과는 별도로 그대로 보존한다.

## 소스 불변 / 전달 경계

E/source-before.json과 source-after.json의 **94개 파일 해시가 모두 일치**했다. 범위는 실제 backend app/기존 테스트/스크립트, 계약·001/002·dependency pins 및 기존 Step2/Step3 Markdown과 위험도 mapping 참고 소스다. 전체 저장소/모든 외부 프로필의 불변 해시라고 확대하지 않는다. 새 테스트는 E/test-before-regression.json의 SHA와 전체 회귀 후 SHA가 같고 AST로 정확히5개 test 함수/parameterization 없음도 확인했다.

전달3파일의 SHA와 실행/불변 증거 해시는 E/manifest.json에 있다. E의 HOME/tmp/cache/DB/원시 로그/negative-control plugin/runner/manifest는 로컬 전용이며 업로드 대상이 아니다. 기존 source/contract/migration/test/report/evidence를 덮어쓰지 않았다. root README·현재 shared docs·Git·브라우저 통합·최종 acceptance는 부모 TED의 별도 작업이다.

## 한계와 다음 경계

이5개는 **인증된 FastAPI TestClient의 in-process API + 실제 SQLite** 검사다. 실제 listening HTTP/uvicorn/native browser 클릭을 이5개로 수행했다고 주장하지 않는다. 이번 Step4 생산자는 기존 실제 HTTP helper나 과거 브라우저 QA를 다시 실행하지 않았다. 부모가5/full을 replay하고 Case2/3 native companion 및 portfolio README를 독립 검토해야 한다.

실제 GitHub/Supabase/Auth/JWKS/TLS/production multisession/live LLM/배포는 이번에 검증하지 않았다. SQL14는 운영 Supabase가 아니다. GH-02 branch 삭제/복원 차단, 기존 원격 UNKNOWN/부수효과 한계, 전체 제품 PARTIAL/PAUSED 및 본제품+Salesforce/NAVER WORKS/CLI 로드맵 미구현 경계를 유지한다. 승인된 테스트/보고 범위에서 종료하며 자동 다음 단계나 수리를 시작하지 않는다.
