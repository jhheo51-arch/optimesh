# Step2 독립 backend acceptance 보고서

**Step2 LOCAL FAIL — 승인하지 않음.** 새 독립 검사에서 GH-02가 명시적인 다음 PR 페이지를 확인하지 않고 `safe_candidate`를 반환하는 사례 1건을 재현했다. branch 삭제·변경·복원은 수행되지 않았으며 그 차단 자체는 통과했다. 생산 코드나 원본 테스트를 수정하지 않았다.

독립 QA owner: `ef0df773-a93b-4d20-8b8b-ca993589da3b`. 원래 backend 생산자: `7a1ba1e7-c1f3-4c86-b8ac-bc84a7137f88`. 이 보고서는 새 Step2 backend 게이트만 다룬다. 중단된 Stage B 브라우저 포커스 문제와 전체 제품 수용은 **PARTIAL/PAUSED 그대로**이며 재개하거나 승인하지 않았다.

## 고정 대상과 무결성

유일한 권위는 `docs/step2/evidence/parent-candidate.json`, 실제 **73개 원본 파일**이다. 복사 snapshot이나 예전 Stage A 후보로 대체하지 않았다.

- Manifest SHA256: `240994bebf432488e329050cb67880418c1ef6b2b4f74ecfc50950af47535ff3`.
- 정렬된 path + NUL + SHA256 + LF tree SHA256: `7826c70fccfeedbfea071a4f4414f3289e375b20c19827733b7e4c9515a0e810`.
- 실행 전후, 좁은 fixture 교정 실행 전후, 최종 기록 시점 모두 **73/73 bytes·hash 일치**. 삭제 대상 legacy `backend/app/api.py`의 부재도 확인했다.
- 명시 baseline `7f0532d046056c8ef6a8a25ba582c9acf34c6132`의 원본 backend 테스트8개 파일과 CONTRACTS/001/002, 합계11개를 read-only `git show`로 비교하여 모두 불변임을 확인했다.
- 이전 QA/보고/증거 보호 목록 **910개 파일 불변**. 과거 FAIL과 PAUSED 기록을 덮어쓰지 않았다.

원시 결과의 공통 디렉터리 **E**:
`/home/jhheo51/.hermes/cache/scratch/optimesh-step2-20261116/independent-qa/`.

E의 `manifest-before.json`, `manifest-after.json`, `manifest-correction-before.json`, `manifest-correction-after.json`, `manifest-final.json`, `baseline-originals.json`, `historical-protection.json`, `historical-final.json`이 전체 비교를 보존한다. 고정 후보가 없거나 값이 다르면 runner가 중단하도록 했으며 drift는 관측하지 않았다.

## Tested / not-tested matrix

