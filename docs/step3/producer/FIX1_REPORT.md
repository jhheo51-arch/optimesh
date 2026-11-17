# Step3 bounded FIX1 — 생산자 수리 보고

2026-11-17 KST. **R1/R2/R3 수리 및 생산자 재검증 완료. 독립 재수락은 아님.** 부모가 candidate2를 동결하고 재검토·재시험해야 한다. Candidate1 LOCAL FAIL과 옛 StageB PARTIAL/PAUSED를 유지한다. 기존 FE 소유자/host/runtime을 재사용했고 다른 에이전트·QA를 dispatch하지 않았다.

기준은 HEAD `60ab0b1c5b3bdf29f7d3772f07293d4ca423d400`, parent candidate1 tree `185ae68b2954125b57e59f07a601284fd26689d04ebaeb690076d292417848bc`,117파일이다. static review/독립 QA의 실제 실패를 읽고 수리 전에 원래5개 assertion을 재실행하여 **4 FAIL / 1 PASS**를 직접 확인했다. 원래 파일은 쓰지 않았다.

## 변경 범위

Candidate1 기존 파일 중 수정은 다음3개뿐이다.

| 파일 | 한정한 변경 |
| --- | --- |
| `frontend/src/lib/review.ts` | R1 공통 복구 검토 자격, R2 operation별 관찰 provenance, R3 승인 시점 일치 근거 동결 |
| `frontend/src/components/plan-panel.tsx` | R1 전체 성공 표시와 수동 복구 검토 자격 분리, 확인된 부분 실행 설명·버튼 guard |
| `frontend/src/components/workbench.tsx` | R1 dialog 열기/확인 handler의 같은 guard, R3 승인 직전 snapshot event |

신규 durable 회귀는 `frontend/tests/step3-fix1.test.tsx`10개다. 신규 실행 helper는 `frontend/scripts/step3-fix1-verify.py`, `frontend/scripts/step3-fix1-browser.mjs`이며 출력은 아래 새 ignored run에만 둔다. 신규 정제 문서는 이 `FIX1_REPORT.md`뿐이다.

backend/계약/DDL, dependencies/lock, 원래 테스트·assertion, 원래 producer/QA 보고·증거·script, parent manifest/brief, root/shared docs/AGENTS와 Git index/commit/remote는 변경하지 않았다. nonblocking role-PATCH reconciliation·client UUID 제안은 포함하지 않았다. 설치·다운로드·provider/실계정 쓰기·LLM·배포·profile/settings 변경도 수행하지 않았다.

## 원인과 최소 수리

**R1 — 부분 성공 수동 복구**

기존 버튼이 `verified EXECUTED`만 허용해 실제 ERROR/APPROVED 부분 성공도 막았다. 성공 문구의 엄격한 조건은 유지하고 `rollbackReviewAllowed`를 별도로 사용한다. APPROVED/EXECUTED의 완전한 선택/receipt 대응 중 after와 같은 verified write가 있고, 나머지가 원본 before와 같은 확정 `write_failed`일 때만 현재 역할 범위 안에서 수동 검토를 허용한다. UNKNOWN receipt/감사, 다른 오류·충돌, before/after 미확인, 누락 receipt, 기존 rollback 결과/감사, 완료/blocked/dismissed는 계속 차단한다. 더 넓은 ERROR 자동 복구를 허용하지 않는다.

같은 predicate를 실제 렌더링 버튼과 `openDialog`, 최종 확인 handler에 적용했다. 부분 성공은 전체 실행 완료라고 표시하지 않고 명시적으로 수동 복구 검토임을 설명한다. backend는 기존 소유권·권한·snapshot/CAS·기시도 보호를 그대로 최종 적용한다. 자동 승인/복구 재시도는 없다.

**R2 — 관찰 시각 provenance**

