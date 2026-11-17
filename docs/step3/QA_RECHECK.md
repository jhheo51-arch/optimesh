**Step3 candidate2 LOCAL PASS.** 고정 candidate2에서 FIX1 재검증과 원래 QA_BRIEF의 로컬 기능·보안·시각 gate를 수행했다. 새 blocking finding은 없다. candidate1의 LOCAL FAIL과 이전 StageB/전체 제품의 PARTIAL/PAUSED는 그대로 보존한다. 이 판정은 실서비스·배포 수락이나 다음 단계의 시작 허가가 아니다.

소유자 `ef0df773-a93b-4d20-8b8b-ca993589da3b`, root `/home/jhheo51/projects/optimesh`, 기준 HEAD `60ab0b1c5b3bdf29f7d3772f07293d4ca423d400`. [기계 판정](evidence/independent-qa2/verdict.json), [수행/미수행 행렬](evidence/independent-qa2/tested-not-tested.json), [고유 case 대조](evidence/independent-qa2/case-results.json), [모든 기록된 child 명령·cwd·실제 RC·raw 경로](evidence/independent-qa2/execution-index-final.json)가 근거다.

**고정 대상과 보존**

- 권위는 `docs/step3/evidence/parent-candidate2.json` **120개** 원본이다. 실제 manifest SHA256은 `711dd4d56b5e47d68179ccb46da5f9ce17017d40005e2dc1f50d448440ecee95`, parent tree는 `e75cbf1dc42add35d1421517d47abc116978c5abc1bd41f0d2f02577364b7d04`이다. Tree 형식은 정렬한 path→SHA256 mapping의 compact JSON이다.
- [before](evidence/independent-qa2/manifest-before.json)와 [최종 after](evidence/independent-qa2/manifest-final.json)의 경로·실제 bytes·SHA256이 같다. 별도 absent-path 목록은 없고, candidate1 대비 삭제0·기존 변경3·추가3을 직접 대조했다. 기존 backend69개, 계약·마이그레이션·원래 테스트는 변하지 않았다. 기준 커밋의 보호 대상85개도 동일하다.
- [부모의 candidate1 보존 ledger95개](evidence/independent-qa2/parent-preservation-verification.json)가 모두 일치한다. QA1 디렉터리의 일반 파일93개와 원래 QA_REPORT/STATIC_REVIEW_C1 문서2개다. 추가로 기록한 과거 증거·producer·QA1·candidate1 source copy **2,098개**도 전후 동일하며, [candidate1 frontend 복사본44개](evidence/independent-qa2/lineage.json)는 원래 manifest와 일치한다.
- 원본 `frontend/.next`와 제작자의 고정 build **`_J-UOccYyGeWk7lW6iBQy`**를 수정하지 않았다. [보호 빌드 before](evidence/independent-qa2/protected-builds-before.json)/[after](evidence/independent-qa2/protected-builds-after.json)를 직접 비교했다.
- 실제 브라우저는 이번 QA가 바이트가 같은 고정 frontend 입력47개를 소유 디렉터리에 복사하고 기존 node_modules를 연결해 만든 새 production build **`kmV9Odpn5uJPscHWivx1w`**를 사용했다. [입력 해시](evidence/independent-qa2/build-input-manifest.json), [실제 build 파일](evidence/independent-qa2/build-manifest.json), [실행 최종 manifest](evidence/independent-qa2/served-build-final.json)로 연결된다. 컴파일된 기존 파일은 모두 동일하다. QA 빌드에만 Next의 `server/route-cache/` 파일6개가 실행 중 추가됐으며, 이를 숨기거나 원본 코드 변경으로 세지 않았다. 빌드 후 source edit은 없다.

**실제 실행 수와 RC**