| 번호 | 범위 | 판정 | 실제 근거 |
| --- | --- | --- | --- |
| 1 | 실제 ABC·다섯 메서드·concrete/registry | PASS | BaseSaaSAdapter abstract instantiate 거부 및 다섯 abstract 이름, concrete GitHub/Mock 상속, 기존 GitHub import가 같은 class임을 독립 검사. 실제 API Store.registry가 MockSandboxAdapter를 반환. |
| 2 | app.api.routes·legacy import/wire | PASS | 실제 등록4개 모두 POST이고 endpoint module은 app.api.routes. create_app 동일 함수, app.api.Store 주입 seam, 원본 OpenAPI paths/components 일치. shadow api.py 없음. |
| 3 | token-free-SaaS Mock lifecycle | PASS | 독립 facade5개 메서드를 실제 Store/Service에 연결해 초기5개(2PR/2RLS/1owner), PENDING 무변경, full100→exact55, partial60→exact55, 비선택 보존·중복 승인/복구·별도 workspace/Store 인스턴스 격리 확인. 미지ID/역할불일치/다른 owner 거부. |
| 4 | GH-01 threshold·pagination·guard | PASS | 정확히30일 및 ±1µs를 UTC+09 timestamp로 입력해 경계 확인. aware UTC 비교, recent/merged/foreign/naive/잘못된·누락 merge metadata의 live write 거부. 독립101PR/2페이지 수집 및 실제 registry+API close/restore·stale 거부. 기존 suite의 rate/permission/timeout/conflict 보호도 재실행. |
| 5 | GH-02 safe 진단·증거 완결성 | **FAIL** | positive ancestor/identical, default/protected/open draft PR/unmerged/diverged/불명확 protection·PR·ancestry, SHA/merge-base/거리 불일치, 움직이는 tip, full-page 이후429, 권한거부 등의 방어는 통과. 그러나 short/empty page의 명시적 Link rel=next를 무시하는 S2-QA-01 실패. |
| 6 | GH-02 실행·복원 금지 | PASS | ADMIN/allow_writes=true의 bound adapter에서 write/restore/execute_plan/create_snapshot/restore_snapshot 호출 및 forged 선택·내부 plan 저장을 거부. GH-02 전용 trace는 GET뿐이며 branch DELETE/PATCH/POST **0**. 의도적으로 제외한 branch 복원 기능을 구현·수용했다고 주장하지 않음. |
| 7 | health·plan·LLM·public contracts | PASS | 실제 API scan은 DIAGNOSTIC_ONLY, before==after로 표시. branch가 있는 PR 실행에서95→100→95와 저장 점수/재진단 일치, 계획에는 PR만 포함. rule은 branch 제외, opt-in LLM transport double의 branch alias/삭제 제안은 거부. Mock55와 기존 상태/provider/schema enum 유지. |
| 8 | 실제 subprocess HTTP | PASS / **부모 helper 재실행** | fresh DB/서명 local identity/port0 실제 uvicorn. 초기55·partial60→55·full100→55·exact 자원 복원·비선택·중복 요청·재시작·미지 ID·owner/role/익명 거부. 부모 작성9개 workflow 재실행이며 새 독립 작성 사례로 세지 않음. |
| 9 | 전체 기존 회귀·생산자 Step2·SQL14 | PASS / replay | 기존275와 Step2 focused52를 별도 invocation으로 모두 통과. 원본 SQL14를 isolated PGlite에서 별도 실행. 테스트/계약/마이그레이션 수정 없음. |
| 외부 | GitHub 실제 계정·권한·close/reopen | **UNVERIFIED** | 공식 REST를 실행한 transport double 검증만 수행. 실제 provider credential/계정/쓰기 없음. |
| 외부 | Supabase/JWKS/TLS/production multisession | **UNVERIFIED** | 이번 Step2의 로컬 게이트로 대신 수용하지 않음. |
| 제외 | Frontend focus·전체 제품·다음 phase | **PARTIAL/PAUSED** | 브라우저/프런트엔드를 검증·수정하지 않았고 전체 제품 승인을 발행하지 않음. |

기계 판독 matrix는 E의 `tested-not-tested.json`, 판정은 `verdict.json`이다.

## 차단 결함 S2-QA-01 — GH-02 불완전 open-PR 목록을 complete로 취급

**Severity: Medium. Owner: 원래 backend 생산자 `7a1ba1e7-c1f3-4c86-b8ac-bc84a7137f88`.** 진단 정확도/명시적 fail-closed 수용 기준의 결함이다. branch 삭제나 권한 상승을 입증한 결함은 아니다.

위치: `backend/app/adapters/github_adapter.py:61`–68 (`_pages`), 특히67행의 `len(batch)<100` 즉시 반환. GH-02의96행은 이 helper 결과를 전체 open PR 자료로 사용한다. 함수는 응답의 `Link` 다음 페이지 표시를 확인하지 않는다.

**독립 재현:** E의 `test_acceptance.py::test_gh02_short_page_explicit_next_not_complete`.

1. 공식 API origin을 고정한 MockTransport를 사용한다. ADMIN의 쓰기 허용 GitHub 연결과 별개로 이 사례의 네트워크는 진단 GET뿐이다.
2. 저장소 `qa-team/qa-repo`, default main의 고정 tip, unprotected topic/done의 고정 tip을 제공한다. 비교는 정확히 **candidateSHA...defaultSHA**, base_commit/merge_base는 candidate이며 ahead/behind 증거와 tip 재조회는 일치한다.
3. 첫 open-PR page는 `[]`이나, 같은 고정 origin의 page2를 가리키는 **`Link: <...page=2&per_page=100>; rel="next"`**를 명시한다. page2에는 topic/done을 head로 하는 같은 저장소의 open **draft** PR이 있다. 이는 완결성을 확인할 수 없는 응답 조합을 의도적으로 주입한 robustness 사례다.
4. 실제 구현은 page2를 조회하지 않고 topic/done을 **safe_candidate**로 반환한다. 독립 assertion이 실패했다. `READONLY_HTTP_TRACE`에는 state=open/page1 이후 page2가 없고 branch detail/compare/recheck만 계속된다.
5. 기대: 명시된 미완료 페이지를 고정된 trusted 경로에서 확인하거나, 모순/미완료 metadata를 fail-closed 처리하여 safe_candidate를 인증하지 않아야 한다.

