**Step3 candidate1 독립 판정: LOCAL FAIL.** R1(P1), R2(P2), R3(P2)를 실행으로 확인했다. 제품 수정은 하지 않았다. 부모의 static FAIL 추가 지시가 회귀·브라우저 전체 배치 시작 전에 도착했으므로, R1/R2/R3 실패 보존으로 범위를 제한하고 종료했다. 남은 Step3 수락은 PARTIAL/미수행이며, 기존 StageB와 전체 제품의 PARTIAL/PAUSED를 해제하지 않는다.

검증 소유자는 `ef0df773-a93b-4d20-8b8b-ca993589da3b`, 기준 커밋은 `60ab0b1c5b3bdf29f7d3772f07293d4ca423d400`이다. 새 증거는 모두 [independent-qa1](evidence/independent-qa1/)에 있다. [기계 판정](evidence/independent-qa1/verdict.json), [실행 인덱스](evidence/independent-qa1/execution-index-final.json), [수행/미수행 행렬](evidence/independent-qa1/tested-not-tested.json)을 함께 확인할 수 있다.

**대상 무결성과 실행 출처**

- 권위 manifest: `docs/step3/evidence/parent-candidate1.json`, **117개** 원본 파일. 실제 manifest SHA256: `c27a2d63b56895300b67941f803c4736e3055287b2c725dd9f8dc050cb16cf38`.
- parent tree SHA256: `185ae68b2954125b57e59f07a601284fd26689d04ebaeb690076d292417848bc`. 실제 형식은 정렬한 path→SHA256 mapping의 compact JSON이다. 추가로 계산한 path+NUL+SHA256+LF digest는 `8ac71b926ab4a615916c408c2044a558f4764d606233d990903ac2eb418a1c9b`이다.
- [실행 전](evidence/independent-qa1/manifest-before.json)과 [실행 후](evidence/independent-qa1/manifest-after.json)의 파일 해시·실제 bytes·경로가 같다. backend69, frontend44, 계약1, migration 디렉터리3개 파일이다. manifest에 별도 absent-path 목록은 없다. 기준 커밋의 backend/기존 frontend tests/계약/마이그레이션 및 해당 보고 파일 **85개** 비교도 모두 동일했다. 기존 테스트 locator/assertion을 수정하지 않았다.
- 별도로 기록한 과거 StageA QA·StageB QA·Step2·Step3 producer 파일 **1,327개**가 전후 동일하다. 원래 FAIL·PAUSED 보고와 원시 증거를 덮어쓰지 않았다.
- 실제 브라우저는 기존 production build **`WdNhL2JXINEOsh_lwDgv9`**를 사용했다. 제작자의 build provenance에 있는 src17개 해시가 현재 원본과 일치함을 확인했고, [.next 실행 전 manifest](evidence/independent-qa1/build-before.json)와 [실행 후 manifest](evidence/independent-qa1/build-after.json)의 모든 기록된 바이트가 동일하다. 이는 기존 빌드 provenance 확인이며, 이번 독립 런의 새 build replay 성공 주장이 아니다.
- `runner.py`와 unit temp-path bootstrap은 준비만 했고 실행하지 않았다. 빌드 입력 복사·rebuild·전체 회귀를 시작하지 않았다. 실제 사용한 실행기는 [bounded.py](evidence/independent-qa1/bounded.py), 브라우저 코드는 [browser-findings.mjs](evidence/independent-qa1/browser-findings.mjs), assertion은 [findings.test.ts](evidence/independent-qa1/findings.test.ts)다.

**실제 결과와 raw RC**

| 실행 그룹 | 실제 결과 | 실제 child RC / 원문 |
| --- | --- | --- |
| 새 독립 component/reducer | 고유 node ID 5개: **실패4, 통과1**, skip0 | **1**, [stdout](evidence/independent-qa1/independent-findings.stdout.log), [stderr](evidence/independent-qa1/independent-findings.stderr.log) |
| R1 실제 backend+BFF+Next+Chromium | 실제 부분 실행 후 롤백 UI 차단 재현 | **1**, [stdout](evidence/independent-qa1/r1-browser.stdout.log), [stderr](evidence/independent-qa1/r1-browser.stderr.log), [행별 결과/입력/HTTP](evidence/independent-qa1/r1-browser-results.json) |
| R3 실제 backend+BFF+Next+Chromium | plan-before-scan에서 MEDIUM→HIGH 오표시 재현 | **1**, [stdout](evidence/independent-qa1/r3-browser.stdout.log), [stderr](evidence/independent-qa1/r3-browser.stderr.log), [행별 결과/입력/HTTP](evidence/independent-qa1/r3-browser-results.json) |
| R1 실제 backend 수동 복구 | ERROR/APPROVED·60→ROLLED_BACK·55, 정확한 원본 복구 | bounded child 내부 실제 HTTP assertion 통과; [응답](evidence/independent-qa1/http-evidence.json), [검증](evidence/independent-qa1/r1-real-backend.json) |
| 독점 fixture 초기화 | 새 전용 SQLite/서명 local identity 생성 | **0**, [stdout](evidence/independent-qa1/fixture-init.stdout.log), [stderr](evidence/independent-qa1/fixture-init.stderr.log) |
| bounded 전체 child | 예상 제품 실패를 보존한 FAIL | **1**, [직접 캡처 stdout](evidence/independent-qa1/bounded.stdout.log), [stderr](evidence/independent-qa1/bounded.stderr.log), [실제 RC](evidence/independent-qa1/bounded-execution.json) |
| 소유 서버 종료 | 의도한 SIGTERM 및 wait | backend **-15**, Next **143**, [cleanup](evidence/independent-qa1/cleanup.json) |