| 구분 | 결과 | raw 증거 / 실제 child RC |
| --- | --- | --- |
| 제작자 frontend 회귀 replay | **35/35 PASS** | [stdout](evidence/independent-qa2/producer-frontend-unit.stdout.log), [stderr](evidence/independent-qa2/producer-frontend-unit.stderr.log), **0** |
| TypeScript 원본 입력, noEmit·incremental false | PASS | [stdout](evidence/independent-qa2/producer-typecheck.stdout.log), [stderr](evidence/independent-qa2/producer-typecheck.stderr.log), **0** |
| 격리 production build | PASS | [stdout](evidence/independent-qa2/producer-build.stdout.log), [stderr](evidence/independent-qa2/producer-build.stderr.log), **0** |
| 기존 backend 회귀 replay | 실제 node ID **447/447 PASS**, dependency warning13 보존 | [stdout](evidence/independent-qa2/backend-regression.stdout.log), [stderr](evidence/independent-qa2/backend-regression.stderr.log), **0** |
| 원래 SQL14 별도 replay | **14/14 PASS** | [stdout](evidence/independent-qa2/sql14.stdout.log), [stderr](evidence/independent-qa2/sql14.stderr.log), **0** |
| 원래 독립5 case 그대로 재검증 | **5/5 PASS**; QA1의 원래4 FAIL/1 PASS 유지 | [stdout](evidence/independent-qa2/unchanged-independent5.stdout.log), [stderr](evidence/independent-qa2/unchanged-independent5.stderr.log), **0** |
| 새 독립 보안/reducer case | **49/49 PASS** = security26 + invariant23 | [stdout](evidence/independent-qa2/independent-security-invariants.stdout.log), [stderr](evidence/independent-qa2/independent-security-invariants.stderr.log), **0** |
| 실제 FIX1 UI | 고유4행 PASS | [repairs 결과](evidence/independent-qa2/repairs-browser.json), [stdout](evidence/independent-qa2/browser-repairs.stdout.log), **0** |
| 실제 정상 UI | 고유17행 PASS, 아래 다중 실행 귀속 적용 | [초기 결과](evidence/independent-qa2/normal-browser.json), [교정 후 남은2행](evidence/independent-qa2/normal-setup1-browser.json), 실제 RC **1→0** |
| 오류/복구 거부/지연/긴 JSON | 고유13행 PASS, double과 실제 지연 구분 | [controlled 결과](evidence/independent-qa2/controlled-browser.json), [stdout](evidence/independent-qa2/browser-controlled.stdout.log), **0** |
| 실제 미설정 UI / 실제 만료401 | 각1행 PASS | [미설정](evidence/independent-qa2/unconfigured-browser.json), [만료](evidence/independent-qa2/expiry-browser.json), 각각 **0** |

원시 browser 결과는 **37행**이다. 초기 정상 실행의 UI16은 locator 모호성으로 중단됐고, 동일 case ID의 교정 실행과 아직 미수행이던 UI17만 이어서 실행했다. Canonical browser 결과는 **36개 PASS**(FIX1 4 + 정상17 + controlled13 + 미설정1 + 만료1)다. 완료한15개를 다시 실행해 숫자를 더하지 않았다. 처음부터 한 번에 전체 통과한 suite라고 주장하지 않는다. 기존5, 신규49, browser36은 겹치는 기능 표면이 있으므로 합쳐 “고유90개”라고 하지 않으며, 제작자 replay 수와도 합산하지 않는다.

브라우저의 DB/severity/직접 backend 도우미 **44개 child**도 argv/cwd/stdout/stderr/실제 RC를 개별 보존했다. 서버 종료의 **-15/143**은 의도한 SIGTERM 결과이며0으로 바꾸지 않았다. [초기 전체 wrapper](evidence/independent-qa2/full-execution.json)는 RC1, [완료 continuation](evidence/independent-qa2/continue-setup1-execution.json)은 RC0이다. 성공한 tool 호출 자체를 시험 PASS로 세지 않았다.

**FIX1 독립 재수락**

**R1:** 새 실제 SQLite·API·BFF·Next·Chromium에서 기존 `Store.fault` 지점으로 **pr-2 execute만** 확정 실패시켰다. 업무 route/인증/backend 소스/rollback은 원본 그대로다. 실제55→APPROVED/ERROR·60, pr-1 verified·pr-2 confirmed write_failed와 감사2개를 확인했다. 전체 성공 문구는 없고 부분 실행 설명과 수동 복구 검토가 제공됐다. native pointer/keyboard로 dialog를 열고 Escape/Cancel/Close의 원래 trigger 포커스 복귀를 확인한 뒤 명시적으로 UI rollback했다. 실제55·verified rollback1·감사3개, 원래 자원 metadata 전체 복구, 실패 이력 보존 및 두 번째 복구 disabled를 확인했다. [실제 실행 응답](evidence/independent-qa2/r1-executed.json), [복구 응답](evidence/independent-qa2/r1-restored.json), [DB after](evidence/independent-qa2/partial-db-after.json).

