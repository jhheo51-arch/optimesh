**Step4 LOCAL PASS.** 고정124개에서 BA 기준선5개, 실제 native Case2/3 보완 증거, 현재 portfolio README와 준비된 의존성 환경의 production QuickStart를 수락한다. **favicon404는 선언된 비차단 자산 누락**이다. 부모 browser2·3의 native/outer **RC1은 그대로 유지**하며, 전체 browser wrapper를 RC0이나 console0으로 바꾸지 않는다.

소유자 `ef0df773-a93b-4d20-8b8b-ca993589da3b`, root `/home/jhheo51/projects/optimesh`. [기계 판정](evidence/independent-qa1/verdict.json), [수행/미수행](evidence/independent-qa1/tested-not-tested.json), [새 실행 인덱스](evidence/independent-qa1/execution-index-final.json), [부모/생산자 원문 재사용 출처·SHA256](evidence/independent-qa1/reuse-provenance.json)를 함께 확인할 수 있다.

**대상·변경 범위·보존**

- 권위 manifest: `docs/step4/evidence/parent-candidate1.json`, 실제 **124개**. Manifest SHA256 `e3e2d74b9cd1916c9a4e186715b0bb7b3a4e9f93dc8172ccd92f58db1bc3b29d`; tree SHA256 `1c203a28986c2231d097c3579afd216167a1049b32d37ec66531a8e546e363e5`(정렬한 path→SHA256의 compact JSON).
- [before](evidence/independent-qa1/manifest-before.json)/[after](evidence/independent-qa1/manifest-after.json)의 경로·실제 bytes·해시가 같다. 기존 Step3 원본120개는 그대로이고 freeze에 governance test·root README·producer REPORT/SETUP이 추가됐다. 기준 HEAD `73711326e64c649724864d29bec48ea9931475bd` 대비 기존 변경은 README만, 신규 파일은 test와 producer 문서2개다. 생산/backend/frontend/원래 테스트/계약/DDL/deps/locks를 바꾸지 않았다.
- 새 governance test는 **16,387 bytes**, SHA256 `20667963c0eb7eb56492ecfbd29a7a99812025021df4f46023e050a4fb8d9477`로 producer 전달·전체 회귀 전후·현재 freeze가 일치한다. producer의 보호 source94 before/after와 전달3개 해시도 실제 파일에 대조했다.
- 기록한 기존 docs/증거 **3,477개**와 부모 scratch **841개**가 전후 동일하다. 원래 Step3 FAIL·QA 보고·producer raw와 parent manifest/script를 수정하지 않았다. README의 이번 판정 대상 SHA256은 `ad485a78d6d4dd7ea007ef707f03658c8e29c5869ed99d9dbe7f6dbf6cf04e6c`이다.

**실제 실행 수와 귀속**

| 구분 | 실제 결과 | 실제 RC / 원문 |
| --- | --- | --- |
| 이번 독립 focused 실행 | **정확히5개 collected / 5개 per-ID PASSED**, warning13 보존 | **0**, [stdout](evidence/independent-qa1/focused5.stdout.log), [stderr](evidence/independent-qa1/focused5.stderr.log), [recorder](evidence/independent-qa1/focused-wrapper.json) |
| 부모 focused replay | 5/5 PASS, 이번 새 실행 아님 | **0**, [재사용 raw](evidence/independent-qa1/reused/parent-tests-1/baseline5.stdout.log) |
| 부모 전체 backend replay | **452 passed**, warning13. 현재 backend/test/DDL/pin lineage와 새 test hash를 확인한 재사용 | **0**, [stdout](evidence/independent-qa1/reused/parent-tests-1/regression452.stdout.log), [실제 argv/cwd/RC](evidence/independent-qa1/reused/parent-tests-1/execution-index.json) |
| 부모 SQL14 | 격리 PGlite runtime **14 checks** 재사용 | **0**, [stdout](evidence/independent-qa1/reused/parent-tests-1/SQL14.stdout.log) |
| 부모 production browser2 | **UI-Case2·UI-Case3 기능2행 PASS**, pageerror0, console404 한 건 | native **1**, outer **1**. [행/관찰](evidence/independent-qa1/reused/parent-browser-2/browser-results.json), [raw stderr](evidence/independent-qa1/reused/parent-browser-2/native-browser.stderr.log), [인덱스](evidence/independent-qa1/reused/parent-browser-2/execution-index.json) |
| 부모 production browser3 | 같은 **기능2행 PASS**, pageerror0, console.location=`/favicon.ico`, failedResponses=[] | native **1**, outer **1**. [행/관찰](evidence/independent-qa1/reused/parent-browser-3/browser-results.json), [raw stderr](evidence/independent-qa1/reused/parent-browser-3/native-browser.stderr.log) |
| 문서의 duplicate-init 보장 새 독립 probe | 첫 init 성공, 재초기화 거부, 모든 생성 파일 바이트 동일 | 첫 **0**, 중복 **2**(예상 거부). [결과](evidence/independent-qa1/quickstart-init-result.json), [stderr](evidence/independent-qa1/quickstart-duplicate-init.stderr.log) |