Node TAP 결과와 개별 browser row를 프로그램으로 대조했다. 두 browser row는 R1/R3의 다른 실행 표면이므로 node5개에 더해 “고유7개 테스트”라고 주장하지 않는다. 고유 blocker는 **3개**, R3 assertion 변형은2개다. 제작자 테스트 replay 수는 **0**이다. 브라우저 API 응답13개(세션 포함)와 명시적 backend 응답3개는 모두200이었지만, HTTP200은 UI 수락 성공을 뜻하지 않는다. 두 브라우저 런 각각 pageerror0·console warning/error0이다.

**S3-C1-R1 / P1 — 확정 부분 성공의 수동 복구 UI 차단**

원인 위치: `frontend/src/components/plan-panel.tsx:16,33`. 복구 버튼이 완전히 검증된 EXECUTED만 허용한다. 원래 FE 생산자 `8937f1ba-9d70-4893-b110-49068ebbb377`의 수정 대상이다.

새 local fixture에서 실제4POST와 SQLite를 사용했다. [QA 전용 server fixture](evidence/independent-qa1/partial_server.py)는 기존 `Store.fault` 시험 지점으로 **pr-2 execute만** 확정 실패시키며, 업무 route·인증·durable 트랜잭션·rollback은 원본 그대로다. 외부 실패나 remote UNKNOWN을 흉내 내어 안전한 복구라고 주장하지 않는다.

1. 실제 scan55·이슈5 → PENDING 계획 → native pointer로 pr-1/pr-2 선택·승인.
2. 실제 응답은 **APPROVED**, DB control은 **ERROR**, pr-1은 `verified=true`, pr-2는 `write_ok=false, verified=false, unknown=false`; 실제 scan은60. 비선택 자원과 실패 자원의 원본 값이 유지됐다.
3. UI의 `1-Click Rollback`은 disabled였다. SSR의 “disabled=false여야 한다” assertion도 **actual true**로 실패했다. [실제 screenshot](evidence/independent-qa1/r1-actual-partial60-disabled-rollback.png)에서 score60, SUCCESS/EXECUTION_FAILED 감사와 비활성 복구 버튼을 직접 확인했다.
4. 동일 plan에 서명된 local ADMIN으로 **명시적 backend rollback**을 보냈다.200·ROLLED_BACK, rollback receipt1개 verified, 감사3개, scan55와 정확한 원본 복구를 확인했다. [부분 실행 DB](evidence/independent-qa1/db-r1-partial60.json), [복구 DB](evidence/independent-qa1/db-r1-restored55.json).

완전 성공 문구와 수동 복구 검토 자격을 분리해야 한다. 이 결과는 UNKNOWN/충돌/기시도 rollback의 자동 재실행을 허용하는 근거가 아니다. backend 계약 변경은 요청하지 않는다.

**S3-C1-R2 / P2 — 실패한 복구가 과거 관찰 시각을 갱신**

원인 위치: `frontend/src/lib/review.ts:35–38`. 동일 FE 생산자의 대상이다. 원본 reducer에 T1=`01:00` verified execution과 T2=`01:02` UNKNOWN rollback을 순서대로 넣었다. 과거 execution receipt를 다시 처리하면서 가장 늦은 동일 자원의 **ROLLBACK 감사 시각**을 execution 관찰 시각으로 사용했다.

실제 [observation](evidence/independent-qa1/r2-observation.json)은 기존 owner 값·`source=실행 검증`·UNKNOWN 경고를 유지하면서 `at=01:02`가 됐다. assertion의 기대값01:00과 달라 실패했다. 이 재현은 **component/reducer의 결정적 fixture**이며, 실제 provider timeout/rollback 장애를 새로 실행한 증거는 아니다. 새로운 verified actual이 없으면 이전 관찰 시각이 전진해서는 안 된다.

**S3-C1-R3 / P2 — 승인에 실제 사용한 위험도 근거 유실**

원인 위치: `frontend/src/lib/review.ts:26–29,41`, 표시 소비 지점 `frontend/src/components/workbench.tsx:58`. 동일 FE 생산자의 대상이다.