UNKNOWN/충돌/누락 receipt/기시도 rollback/foreign scope는 독립 reducer·렌더 조건과 표시한 browser double로 복구 버튼·dialog 진입이 계속 거부됨을 확인했다. [소스 검토](evidence/independent-qa2/source-review.json)에서 같은 predicate의 버튼/openDialog/final execute 호출을 확인했다. 실제 dialog가 열린 뒤 서버 역할을 PM으로 바꾼 최종 확인은403이었고 DB가 변하지 않았다. 이를 remote UNKNOWN의 무조건 복구 허가로 해석하지 않는다.

**R2:** 원래 T1 execution/T2 UNKNOWN rollback assertion이 통과했다. 새 독립 case에서 operation/plan/resource/SUCCESS가 맞는 유일한 audit 시각, 정상 rollback의 올바른 시각 전진, 반복 historical execution의 복구 덮어쓰기 방지, missing/ambiguous/mismatched 시각의 null, mixed 결과의 자원별 값·시각·warning을 검증했다. 이는 **결정적 원본 reducer 실행**이며 실제 provider timeout/원격 복구 장애 수락은 아니다.

**R3:** 실제 PM의 **plan-before-scan → matching scan55 → Notion 승인60 → UI rollback55**에서 MEDIUM이 유지됐다. 별도 private DB fixture에서 Notion severity Low의 실제59/LOW → PENDING → Medium의 실제55/MEDIUM 재진단 → 승인60 → 복구55 순서도 통과했다. severity 변경은 소유 DB setup이며 provider 사건이나 business 응답 mock이 아니다. immutable confirmation snapshot·나중 empty scan·무관한 workspace/Diff 거부·canonical RLS HIGH 및 기존 scopes는 독립 case로 검증했다. [실제 두 순서](evidence/independent-qa2/repairs-browser.json), [추가 invariant source](evidence/independent-qa2/review.test.ts).

**원래 matrix 1–10 완료 범위**

| Gate | 로컬 판정 / 관찰 |
| --- | --- |
| 1 무결성·계약·회귀 | PASS.120 원본 전후 동일,4 backend POST, 원래 enum/approval 경계/계약/마이그레이션·테스트 보존.447/SQL14를 새로 실행했으며 부모의 숫자를 독립 결과로 복사하지 않았다. |
| 2 실제 layout | PASS.1440/1280에서 source·health·명령/실제 ExecutionPlanCard·metadata/Audit가 동시 표시된다.390은 stack/nav와 긴 ID/JSON에서도 body overflow가 없었다. 실제23 PNG 중 명시한9개를 원본 해상도로 직접 검토했다. |
| 3 실제 업무 연결 | PASS.새 서명 local fixture와 실제 backend/BFF/production Next, scan55·이슈5·PENDING 무자원/무감사 변경·unchecked defaults·count·confirmation IDs. Before/After의 텍스트+색과 provider/risk를 확인했다. 규칙 banner를 live AI로 세지 않았다. |
| 4 역할 | PASS.실제 PM Notion만60, DEV GitHub/Supabase만95, ADMIN 전체100 및 exact rollback55.실제 BFF body actor_role422/direct backend PM RLS403, roleless4API403, foreign owner404·malicious IDs/unknown plan 거부와 DB 불변.역할 회전 시 동일 owner/workspace·old cookie invalidation.Production 잠금은 검증 identity의 protocol double이다. |
| 5 신뢰·세션 경계 | PASS.원본 fixture claim/signature·loopback·opt-in·Host/Origin/CSRF/path/body·size·redirect/timeout 거부를 실행했다.실제 logout과15초 fixture 만료401은 승인 변경 없이 세션 context를 비우고 재로그인을 요구했다. |
| 6 mode/context/race | PASS.Mock off/on은 DB100을 reset하지 않고 context를 비웠다.새 plan/role/workspace에서 selection·metadata·audit를 비우고 foreign owner를 거부했다.실제 응답을 변경하지 않고 잠시 보류한 scan에서 controls가 잠겼으며, reducer는 지난 epoch 응답을 버렸다. |
| 7 실행·복구·focus | PASS.부분/전체 exact state, repeated approve/rollback 감사·receipt 불변, native double click 단일 승인, native Escape/Cancel/Close·Tab/Enter.실제 두 세션 stale409는 덮어쓰기/자동 재시도 없이 계획을 보존했다. |
| 8 Reject | PASS.실제 “이 화면에서 검토 거절 — 서버 계획은 PENDING 유지”, request 추가0·선택 해제·실행 차단, DB plan PENDING·해당 audit0·resources 불변.가짜 REJECTED/감사를 만들지 않았다. |
| 9 metadata/audit | PASS.100에서 이슈0이어도 기존 관찰5개 verified 값 유지, 새100 context는 모르는 건강 자원0개.실제 서버 audit ID/time/actor/role/result를 DB와 대조하고 context 내 이전 관찰을 보존·dedupe했다.관찰 범위·수집 시각·읽기 전용 제한을 표시한다. |
| 10 오류·접근성·비밀 | PASS.실제 loading/empty/unconfigured/expiry 및 표시한403/409/503/401/malformed/UNKNOWN doubles.오류가100·복구 성공이나 자동 write로 바뀌지 않았다.403/409/503는 plan ID를 보존하며401은 계약대로 auth context를 비운다.키보드/label/aria-live/reduced motion/skip link·긴 JSON/mobile을 확인했다. |

