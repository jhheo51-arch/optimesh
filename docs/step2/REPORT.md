# Step 2 구현 보고서 — 생산자 검증

2026-11-16. 기준 HEAD: `7f0532d046056c8ef6a8a25ba582c9acf34c6132`.
이 보고서는 승인된 Step 2 백엔드 범위만 다룬다. 전체 제품의 PARTIAL/PAUSED 판정, 과거 Stage B 판정 및 독립 QA를 갱신하지 않는다. 커밋/푸시, 설치, 배포, 원격 마이그레이션, 실제 계정 호출은 하지 않았다.

## 구현 파일과 기존 구현의 조정

| 파일 | 역할 |
| --- | --- |
| `backend/app/adapters/base.py` | Protocol을 실제 ABC로 변경. 요청한 다섯 메서드는 abstractmethod. `DurableLifecycleAdapter`가 기존 collect/read/write/restore 훅과 단일 durable Service 실행을 연결한다. |
| `backend/app/adapters/github_adapter.py` | 공식 REST의 단일 GitHub 구현. GH-01, opt-in GH-02, 승인된 PR 상태 변경. |
| `backend/app/adapters/github.py` | 기존 import를 새 구현으로 재수출한다. 별도 원격 실행 구현은 없다. |
| `backend/app/adapters/mock_adapter.py` | 실제 durable Store를 사용하는 concrete `MockSandboxAdapter`. 고정 점수 응답이나 별도 메모리 데모가 아니다. |
| `backend/app/adapters/registry.py` | inline mock을 새 클래스로 교체. 기존 `MockAdapter`는 동일 클래스 별칭. 원격 adapter에는 workspace/암호문 binding을 부여한다. |
| `backend/app/adapters/config.py` | GitHub 전용 선택 필드 `branch_diagnostics: bool` 검증. 생략한 기존 설정을 수정하거나 재암호화하지 않는다. |
| `backend/app/service.py` | 진단 전용 자원을 remediation planner에서 명시적으로 제외하고 scan의 기존 Issue 모양으로 표시한다. |
| `backend/app/api/__init__.py`, `backend/app/api/routes.py` | 기존 api.py를 package로 이동. `from app.api import create_app`, public models, `app.api.Store` 주입, 네 POST, OpenAPI component schemas 유지. 기존 api.py는 제거하여 shadow 모듈을 남기지 않는다. |
| `backend/tests/test_step2_*.py` (5개) | ABC, registry/mock lifecycle, API 호환성, GH-01/02의 공식 HTTP transport-double 검증. |
| `backend/scripts/step2_record.py`, `step2_verify.py`, `step2_integrity.py`, `step2_manifest.py` | 새 evidence 전용 기록, 개별 RC 보존, 제한된 검증, 보호 파일 확인 및 변경 해시 명세. |

다섯 메서드의 구체적 의미: `fetch_metadata()`는 실제 adapter 수집, `run_diagnostics()`는 정규화된 문제/진단 반환이다. `execute_plan(plan_id, verified_actor, selected_ids, actor_role)`과 `restore_snapshot(plan_id, verified_actor, actor_role)`은 registry binding과 소유권을 확인한 뒤 기존 Service에 위임한다. 독립 adapter를 직접 생성한 경우 lifecycle 문맥이 없어 실행/복원을 거절한다.

`create_snapshot(resource_ids, verified_actor)`는 소유자에게 허용된 **읽기 전용 before-image 미리보기**를 반환한다. 이 반환값은 승인이나 rollback 권한이 아니다. 실제 실행 snapshot은 기존 claim 경로가 승인된 항목을 다시 읽어 DB에 commit하며 첫 쓰기보다 먼저 영속화한다. 복원은 호출자 snapshot 맵이 아니라 저장된 plan/snapshot/receipts만 사용한다. 낮은 수준의 mock write/restore는 계속 차단된다. 기존 Notion/Supabase의 legacy 훅은 유지했고 이 Step 2에서 기능을 확장하지 않았다.

## 진단/실행 의미

GH-01은 timezone-aware `updated_at`을 UTC로 비교한다. 기본 경계는 정확히 30일 이상이며, 기존 서버의 더 보수적인 `stale_days > 30` 설정도 유지한다 (`max(30, stale_days)`). recent/merged/foreign/malformed 응답을 자동 종료하지 않는다. approved PR 쓰기 직전에 live GET으로 merge 상태와 inactivity를 다시 확인한다. collection은 페이지당 100, 최대 10페이지이며 중복 PR/과대 페이지/미완료 수집/권한·rate·transport 오류를 실패로 처리한다. PATCH payload는 `{"state":"closed"}` 또는 guarded restore의 `{"state":"open"}`만 허용한다.