- 실제390×844 Chromium에서 native keyboard로 PM 전환 → **scan 전에 계획 생성** → Quick Scan55 → 동일 Notion 항목이 MEDIUM이며 선택 가능함을 확인 → page-1만 명시적 승인. 실제 backend EXECUTED·PM 감사·score60 이후 동일 항목은 **HIGH / 일치하는 진단 근거 없음**으로 바뀌었다. [승인 전](evidence/independent-qa1/r3-mobile-before-approval-medium.png), [승인 후](evidence/independent-qa1/r3-mobile-after-approval-incorrect-high.png)를 직접 보았다.
- 동일 순서의 reducer assertion은 `planEvidence=null`, actual `{level:HIGH, known:false}`로 실패했다. [R3a](evidence/independent-qa1/r3a-risk.json).
- 별도 PENDING re-scan 변형은 계획 생성 때 Low, 승인 직전 정확히 일치하는 현재 진단은 Medium이었다. 승인 후 예전 **LOW**로 되돌아가는 assertion 실패도 보존했다. [R3b](evidence/independent-qa1/r3b-risk.json).
- 무관한 workspace/변경된 Diff 근거는 계속 거부되고 canonical RLS는 HIGH라는 독립 대조 assertion은 통과했다. unrelated evidence를 신뢰하도록 완화한 시험이 아니다.

**완료 범위와 미수행**

실제1440×1000과390×844 viewport를 navigation 전에 설정·assert했다. pointer hit target과 keyboard 입력을 [native 증거](evidence/independent-qa1/r3-browser-results.json)에 기록했다. 실제 screenshot3개의 [크기/해시](evidence/independent-qa1/screenshots.json)를 보존했다. 두 재현 상태에서 body 가로 넘침은 없었다. desktop은 세 패널·Diff·감사, mobile은 쌓인 패널과 MEDIUM/HIGH 변화를 시각 확인했다.1280·전체 레이아웃·접근성의 PASS는 아니다. Full-page 캡처에 나타나는 fixed skip-link를 이 런에서 viewport 결함으로 재현·판정하지 않았다.

현재 실행의 [OpenAPI](evidence/independent-qa1/runtime-openapi.json)는 원래 **4 backend POST**다. Reject/role PATCH의 종합 보안 수락, DEV 범위, 위조 권한·Origin/CSRF·expiry/logout, context race, full100/정상 UI rollback/focus, Reject 무변경, 전체 metadata/audit, 401/403/409/503 및 bundle/map 보안 검증은 **미수행**이다. backend447·SQL14의 새 실행/collection과 frontend unit/type/build replay도 미수행이며 producer 숫자를 독립 통과 수로 옮기지 않았다. 실제 GitHub/Supabase/JWKS/TLS/live LLM/provider/production auth·배포는 UNEXECUTED다.

부모 static review의 role PATCH 응답 유실 후 세션 조정 제안은 **미실행 nonblocking**으로 남긴다. 느슨한 client workspace 정규식도 source 관찰이며, backend UUID 검증을 우회했다는 실행 증거는 없다. 이번 제한된 수집은 종합 security PASS가 아니다.

**보존·정리·중단 상태**

첫 무결성 preflight에서 QA가 이전 단계의 NUL tree 형식을 잘못 가정해 RC1이 났다.117개 개별 해시는 이미 일치했고, 실제 parent compact JSON 형식을 확인해 **직렬화 계산만** 좁게 교정했다. [원본 harness](evidence/independent-qa1/integrity-initial.py.txt)와 [설명](evidence/independent-qa1/preflight-notes.json)을 보존했다. 해당 초기 stderr 파일은 도구 출력 전사본으로 표시했으며 raw child 캡처로 세지 않는다. 제품 assertion은 변경하지 않았고 실제 재현 배치는 한 번씩만 실행했다.

HOME/cache/font cache/DB와 임시 출력은 허용된 ignored 디렉터리에만 두었다. Chromium Unix socket 길이 제한 때문에 TMPDIR은 같은 소유 디렉터리를 가리키는 짧은 `/proc/<owned pid>/fd/<fd>` 별칭을 사용했다. 설치·다운로드·기존 profile/runtime 변경을 하지 않았다. 생성한 키/JWT/cookie를 출력하지 않았고 [원문/공개 산출물의 fixture secret 일치 검사](evidence/independent-qa1/sanitization-check.json)에서도 노출이 없었다. 종합 bundle 검사는 미수행이다.

마지막 [DB snapshot](evidence/independent-qa1/db-final.json)은 계획2·감사5개를 지우지 않고 보존하며, 두 fixture workspace의 자원10개 값은 모두 초기 원본이다. R3 후 정리는 backend에 명시적으로 ADMIN rollback을 요청했으며 PM UI rollback 성공으로 세지 않는다. 브라우저 close와 본인 소유 서버 wait를 마쳤고 [두 소유 포트 폐쇄](evidence/independent-qa1/cleanup-verification.json)도 확인했다. 다른 서비스는 종료하지 않았다.

**candidate1 LOCAL FAIL을 보존하고 idle로 종료한다.** 원본 제품·기존 보고·후속 후보를 수정하지 않았으며 새 단계, producer 수리, commit/push를 시작하지 않는다. 부모가 원래 FE 생산자의 수리와 새 freeze를 조정할 때까지 재검증을 시작하지 않는다.