새 focused5의 원문 ID는 `test_case1_full_diagnose_pending_approve_verify`, `test_case2_exact_three_provider_selection`, `test_case3_pending_review_feedback_creates_distinct_scoped_plan`, `test_case4_rollback_restores_resources_and_preserves_audit`, `test_case5_pm_owner_cannot_approve_high_rls`다. AST와 manifest·PASSED 행을 대조했으며 parameterization/생성 테스트는 없다.

full452에는 focused5가 포함된다. 부모 focused5, 이번 focused5, 반복 browser 행을 더해 고유 총수를 만들지 않았다. **native UI case ID는2개**이며 browser2·3의 원시 PASS4행은 같은2개의 반복 관측이다. 새 브라우저/rebuild는 이번 QA에서 실행하지 않았다. 재사용 raw97개는 원본과 byte/hash가 같은 사본이며 새 실행 증거로 부르지 않는다.

**기준선5의 의미와 실제 DB 확인**

전체 test source를 읽었다. 실제 `create_app` → signed local owner verifier → owner/scope → Service/LangGraph → registry의 `MockSandboxAdapter` → `IntegratedStore`/SQLite를 사용한다. `EXPECTED`는 실제 DB와 비교하는 고정 oracle이며 점수·receipt·HTTP 응답을 대신 반환하는 mock이 아니다. 각 case는 새 UUID/무작위 signing secret/SQLite다. Python은 **in-process TestClient**로, 실제 listening HTTP나 checkbox/Reject 클릭이라고 주장하지 않는다.

| Case | 검토한 assertion / 이번 독립 실행 후 실제 저장 상태 |
| --- | --- |
| 1 | 실제 scan55·정확히5 이슈/3 providers/severity/원본 Diff, 진단의 전체 row 무변경, PENDING/NEW·snapshot 없음·resource/audit 무변경. ADMIN5 실행 후 verified matching receipts5·원본 snapshot·server actor 감사5·score100/issues0. 최종 **100 / audit5 / EXECUTED**. |
| 2 | `page-1,pr-1,table-1` 정확히3 providers/3 IDs만 승인. 선택3의 value·receipt·snapshot·감사 target가 맞고 비선택 `pr-2,table-2` raw metadata row가 그대로다. 최종 **80 / audit3 / EXECUTED**. |
| 3 | 원래 full5 PENDING의 row/control/plan JSON을 보존하고 `fix ids: pr-2, table-2`로 다른 ID의 scoped PENDING2 생성. 자원·감사 무변경, 자동 실행 없음. 최종 **55 / audit0 / 서로 다른 PENDING2개**. Native Reject 증거는 아래 별도다. |
| 4 | full100 후 endpoint rollback으로 정확한 전체 원본 metadata/resource row55 복구. 원래 execute audit5의 ID/내용/시각을 보존하고 올바른 ROLLBACK SUCCESS5를 추가한다. duplicate rollback은 응답·저장 row 추가 변화 없음. 최종 **55 / audit10 / ROLLED_BACK**. |
| 5 | 유효한 같은 owner PM 서명 identity의 read/plan이 먼저 성공한다. canonical Supabase Critical RLS false→true(현 UI HIGH)를 **body role PM**으로 승인하면 정확히 **403 Forbidden / scope_forbidden**, 전체5테이블 row 불변·PENDING/NEW·snapshot 없음. 익명401이나 role mismatch를 주 증거로 쓰지 않는다. 별도 body ADMIN 위조도403/role_mismatch. 최종 **55 / audit0 / PENDING**. |

수집한 새 SQLite5개를 read-only로 재조회한 [case별 상태](evidence/independent-qa1/focused-case-outcomes.json)와 `focused-case1-db.json`…`focused-case5-db.json`에 score `[100,80,55,55,55]`, audit `[5,3,0,10,0]`가 저장돼 있다.

**Native Case2/3와 원시 실패의 분리**

[부모 browser 원문](evidence/independent-qa1/reused/reviewed-parent-scripts/browser.mjs)과 같은 디렉터리의 helper·runner 사본, 실제 실행된 mirror script 해시를 확인했다. Playwright locator의 native click/fill과 실제 Next BFF/uvicorn/새 private DB를 사용하며, business response mock이나 DOM handler 호출은 없다. parent2·3의 frontend47 입력은 현재 원본 및 각 실행 copy와 전부 일치한다.