실제 정상 업무·FIX1·stale/권한·expiry 흐름에는 business HTTP 응답 mock을 쓰지 않았다. `controlled-browser.json`의 오류·복구 거부·긴 JSON은 **명시적 UI double**, race는 **실제 응답의 전달 지연**이다. Production Auth/role·upstream timeout/redirect는 [독립 server Request/transport double](evidence/independent-qa2/security.test.ts)이다. 각 출처를 live provider 결과로 바꾸지 않았다.

[시각 검토](evidence/independent-qa2/visual-assessment.json), [스크린샷 크기/해시](evidence/independent-qa2/screenshots.json): [1440](evidence/independent-qa2/normal-desktop1440-pending.png), [1280](evidence/independent-qa2/normal-desktop1280-pending.png), [실제100](evidence/independent-qa2/normal-admin100.png), [390 Diff](evidence/independent-qa2/normal-mobile390-plan.png), [390 복구55](evidence/independent-qa2/normal-mobile390-55.png). Full-page에 보이는 fixed skip-link를 제품 버그로 분류하지 않았다. 실제 viewport에서 native Tab으로 link가 표시·포커스되고 다음 Tab 후 viewport 위로 숨는 것을 검증했다. WCAG 전체 인증이나 별도 디자인 승인은 주장하지 않는다.

**오류 원문·harness 교정의 귀속**

제품 assertion을 약화하거나 제품을 고치지 않았다. 다음 실패를 남기고 경로/locator/집계만 좁게 교정했다.

1. 초기 복사 runner가 candidate1 manifest를 참조해 해시 불일치로 RC1, **제품 child 실행0**.원문 [checks](evidence/independent-qa2/checks.stdout.log)와 [수정 diff](evidence/independent-qa2/harness-setup-correction.diff)를 보존하고 candidate2와 새 빌드 출력 경로로 교정했다.
2. 실제 stale409 검사에서 `role=alert`가 제품 global-error와 Next의 빈 route announcer 두 개를 가리켜 RC1.실제 `409 · stale_diff`는 이미 표시됐다. [초기 raw stderr](evidence/independent-qa2/browser-normal.stderr.log), [locator/output/selected-case setup diff](evidence/independent-qa2/browser-locator-correction.diff)를 보존했다.제품 global-error로 한정하고 동일 UI16의409·DB·no-retry assertion을 그대로 재실행했으며 UI17을 이어서 실행했다.
3. continuation preflight가 QA 소유 Next runtime cache6개 추가를 전체 build 변경으로 오인해 RC1, **제품 child 실행0**.모든 컴파일 파일 hash 동일·추가 파일은 `server/route-cache/`만 허용하도록 검사 기준을 바로잡고 full maps와 [diff](evidence/independent-qa2/runtime-cache-preflight-correction.diff)를 남겼다.원본/producers' build는 처음부터 그대로다.
4. 보고 집계의 첫 regex가 공백을 포함한 pytest parameter node ID 한 개를 놓쳤다.원래447 기대값을 유지하고 전체 node ID를 보존하도록 [집계 parser](evidence/independent-qa2/aggregation-parser-correction.diff)만 교정했다.테스트 재실행이 아니며447개 실제 PASSED 행이 근거다.검사·집계 도구 출력은 raw 제품 child 캡처와 구분한다.