기존 코드는 원래 실행 receipt를 다시 처리하면서 최신 동일 자원의 ROLLBACK 감사까지 실행 시각으로 사용했다. 이제 새 확인 값은 plan/resource/operation/action/SUCCESS가 일치하는 감사 하나에만 시간을 붙인다. 일치/단일 provenance가 없으면 `null`(시각 없음)이다. 반복된 historical verified receipt를 새 관찰로 재생하지 않고, 과거 execution이 확인된 rollback을 덮어쓰지 않는다. 새 unverified/error/UNKNOWN은 이전 값·source·time을 유지하고 warning만 더한다. verified rollback만 그 rollback의 실제 감사 시각으로 전진한다. observed-only와 감사 ID dedup는 유지했다.

**R3 — 승인에 사용한 근거**

기존 planEvidence는 계획 생성 때 scan을 고정해 plan-before-scan은 null, PENDING Low→Medium 재진단은 옛 LOW를 실행 후 표시했다. 실제 승인 확인 직전에 context/plan/선택/역할을 다시 검사하고, 현재 정확히 일치하는 workspace·resource·원본 Diff 근거를 복사·동결한다. reducer의 최초 승인 결과 수신 경로도 같은 pending 근거를 보존한다. 이후 post-write empty scan이나 반복 응답은 이를 바꾸지 않는다. 무관한 workspace/Diff·근거 부재는 known risk로 승격하지 않는다. RLS HIGH 및 PM/DEV/ADMIN 범위는 그대로다.

## 정확한 RED / GREEN

모든 원문은 ignore를 확인하고 만든 단일 새 [run-fix1-20261117-103205](evidence/run-fix1-20261117-103205/) 안에 있다. 덮어쓰기 없이 label별 argv/cwd/RC/stdout/stderr를 보존했다. 다음은 반복 횟수 합계가 아니다.

| gate | RED | 최종 GREEN |
| --- | --- | --- |
| 원래 독립5개 assertion 제작자 replay | `01-independent-red`:4 FAIL/1 PASS, RC1 | `12-independent-final`:5/5 PASS, RC0 |
| R1 실제 렌더링·uncertainty·scope·기시도 guard | `02-r1-red`, `08b-r1-unknown-audit-red` RC1 | `03-r1-green`, `08c-r1-unknown-audit-green` RC0, 최종 전체 포함 |
| R2 T1/T2/repeat/mixed/시각 없음 | `04-r2-red` RC1 | `05-r2-green` RC0, 최종 전체 포함 |
| R3 두 순서 및 확인 시점 immutable snapshot | `06-r3-red`, `06b-r3-confirmation-red` RC1 | `07-fix1-green` RC0, 최종 전체 포함 |

각 RED는 기존 함수를 import해 의도한 행동 assertion에 도달했다. missing export/import/setup 오류를 RED로 세지 않았다. 중간09 전체 검사도 통과했으나 UNKNOWN 감사 guard 보강 후 최종10에서 소스를 다시 빌드했다. 최종 결과는 아래를 사용한다.

## 최종 실행 결과

| 구분 | 실제 결과 / 원문 |
| --- | --- |
| 전체 frontend unit/component/security | **35/35**, RC0 = candidate1 그대로25 + FIX1 신규10. `10-final-checks-unit.stdout.log` / `.stderr.log` |
| TypeScript | RC0, `10-final-checks-typecheck.*.log` |
| 실제 Next build | RC0, `10-final-checks-build.*.log`, `10-final-checks-build.json` |
| 원래 전체 역할 UI 회귀 | **15 고유 workflow**, RC0. PM55→60→55 / DEV55→95→55 / ADMIN55→100→55, Reject/PENDING 비변경, 역할·모드·컨텍스트, focus, metadata/audit, 멱등성. `11-browser-roles-browser.*.log`, `11-browser-roles-browser.json` |
| 실제 expiry | **2 검사**, RC0, 실제8초 fixture→401. `11-browser-expiry-browser.*.log`, `11-browser-roles-expiry.json` |
| 원래 독립 R1/R3 browser assertion 제작자 replay | **각 RC0**, 원래 row PASS. `11-browser-original-r1-browser.*.log`, `11-browser-original-r3-browser.*.log`, `11-browser-replay-browser/` |
| 신규 실제 FIX1 UI | **3 workflow**, RC0, `11-browser-fix1-browser.*.log`, `11-browser-fix1-browser.json` |
| 실제 DB 읽기 확인 | 부분 계획 ROLLED_BACK·감사3, 원본 자원 전체 복구. 정상 역할 fixture도 정확히 복구 및 Reject=PENDING/감사0. `11-browser-db.json` |