- **UI-Case2:** 초기55/5 PENDING·0/5 → native checkbox3개 `pr-1,table-1,page-1` → count3/5·명시적 dialog → approved IDs/verified receipts3·감사 target3·실제 score80. [선택 후 DB](evidence/independent-qa1/reused/parent-browser-3/case2-partial-db.stdout.log)에서 정확히3개만 바뀌고 나머지2개 전체 metadata가 유지된다. 명시적 UI rollback 후 [원본 DB](evidence/independent-qa1/reused/parent-browser-3/case2-restored-db.stdout.log)·score55가 복원됐다.
- **UI-Case3:** 새 full5 PENDING에서 native Reject → 보이는 “서버 계획은 PENDING 유지”, POST 증가0·selection0·실행 disabled. [Reject 전](evidence/independent-qa1/reused/parent-browser-3/case3-before-reject-db.stdout.log)/[후](evidence/independent-qa1/reused/parent-browser-3/case3-after-reject-db.stdout.log) snapshot은 같다. textarea에 `fix ids: pr-1,page-1`을 입력해 새 ID의 PENDING2를 받고, [재생성 DB](evidence/independent-qa1/reused/parent-browser-3/case3-regenerated-db.stdout.log)에서 옛 PENDING 보존·기존 자원/감사 불변·새 plan row만 증가를 확인했다. Case2의 이전 감사는 지우지 않으며 Case3가 감사0개를 새로 만든다. Python Case3와 UI는 서로 다른 명시적 ID 예제를 시험했으며 둘 다 같은 지원 rule 문법이다.

실제 [선택3개 screenshot](evidence/independent-qa1/reused/parent-browser-2/case2-three-approved.png), [새 PENDING2](evidence/independent-qa1/reused/parent-browser-2/case3-feedback-new-pending-plan.png), [다른 실행의 새 PENDING2](evidence/independent-qa1/reused/parent-browser-3/case3-feedback-new-pending-plan.png)를 원본 해상도로 직접 보았다.80/55, 실행·미선택 상태, 실제 Before/After와 명시적 feedback이 보인다. DOM label만으로 판정하지 않았다. 디자인·WCAG·제품 release 인증은 아니다.

부가 실패는 다음처럼 유지한다.

1. **parent-browser-1:** README의 이전 `dev --webpack` 시도는 CSP `unsafe-eval` 위반으로 hydration에 실제 실패했다. 기능 row0, pageerror에 그 오류가 있고 native/outer RC1이다. [원래 결과](evidence/independent-qa1/reused/parent-browser-1/browser-results.json)를 지우지 않았다. 부모가 고친 것은 **README 실행 방법**이며 앱 CSP가 아니다. 해당 dev copy의 `next-env.d.ts` 두 import가 Next의 `.next/dev/types/`로 생성된 것까지 구분했고, 원본 source가 바뀌었다고 판단하지 않았다.
2. **parent-browser-2:** 두 기능 행 완료 후 `consoleErrors == []` 부가 assertion이 favicon404 때문에 실패했다. console0 또는 wrapper PASS라고 쓰지 않는다.
3. **parent-browser-3:** 두 기능 행 완료 후 favicon404의 Playwright response event까지 반드시 나오리라 기대했지만 실제 `failedResponses=[]`여서 실패했다. console.location은 정확히 `/favicon.ico`이며, [별도 direct probe](evidence/independent-qa1/reused/favicon-probe/result.json)는 실제 HTTP404·business 호출0을 기록한다. 이를 관측되지 않은 page response event로 꾸미지 않는다.

해당 icon 요청은 승인/거절/복구 업무 경로가 아니고 실제 기능/DB 결과는 모두 통과했다. 따라서 이번 bounded 수락에서는 **비차단 asset**으로 분류하는 데 동의한다. 새 classified browser 재실행이나 asset/CSP 수리를 하지 않았고 business assertion도 약화하지 않았다.

**README 감사와 QuickStart의 실제 한계**

현재 README의 문제 정의는 무승인 설정 변경의 위험과 진단·Diff·선택·권한·검증·조건부 복구 통제이며 측정하지 않은 고객효과/절감률을 주장하지 않는다. 기존 Jira/Confluence 본제품 + Salesforce 응용, NAVER WORKS 제출 요구와 미구현 roadmap을 구분한다.