GH-02는 사용자 결정대로 **진단 전용**이다. 기본 브랜치/보호 브랜치/연결된 open PR/미병합을 제외한다. default 및 candidate tip SHA, branch protection, 전체 open-PR 목록의 head/base 저장소 참조, `candidateSHA...defaultSHA` compare의 base/merge-base/status/거리 일관성을 확인한다. tip/default/protection을 재조회한다. 확인된 ancestor 또는 identical tip만 `safe_candidate`이다. 불확실한 보호/PR/ancestry/상세 읽기는 `unconfirmed`와 sanitized reason을 남긴다. pagination 실패·repository 구조 불일치 등은 전체 scan을 503으로 실패시켜 부분 자료를 완전한 결과로 내보내지 않는다.

GitHub `branch_diagnostics`는 생략/false가 호환 기본값이다. true일 때 실제 registry/API scan이 GH-02를 수집한다. 최대 100개 브랜치, 목록당 최대 10페이지, 개별 HTTP 8초 timeout, redirect/retry 없음이다. legacy 설정은 새 branch 호출을 만들지 않는다.

기존 Issue schema에서 GH-02는 `action_type=DIAGNOSTIC_ONLY`, `before==after`로 표시한다. 값은 classification/reason/tip SHA뿐이며 삭제/closed 목표를 만들지 않는다. Low는 정보성 분류이고 score penalty를 만들지 않으므로 scan/finish/rescan의 기존 점수식이 일치한다. planner는 진단 전용 자원을 제외한다. forged branch 선택/내부 plan 저장/snapshot preview/raw write/restore도 거절된다. ADMIN과 allow_writes=true도 예외가 없다. DELETE refs, 브랜치 close/restore/recreate 구현이나 호출은 없다.

기존 identity/ownership/PM·DEV·ADMIN scope, exact selection, lease fencing, snapshot, read-back, append-only audit, conflict-safe rollback, MemorySaver/executor interrupt를 재사용했다. 네트워크와 DB의 원자성/정확히 한 번 실행을 주장하지 않는다. ambiguous timeout 또는 만료된 요청이 남긴 UNKNOWN intent를 자동 재전송하거나 rollback으로 경합시키지 않는 기존 보수적 정책을 유지한다.

## 실제 TDD 기록

모든 경로는 `docs/step2/evidence/` 아래이며 기존 로그를 덮어쓰지 않았다. RED는 해당 production 수정 **이전** 실제 실행이다.

| 수직 범위 | RED (RC 1) | GREEN (RC 0) |
| --- | --- | --- |
| 실제 ABC | `s01-abc-red.txt` 1 failed | `s02-abc-green.txt` 1 passed |
| mock registry/lifecycle | `s03-mock-red.txt` 1 failed | `s04-mock-green.txt` 2 passed |
| API package | `s05-api-package-red.txt` 1 failed | `s06-api-package-green.txt` 2 passed |
| GitHub concrete ABC/clock | `s07-gh01-contract-red.txt`, `s08-gh01-clock-red.txt` | `s09-gh01-green.txt` 5 passed |
| live PR guard/foreign metadata | `s11-gh01-live-guard-red.txt` 5 failed | `s12-gh01-live-guard-green.txt` 10 passed |
| 실제 GH-02 수집 | `s13-gh02-safe-red.txt` 1 failed | `s14-gh02-safe-green.txt` 1 passed |
| malformed GH-02 응답 | `s15-gh02-malformed-red.txt` 1 failed, 19 passed | `s16-gh02-malformed-green.txt` 20 passed |
| GH-02 config/API/plan 차단 | `s17-gh02-api-red.txt` 4 failed, 27 passed | `s18-gh02-api-green.txt` 31 passed |
| GH-01 페이지/중복 | `s19-gh01-page-red.txt` 2 failed, 10 passed | `s20-gh01-page-green.txt` 12 passed |
| GH-02 저장소 증거 일관성 | `s22-gh02-repository-red.txt` 2 failed, 31 passed | `s23-gh02-repository-green.txt` 33 passed |
| live merge 상태 누락 / compare-tip 불일치 | `s26-metadata-consistency-red.txt` 3 failed, 46 passed | `s27-metadata-consistency-green.txt` 49 passed |

`s10-gh01-live-guard-red.txt`는 새 테스트 작성 중 괄호 오타로 발생한 collection RC 2이다. 이를 수정하고 production 변경 전 s11의 실제 assertion RED를 별도로 관찰했다. s10은 기능 실패 증거로 계산하지 않았다. 중간 성공 s21(46), s24 focused(48)도 보존했으며 최종 신규 수치는 아래 52개다.

## 최종 실행 증거

모든 명령의 cwd는 `backend/`, interpreter는 기존 `backend/.venv/bin/python`이다. 실행 명령/stdout/stderr/UTC/RC는 각 raw log에 있다. 실패를 가리는 `&&`를 사용하지 않았다.