중단 당시 소유 fixture에 남은 실행60은 [원문 snapshot](evidence/independent-qa2/continuation-leftover-before.json)과 [명시적 local backend rollback](evidence/independent-qa2/continuation-leftover-explicit-rollback.json)을 보존해 원상 복구한 뒤 같은 frozen target의 UI16을 재현했다.자동 복구·제품 수리 또는 미확정 remote rollback이 아니다. 원래 독립5 source는 [기록한 hash/setup diff](evidence/independent-qa2/setup-copy-diffs.json)의 출력 디렉터리 변경뿐이며 assertion은 같다.

**비밀·정리·남은 한계**

[console 대조](evidence/independent-qa2/console-assessment.json) 결과 pageerror0, unexpected console0이다. 원시 실행 전체의 console error8개는 의도한/실제 거부401·403·409·503의 브라우저 HTTP 경고이며 초기 중단 run도 포함한다. 이를 숨기거나 독립 오류8개로 세지 않았다. [client asset22개·생성 fixture secret8개 값의 검사](evidence/independent-qa2/secret-and-bundle-check.json)에서 공개 원문/산출물·client bundle의 secret 및 server-only marker 일치0, emit된 client map0개였다. 실제 JWT/key/cookie 값은 보고·스크린샷·원문에 출력하지 않았다.

HOME/TMPDIR/cache/font cache/DB/browser 출력은 새 ignored QA2에만 썼다. Chromium socket 길이 제한의 짧은 `/proc/<owned pid>/fd/<fd>` TMPDIR 별칭도 같은 QA2 디렉터리를 가리켰다. 설치·다운로드·host profile/runtime 변경·실제 SaaS/LLM 호출·migration deployment·Git 변경을 하지 않았다. 생산자의 verify wrapper를 실행하지 않았다.

[최종 DB 대조](evidence/independent-qa2/db-final-checks.json): 정상 fixture 자원10개와 partial fixture 자원10개의 **metadata가 정확히 초기 상태**다. 정상 계획23·감사26, partial 계획3·감사7은 삭제하지 않고 보존한다. [모든 소유 서버 wait와 포트 폐쇄](evidence/independent-qa2/cleanup-verification.json), browser.close를 확인했다. 다른 서비스는 종료하지 않았다.

알려진 nonblocking인 role PATCH 응답 유실 후 UI 세션 조정과 느슨한 client UUID 사전 검사는 FIX1 범위 밖으로 남는다. backend의 권한·UUID·owner 검증을 해제하지 않았다. In-memory frontend session, refresh/distributed store 부재, inline CSP, observed-only metadata/current-context audit, durable Reject/전역 inventory·history/true push 미지원도 선언된 한계다. 규칙 planner·Mock fixture를 live AI/provider 연결로 세지 않는다.

실제 GitHub/SaaS·Supabase Auth/JWKS·TLS·live LLM·production 다중 session locking·배포는 **UNEXECUTED**다. SQL14는 auth stand-in을 쓰는 단일 격리 PGlite/WASM이며 실제 Supabase/TLS/psycopg live 검증이 아니다. 이 외부 단계와 whole-product/옛 StageB gate는 이 로컬 PASS로 해제되지 않는다.

**candidate2 LOCAL PASS를 남기고 idle로 종료한다.** 소스 수리·새 후보·다음 단계·commit/push를 시작하지 않았다.