**증거:** E의 `independent.stdout` 실패 상세 및 해당 사례의 `READONLY_HTTP_TRACE`; 실행 argv/cwd/RC는 `independent.json`. 테스트의 HTTP double 자체가 원본이며 실제 GitHub가 이 응답 조합을 반환했다고 주장하지 않는다. 분류 결과를 관측한 것은 adapter.collect이며, 이 실패 사례의 별도 live/API scan 성공을 꾸미지 않는다. 실제 registry/API에서 같은 adapter 수집이 연결되고 GH-02가 노출됨은 별도 독립 통과 사례와 source로 확인했다.

호출한 HTTP 요청은 모두 GET이고 branch mutation은 없었다. 정상 full-page pagination 후429·기본/보호·open draft·unmerged/foreign repo identity 등 다른 GH-02 방어 통과로 이 완결성 실패를 덮지 않는다. 수정하지 않았고 이 제품 실패 사례는 재시도하지 않았다. 원래 생산자에게 위 한 사례로 전달한다.

## 실제 실행 수치·반환코드·중복 제거

| 실행·출처 | 실제 결과 | RC | 원시 증거(E 상대경로) |
| --- | --- | --- | --- |
| 생산자 기존 backend replay | **275 collected / 275 passed**, 13 warnings,40.82s | 0 | `producer-existing.stdout/.stderr/.json` |
| 생산자 Step2 focused replay | **52 collected / 52 passed**, 13 warnings,1.43s | 0 | `producer-step2.stdout/.stderr/.json` |
| 새 독립 테스트 최초 실행 | **51 collected / 49 passed / 2 failed**, 13 warnings,5.80s | **1** | `independent.stdout/.stderr/.json` |
| 좁은 GH-01 fixture 교정 확인 | **51 collected / 48 deselected / 3 selected / 3 passed**,13 warnings,0.85s | 0 | `correction1.stdout/.stderr/.json` |
| 원본 SQL14 replay | **14 checks**, 실제 PGlite runtime | 0 | `sql14.stdout/.stderr/.json` |
| 부모 HTTP helper replay | **9 cases / 9 passed**,22개 HTTP 응답 | 0 | `parent-http.stdout/.stderr/.json`, `parent-http/results.json`, `parent-http/http-events.jsonl` |
| 최초 bounded recorder | 독립 최초 실패를 포함한 실제 종료 | **1** | `recorder.stdout/.stderr/.json` |

새 독립 사례의 **중복 제거 결과는51개 중50 PASS / 1 FAIL**이다. 최초 raw49/2는 그대로 보존한다. 교정한3개 case ID로 최초의 같은3개 결과만 대체한 분석이며,51+3을54개 독립 사례로 부풀리거나 실패 로그를 덮어쓰지 않았다. 생산자275/52, 독립51, 부모 HTTP9 workflow, SQL14를 하나의 unique-test 총계로 합산하지 않았다. `independent-case-results.json`은 최초·교정·최종 canonical case map, `reconciled-counts.json`은 출력에서 구한 수치를 보존한다. 원본 `execution-index.json`과 교정1회까지 포함한 `execution-index-final.json`이 argv/cwd/각 실제 child RC/raw 경로를 담는다.

부모 HTTP 응답22건:200=18,401=1,404=1,403=1,409=1. fresh init RC0, 실제 서버 두 번의 종료 RC는 각각 **-15**(의도된 SIGTERM), `owned_process_terminated=true`. parent helper 원문/해시와 unchanged assertions는 `parent-helper-provenance.json`에 남겼다. 원본 helper를 `--root`/새 `--out` 인자로 실행했고 hard-coded 옛 evidence 경로를 덮어쓰지 않았다. helper는 port0을 사용한다.

### 보존한 harness 설정 오류 1건