원래5개 assertion 및 원래 R1/R3 browser는 **생산자의 원본 replay**다. 독립 PASS나 새로운 고유 blocker 수로 합산하지 않는다. 겹치는 R1/R3 표면과 반복 실행을 더해 커버리지를 부풀리지 않았다. 고유 수는 프로그램으로 [VERIFICATION_FINAL.json](evidence/run-fix1-20261117-103205/VERIFICATION_FINAL.json)에 집계했다. 직접 시작한 subprocess와 중첩 severity helper의 argv/cwd/stdout/stderr/RC는 execution index와 FIX1 browser JSON에 기록한다.

### 실제 신규 UI / fixture 경계

1. **R1:** 새로운 전용 Mock DB에서 scan55→pr-1/pr-2 승인→기존 Store.fault 지점으로 pr-2만 확정 실패→실제 APPROVED/60와 SUCCESS·EXECUTION_FAILED 감사2. 실제 복구 버튼 enabled, dialog/Escape 정확한 포커스 복귀, native 명시 확인→backend ROLLED_BACK/55, verified rollback1·감사3 및 비선택/실패 자원의 원본 불변·전체 정확한 복구를 확인했다. UI가 실패한 pr-2의 변경을 성공으로 꾸미지 않는다. 완료 후 복구 버튼은 disabled다.
2. **R3a:** PM으로 scan 전에 plan→matching Quick Scan55→MEDIUM Notion 선택·승인→실제 EXECUTED/60 이후에도 MEDIUM→UI rollback55.
3. **R3b:** 전용 fixture의 Notion severity만 초기 Low로 설정하여 **실제 backend score59/LOW**를 먼저 수집했다. PENDING 뒤 같은 자원을 Medium으로 바꿔 **실제 backend score55/MEDIUM** 재진단→승인60 이후에도 MEDIUM 유지→UI rollback55. 이 severity 변경은 ignored 테스트 DB setup helper이며 browser 응답 mock이나 live provider 사건이 아니다. 원본 backend/API/SQL schema를 바꾸지 않았다.

기존 partial_server.py는 새 helpers에 byte-identical 복사하여 기존 fault seam만 사용했다. 원래 독립 browser script는 새 출력 경로 guard만 바꾼 복사본이며 업무·권한·pointer/keyboard·상태 assertion은 그대로다. 원래 component/reducer script는 out 경로만 변경했고 현재 실제 부분 HTTP 결과를 입력으로 사용했다. legacy unit의 고정 temp prefix는 원래 QA가 준비한 동일 bootstrap으로 새 run 안으로만 연결했다. helper별 원문/복사 SHA 및 setup-only 차이는 manifest로 대조할 수 있다. 복사본 raw metadata의 과거 `Independent` provenance 문구·`incorrect-high`/`disabled-rollback` 파일명은 원문에서 물려받은 문자열이며 새 독립 수락/현재 오류 판정이 아니다.

R2의 UNKNOWN/실패 시각, missing audit, mixed resource, 반복 응답은 결정적 reducer regression이다. 실제 provider timeout/원격 rollback 장애를 실행했다고 주장하지 않는다. 성공100→55 및 미확정·기시도·실패 rollback 표시 차단 회귀도 수리 소스에서 다시 통과했다.

## 빌드·보존·정리

기존 candidate1 `.next`는 쓰지 않았다. 수정 frontend와 바이트가 같은 입력을 새 private build-input에 복사하고 기존 node_modules만 연결해 컴파일했다. 서버도 그 빌드를 사용했으며 시작 전 src hash와 build ID를 검사했다. [BUILD_FILES.json](evidence/run-fix1-20261117-103205/BUILD_FILES.json)에 실제 실행 빌드 파일 해시, [SOURCE_MANIFEST.json](evidence/run-fix1-20261117-103205/SOURCE_MANIFEST.json)에 수리 소스·새 회귀/helper/보고 해시를 기록한다. 앱 source와 실행 빌드 provenance가 일치한다.