| 검증 | 명령 | 실제 결과 / raw evidence |
| --- | --- | --- |
| 신규 focused | `.venv/bin/python -m pytest tests/test_step2_contract.py tests/test_step2_mock.py tests/test_step2_api.py tests/test_step2_github.py tests/test_step2_branches.py -q --tb=short -p no:cacheprovider` | **52 passed, 13 warnings, RC 0**, `s28-focused.txt` |
| 기존 backend 전체 회귀 | `.venv/bin/python -m pytest tests -q --tb=short -p no:cacheprovider '--ignore-glob=tests/test_step2_*.py'` | **275 passed, 13 warnings, RC 0**, `s28-regression.txt` |
| 원본 SQL14 | `node verify_sql.mjs` | **14 checks, RC 0**, `s24-final-sql14.txt`, isolated PGlite, 원격 적용 없음 |
| 실제 HTTP quick-start | `.venv/bin/python scripts/stage_a_http_e2e.py` | **RC 0**, `s24-final-http.txt`, 실제 uvicorn/HTTP/임시 durable SQLite |
| 보호 파일/ignore | `.venv/bin/python scripts/step2_integrity.py` | **818 files, mismatch 0, ignored=true, RC 0**, `s30-boundary-check.txt` (기존 s25/s29도 보존) |

최종 pytest 검증 집합은 중복 없는 **327개 = 기존 275 + 신규 52**이다. 하나의 pytest invocation에서 327이라고 출력된 것은 아니다. 13 warnings는 기존 langsmith의 asyncio deprecation이며 invocation별 출력이다. 마지막 GitHub metadata guard 수정 뒤 focused와 기존 회귀를 재실행했다. 수정과 무관한 SQL/mock HTTP는 이미 통과한 s24 실행을 그대로 근거로 사용한다.

HTTP 증거: subset `scan55 → PENDING/no write → selected pr-1 approve60 → process restart → repeated approve/no duplicate audit → rollback55` (2 audits), full `55 → 100 → 55` (10 audits). anonymous/cross-tenant/role mismatch 거절도 실제 HTTP로 확인했다. 최초 자원은 Medium PR 2, Critical RLS table 2, Medium ownerless page 1이며 facade/registry 테스트에서도 실제 자원 수/값을 확인한다. 신규 branch 테스트는 매번 GET만 허용하는 공식 HTTP double과 쓰기 호출 0 검사를 사용한다. 기존 회귀는 auth/expiry/claim/unknown/stale/snapshot/audit/rollback 충돌 등 기존 보호를 포함한다. 과거 Stage A 225 acceptance는 역사적 사실이며 현재 실행 275와 혼동하지 않는다. old independent QA는 이번에 재개하지 않았다.

`CONTRACTS.json`, 001/002, dependency pins, 기존 core/graph/score/auth/durable/integration, 원본 테스트 및 보호 목록의 과거 evidence는 변경하지 않았다. root의 기존 작업 트리 변경을 되돌리거나 갱신하지 않았다. raw evidence/manifest는 `.gitignore`의 `/docs/**/evidence/`에 의해 무시됨을 확인했다. 변경 파일 해시는 `evidence/manifest-final.json`; 삭제된 api.py의 이전 해시와 기준 HEAD도 포함한다. 최종 명세는 생산자 변경 22개와 부모 입력 brief 2개를 분리한다. `s31-manifest.txt`/`manifest.json`의 최초 component 명세도 보존하며 최종 생성은 `s32-manifest-final.txt`이다. 실행 요약은 `evidence/s24-final-summary.json`과 최종 focused/regression raw logs를 함께 본다.

## 남은 경계

실제 GitHub 저장소/토큰/권한/rate 상황 및 live close/reopen은 **UNVERIFIED**이다. 공식 HTTP 코드가 transport doubles에서 실행되었다는 의미만 있다. 실제 Supabase/JWKS/TLS/다중 production session도 이번에 검증하지 않았다. 라이브 전제와 필요한 비밀 아닌 설정 이름은 [CAPABILITIES.md](CAPABILITIES.md), 실행법은 [SETUP.md](SETUP.md)에 정리했다. 비밀 값을 채팅으로 요청하거나 다른 profile/gh auth에서 재사용하지 않았다.

GH-02는 원격 저장소 전체의 원자적 snapshot이 아니라 순차 조회 시점의 진단이다. open PR이나 protection은 조회 후 바뀔 수 있으며, 이 결과를 삭제 허가로 쓸 수 없다. SHA-1 40자리만 확인하고 100개 초과 브랜치/10페이지 완주 뒤에도 미완료인 목록은 실패시킨다. 서버 `stale_days`가 30보다 크면 더 오래된 PR만 대상으로 한다. PR close/reopen은 알림, activity timestamp, webhook 등 모든 부수 효과를 되돌리지 못한다. 네트워크 UNKNOWN은 자동 복원하지 않고 운영자 확인이 필요하다.

프론트 수정/브라우저 수용, semantic LLM 확장, Jira/Confluence/Salesforce/NAVER WORKS, business CLI는 이번 구현 범위가 아니다. 부모의 통합 freeze/독립 QA/공유 상태 갱신/Git publication을 기다리는 생산자 전달이다.