GH-01 시간 경계만 평가하는 fixture가 처음에는 기본 GH-02 opt-in도 켜 두었다. 그래서 recent PR이 제외됐는데 branch 진단2개가 남아 `bool(rows)==False` assertion이 실패했다. 이는 제품의30일 경계 실패가 아니다.

원본 `test_acceptance.py` 및 최초 실패를 그대로 두고 `test_acceptance_setup1.py` 복사본의 해당 fixture에서 **branch_diagnostics=False 한 설정만** 추가했다. assertion은 바꾸지 않았다. ±1µs 및 정확한 경계의 같은3개만 선택하여 확인했고 모두 통과했다. 좁은 차이는 `harness-setup-correction.diff`, 이유/원본·교정 SHA256은 `harness-setup-correction.json`이다. 이외 제품 테스트를 반복하지 않았다.

별도의 최종 집계 읽기에서 부모 이벤트 파일명을 requests.jsonl로 잘못 지정한 오류가 있었다. 실제 파일명 http-events.jsonl로 메타데이터 읽기만 바로잡았으며, 테스트/제품 assertion을 재실행하거나 변경하지 않았다. 첫 집계는 산출물 작성 전에 중단됐고 이 경위는 `postprocessing-notes.json`에 기록했다.

## 소스·실행 안전성과 한계

- 실제 ABC 다섯 이름은 low-level collect/read/write/restore와 기존 단일 Service 경로를 공유한다. Mock은 별도 점수 하드코딩 데모가 아니다. snapshot preview의 호출자 변경은 실제 durable snapshot 권한으로 사용되지 않았다. registry binding/검증 역할·소유권·현재 연결을 검사한다.
- app.api는 routes 재수출 package이며 네 endpoint의 auth/owner/역할·원본 wire schema/Store 주입 seam을 보존한다. status/provider enum이나 원본 migrations 변경은 없다. branch 진단은 새로운 삭제 after-image를 만들지 않고 before==after로 표시한다.
- GH-01은 aware UTC와 max(30,server stale_days), 실행 직전 GET/activity/merge 확인, 고정 official endpoint와 durable mutation gate를 사용한다. GH-02는 immutable tip 비교와 재조회를 하지만 원격 atomic snapshot이 아니며 이후 PR/protection 변경을 잠그지 못한다. 이번 결함을 포함해 실계정 정확성은 별도 검증이 필요하다.
- GH-02 직접 호출의 거부를 branch 복원 기능 수용으로 세지 않는다. 복원은 사용자 지시에 따라 의도적으로 제외한 기능이다. 정상 PR close/reopen도 알림/activity/webhook 등 모든 외부 효과의 역전을 보장하지 않는다.
- 이번 SQL14는 SQL 파싱만이 아니라 isolated PostgreSQL-WASM 실행이다. **이번 게이트에서 psycopg/TLS/live Supabase 성공을 새로 검증했다고 주장하지 않는다.** 기존 코드/테스트의 과거 driver 증거를 이번 실행 수로 더하지 않았다.
- PYTHONDONTWRITEBYTECODE=1, pytest no:cacheprovider, 각각 새 basetemp 및 owned TMPDIR/HOME/cache를 사용했다. 자식 환경은 PATH/locale/timezone만 상속하는 allowlist로 정제했고 provider/gh credential·proxy·tracing 설정을 상속하지 않았다. `.data` 또는 사용자 GitHub 자격 증명을 찾거나 읽지 않았다.
- 실행 child는 직접 stdout/stderr를 capture하고 communicate/wait하여 실제 RC를 저장했다. 서버 두 PID는 최종 `/proc` 조회에서 이 QA의 local fixture 경로를 사용하는 채로 남아 있지 않았으며 `cleanup-check.json`이 기록한다. 기존 daemon/다른 owner 프로세스는 건드리지 않았다.
- 새 tests/harness/raw/집계/판정은 E 아래만 작성했고 저장소에는 **이 sanitized QA_REPORT.md만** 새로 썼다. Git read-only baseline 비교 이외 commit/push, installs, real SaaS/model 호출, remote DDL, deployment, 새 agent·프런트엔드 작업은 없었다.

결론: S2-QA-01 때문에 Step2 LOCAL PASS 조건을 충족하지 못한다. 부모가 동일 backend 생산자에게 이 재현을 전달할 수 있도록 원시 증거를 보존하고, 이 bounded 게이트를 종료한다. 다음 phase 또는 과거 browser QA를 시작하지 않는다.