- parent117 중 허용한3파일만 변경됐고, 나머지 **114파일 동일**.
- 수리 전 보존한 **기존 docs/보고/QA/증거 1,750파일 동일**. 여기에는 frozen candidate1 frontend44 사본과 원래 FAIL 파일이 포함된다. 부모가 확인한 옛1,327개를 새 통과 수로 재집계한 것이 아니다.
- candidate1 기존 빌드 **139파일**도 독립 QA가 남긴 after manifest와 동일했다.
- 최종 전체 검사·브라우저의 HOME/cache/DB는 새 ignored private, TMPDIR은 그 동일 디렉터리를 가리키는 `/proc/<owned pid>/fd/<fd>`의 짧은 별칭이다. 설치된 Chromium·라이브러리만 재사용했다. 비밀 없는 실행 위치 포인터2개는 frontend/.cache에 남겼다. 초기 순수 reducer/SSR focused 명령은 Node 기본 환경을 상속해 transpile cache 위치를 별도 수집하지 않았으므로, 그 초기 실행의 모든 임시 cache가 새 run 안이었다고 보장하지 않는다. 초기 focused 검사는 auth token/DB를 생성하지 않았고 최종35개 전체 검사는 temp-prefix bootstrap까지 새 run 안으로 고정했다.
- 소유 서버5개는 finally에서 SIGTERM/wait했다. backend -15, Next143은 의도된 종료이며 검사 RC0으로 덮어쓰지 않았다. 소유 포트 폐쇄와 generated secret/JWT 비노출 검사는 VERIFICATION에 있다. private 자료는 ignored·로컬 전용으로 보존하며 공개 보고에 복사하지 않는다.

추가로 final 환경에서 frozen C1 source44의 바이트 동일 복사본을 실행하여 원래4 FAIL/1 PASS를 다시 확인했다(`14-bounded-c1-control`). 이는 수리 후 differential control이며 최초 pre-fix RED를 대체하거나 새 결함으로 합산하지 않는다. 그 준비 중13에서는 import prefix quoting 오류로 assertion 전에 실패했고, 원문 stdout/stderr/helper를 남긴 뒤14에서 경로 인용만 바로잡았다.13은 행동 RED가 아니다.

## 실제 스크린샷

새 run의 실제 Chromium PNG **19개**: 전체 역할/expiry12, 원래 독립 browser replay3, 신규 targeted4. [SCREENSHOTS.json](evidence/run-fix1-20261117-103205/SCREENSHOTS.json)에 크기·SHA를 수록했다. viewport는 navigation 전에 설정·검증했다. 합성/시뮬레이션 캡처가 아니다.

- [부분60·복구 검토](evidence/run-fix1-20261117-103205/11-browser-partial60-recovery-review.png), [UI 복구55](evidence/run-fix1-20261117-103205/11-browser-partial-restored55.png)
- [plan-before-scan 승인 후 MEDIUM](evidence/run-fix1-20261117-103205/11-browser-r3-plan-before-scan-medium60.png), [PENDING 재진단 승인 후 MEDIUM](evidence/run-fix1-20261117-103205/11-browser-r3-pending-rescan-medium60.png)
- [전체100](evidence/run-fix1-20261117-103205/11-browser-roles-desktop-admin100.png), [390 UI](evidence/run-fix1-20261117-103205/11-browser-roles-mobile390-rollback55.png)

## 한계와 다음 단계

생산자 검증만 완료했다. 실제 SaaS/Supabase auth/JWKS/TLS/live LLM/production 다중 세션/배포는 실행하지 않았다. durable Reject/추가 업무 API, nonblocking 제안, root 상태·QA 보고의 갱신, candidate2 생성·QA dispatch는 수행하지 않았다. 새 검사 준비/실패와 모든 behavioral RED는 새 run에 남아 있고 기존 실패를 지우지 않았다. 부모 freeze와 독립 재수락 전 전체 제품 또는 Step3 최종 수락을 주장하지 않는다. 이 산출물 전달 후 idle로 종료한다.