- `raw = 100 - (Critical×15 + Medium×5 + Low×1)`, display만0~100 clamp는 `core/health.py`/원래 계약과 같다. 초기 Critical2+Medium3의 감점45·55, 전체100·복구55가 맞다.
- 실제 StateGraph+MemorySaver, `interrupt_before=["executor"]`와 **비영속 MemorySaver / 영속 DB 재구성**의 구분이 맞다.4POST·기본 PM/DEV/ADMIN scope·GH-02 진단 전용/삭제·복원 금지·screen-local Reject·명시적 rule feedback이 실제 코드와 같다. snapshot/lease/fencing/readback/audit는 remote exactly-once·전체 부수효과 취소·DB-admin-proof 불변성을 보장한다는 표현이 아니다.
- [README link/source-command 감사](evidence/independent-qa1/readme-audit.json)의 상대 링크6개가 존재한다. `cd backend`의 module context, 같은 data dir, root에서 잡은 PROJECT_ROOT, 일치하는 loopback Origin/backend/ports, production local opt-in1이 맞고 JWT/키를 붙여 넣게 하지 않는다. `.data/`는 실제 ignore 대상이다. 이번 own 새 경로에서 init0·재init2 및 byte 보존을 확인했으며 사용자 `backend/.data`에는 접근하지 않았다.
- 부모는 현재와 동일한 frontend47 입력의 격리 copy에서 실제 `npm run build` **RC0**와 `npm start`·uvicorn을 실행했다. build ID는 parent2 `M2xleNGyk3YXIUn2-15Bd`, parent3 `hHkIwhRG8orCRP3D9ZfPT`다. 같은 fresh fixture·동적 loopback port로 바꾼 준비된 환경에서 두 업무 흐름이 끝났으므로 **문서의 production 실행법은 뒷받침된다**. 이 QA가 새로 빌드/브라우저 실행하거나 clean-machine pip/npm install을 시험했다는 뜻은 아니다.
- README의 “Step4 최종 검증 중”은 현재 freeze의 판정 전 상태다. 이 QA는 README를 수정하지 않았다. 부모의 이후 결과/상태/링크 문서 delta는 아직 발생·검토하지 않았으며 기능 주장 확대를 수락한 것이 아니다.

**Negative control·집계 실패·privacy**

생산자의 별도 isolated plugin 원문과 raw RC를 읽었다. [정책 약화 control](evidence/independent-qa1/reused/producer-negative-controls/05-negative-auth.stdout)은 같은 signed PM/bodyPM에서 scope만 고의로 열어 실제200이403 assertion에 걸린 **RC1**, [복원 훼손 control](evidence/independent-qa1/reused/producer-negative-controls/06-negative-restoration.stdout)은 실제 rollback200 뒤 private table-1을 고의 훼손해 exact-resource assertion에 걸린 **RC1**이다. 새 baseline·자연발생 제품 defect·새 TDD RED로 세지 않는다. 이번 독립 실행에 plugin을 로드하지 않았다.

QA의 read-only 증거 집계도 첫 두 실패를 보존했다. 첫 RC1은 개별 실행 JSON에 없는 expected RC를 읽은 schema KeyError로, manifest의 expected RC를 참조하도록 [교정](evidence/independent-qa1/evidence-schema-correction.diff)했다. 두 번째 RC1은 실패한 dev 보조 copy의 Next 생성 type import까지 byte-identical을 요구한 오분류로, [dev 생성 경로만 명시적으로 분류](evidence/independent-qa1/dev-generated-types-classification.diff)했다. production2·3의47개와 원본124개 조건은 유지했다. 최종 [증거 대조 RC0](evidence/independent-qa1/evidence-review-setup2-execution.json)이며 제품 시험을 반복하거나 assertion을 바꾸지 않았다.

새 test·README·producer 공개2개 문서를 직접/패턴 검사했다. 실제 credential/JWT/key/cookie나 개인 원본 첨부는 없다. `TABLE_ORDER` SQL table/order f-string은 고정 내부 whitelist이며 client 입력이 아니다. EXPECTED의 metadata·`sandbox-owner`는 Mock oracle이고 runtime UUID/secret은 생성 fixture다. 생성한 own private identity는 ignored 경로에만 보존하고 값을 출력하지 않았다.

**종료와 제외**

새 focused/CLI child는 모두 종료했고 이 QA는 listening server/browser를 시작하지 않았다. [cleanup 근거](evidence/independent-qa1/cleanup.json)에 부모의 기록된 SIGTERM 결과와7개 소유 port의 현재 폐쇄 관측을 별도로 남겼다. 부모 browser 서버의 -15 및 favicon probe143을 성공0으로 바꾸지 않았고 다른 서비스를 종료하지 않았다.

외부 SaaS/LLM/Auth/JWKS/TLS·production 다중 세션·remote DDL·배포·clean install은 **UNEXECUTED**다. SQL14는 auth stand-in을 쓰는 isolated PGlite이며 live Supabase가 아니다. whole-product/old StageB는 PARTIAL/PAUSED, Step3 candidate1 FAIL은 역사로 유지한다. 설치·다운로드·production 수리·runtime/profile/model 변경·Git/commit/push·roadmap 재개를 하지 않았다.

**Step4 LOCAL PASS를 보존하고 idle로 종료한다.**
