# Step3 생산자 보고 — 3패널 대시보드 / multi-SaaS Diff

2026-11-17 KST. **구현 및 제작자 로컬 검증 완료, 부모 freeze·독립 QA 대기.** 전체 제품 수락·live 서비스·배포 수락이 아니다. 기준 HEAD는 `60ab0b1c5b3bdf29f7d3772f07293d4ca423d400`이다. 기존 frontend owner/runtime을 유지했고 에이전트·디자이너 세션을 생성하지 않았다. Mira의 확인된 handle/디자인 승인을 주장하지 않는다.

변경은 `frontend/**`와 이 `docs/step3/producer/**`에 한정했다. backend, 계약/DDL, root 상태/공유 문서, package/lock, 기존 테스트 4개, 옛 보고·증거를 수정하지 않았다. 설치·업그레이드·다운로드·SaaS 쓰기·배포·commit/push도 수행하지 않았다. 1+1 / Web+CLI / NAVER WORKS 방향을 바꾸거나 구현하지 않았다. 옛 StageB PARTIAL/PAUSED gate는 그대로다.

## 실제 최종 결과

원문은 ignore 확인 후 생성한 **단일** `evidence/run-20261117-092707/`에 보존했다. 재시도마다 독점 label을 쓰고 원문을 덮어쓰지 않았다. 최종 결과만 고유 집계했다.

| 검사 | 결과 | 실제 증거 |
| --- | --- | --- |
| 프런트 전체 unit/component/server | **25/25**, RC0 = 기존10 + 신규15 | `23-final-checks-unit.stdout.log`, `.stderr.log` |
| TypeScript | RC0 | `23-final-checks-typecheck.*.log` |
| Next production build | RC0, 기존 의존성 그대로 | `23-final-checks-build.*.log`, `23-final-checks-build-provenance.json` |
| 실제 main browser | **15 고유 workflow**, RC0, page error0 | `24-final-browser-browser.*.log`, `24-final-browser-browser.json` |
| 실제 짧은 만료 세션 | **2 고유 검사**, RC0 | `24-final-browser-expiry-browser.*.log`, `24-final-browser-expiry.json` |
| 실제 DB 읽기 확인 | Reject 서버 PENDING / 감사0, 모든 초기 자원5개 정확히 복구 | `24-final-browser-db-verification.json` |
| 전체 실행·서버 종료 | 최종 checks/browser overall RC0 | `23-final-checks-child-rc.json`, `24-final-browser-child-rc.json` |

[프로그램 집계·검사 결과](evidence/run-20261117-092707/VERIFICATION.json), [소스 파일·해시 manifest](evidence/run-20261117-092707/FILE_MANIFEST.json). 원래 테스트 assertion과 의존성 파일의 HEAD 해시 동일 여부도 manifest에 기록한다. 반복 실행의 통과 수를 더하지 않았다. SQL/전체 backend 회귀·옛 StageB 독립 QA를 이번 결과로 주장하지 않는다.

## 실제 동작

- 데스크톱 1440×1000 및 1280×1000: **소스/진단 — ExecutionPlanCard — 메타데이터/Audit Trail**의 세 패널이 같은 행에서 동시에 보인다. 오른쪽 트리와 타임라인은 개별 스크롤로 함께 접근한다. 390×844는 한 열과 패널 탐색 링크로 전환한다. body 가로 넘침 없음, 키보드 포커스·reduced motion을 확인했다. 색상·shadcn/Radix 구성은 기존 dark/emerald 계열을 유지했다.
- 소스는 GitHub/Supabase/Notion의 **Mock fixture**임을 표시한다. 라이브 연결 아이콘을 만들지 않는다. Quick Scan/실행·복구 후 scan 응답만으로 score/raw/collection time을 갱신한다. 타이머·push·상태 GET/stream은 없다. 한 브라우저의100 실행 후 다른 브라우저의55가 수동 진단 전 유지되는 것까지 실제 확인했다.
- provider/risk 배지, red Before/green After JSON 및 텍스트 표기, 개별 선택·허용 항목 전체 선택·개수, `Approve & Execute (n)`, 명시적 승인/복구 대화상자를 제공한다. 로컬 명령 입력은 현재 규칙 기반 planner를 호출하며 live AI가 아니다.
- RLS는 scan 누락·Low 표기에도 HIGH다. 기타 canonical 원본 Diff와 일치하는 scan severity만 Critical→HIGH / Medium→MEDIUM / Low→LOW로 변환한다. 알 수 없는 action/shape/근거는 HIGH·선택 차단이다. 서버 wire에 risk를 추가하지 않았다. 실행 후 이슈가 사라져도 원본 계획의 위험도 근거를 보존한다.
- PM은 notion(그리고 HIGH 차단), DEV는 github/supabase, ADMIN은 알려진 전체 범위만 UI handler/checkbox/select-all/button에서 재검사한다. BFF는 계속 브라우저 actor_role을 거부하고 세션 역할을 주입한다. backend가 최종 소유권·범위를 검증한다.
- 역할 변경은 **PATCH /api/session**이라는 BFF 세션 동작이며 backend 업무 API 추가가 아니다. 명시적 loopback local demo의 서명·issuer/audience/시간/ADMIN 원본 fixture를 검증한 뒤 같은 owner/workspace의 최대300초 역할 토큰을 서버에만 보관한다. opaque cookie를 교체하고 이전 앱 세션을 삭제한다. production은 전환403, dropdown은 잠김이다. 원본 fixture 만료 이후 새 역할 세션을 만들지 않는다.
- Mock toggle은 local 앱 세션 진입/종료뿐이다. DB reset·SaaS 연결·서버 config 변경을 하지 않는다. 역할/모드/identity/workspace 변경·401은 계획·선택·대화상자·관찰 metadata·현재 audit cache를 비운다. epoch/context 검사와 단일 작업 lock으로 늦은 응답·중복 제출을 막는다.
- Reject는 **“이 화면에서 검토 거절 — 서버 계획은 PENDING 유지”**를 화면에 명시한다. 선택 해제 및 그 검토의 실행 차단만 하며 네트워크 변경·가짜 REJECTED·클라이언트 감사가 없다. **durable rejection은 미지원**이며 reject API/approve([])를 만들지 않았다.
- 트리는 관찰된 이슈 및 verified actual만 표시한다.100에서 이슈0이어도 기존 컨텍스트의 확인된 자원5개를 보존하고, 새로운 컨텍스트의100에서는 모르는 건강 자원을 만들지 않는다. 미검증 receipt는 마지막 확인 값을 덮어쓰지 않는다. Audit Trail은 수신한 서버 기록을 ID로 합쳐 원래 actor/time/result를 읽기 전용으로 표시한다. 전역 history/암호학적·관리자 변조 방지 주장이 아니다.
- 미확정/오류/충돌을 성공으로 바꾸거나 자동 재시도하지 않는다. EXECUTED는 검증된 실행 receipt가 있어야 완료 문구와 복구 버튼을 제공하며 ROLLED_BACK도 검증 receipt 없이는 “복구 검증 완료”를 표시하지 않는다. 부분·미확정 복구의 운영자 재조정 UI는 제공하지 않는다.

## 실제 browser / API / DB 구분

브라우저 API route mock을 사용하지 않았다. 모든 실행은 새 전용 SQLite fixture, 실제 uvicorn 및 served production Next 모듈을 사용했다. viewport는 navigation 전에 설정·assert했다. click/Space/Tab/Escape/select는 Playwright native 동작이며 evaluate는 너비/패널 bounding box 측정만 수행했다.

- PM: plan5, RLS2개·GitHub2개 선택 불가, 전체 선택1개 Notion만 → **55→60→55**. 실제 BFF/backend 위조 RLS 선택403, body actor_role 위조422. 비선택4개의 원본 값 보존, PM actor 감사1/복구 후2 확인.
- DEV: Notion 선택 불가, 허용4개 → **55→95→55**, DEV 감사4/복구8 확인.
- ADMIN: 전체5개 → **55→100→55**, 실행 감사5/복구10,100에서 verified actual5개와 scan 이슈0 확인.
- 동일 approve/rollback을 APIRequest로 명시 재요청하여 감사 ID/receipt가 늘거나 바뀌지 않음과 score 불변을 확인했다. 사용자 UI는 자동 재요청하지 않는다.
- Reject 클릭 직전/직후 네트워크 요청 수 불변, 선택·실행 차단을 확인하고 전용 DB를 읽어 PENDING·감사0을 검증했다. 마지막 DB 자원은 초기5개와 정확히 같았다.
- Sandbox off/on 후 session null·UI context 초기화, DB100 보존, workspace 편집 후 초기화, malformed role422, 실제8초 fixture 만료 이후401과 작업 비활성화를 확인했다.
- desktop/mobile 승인 Dialog Escape·취소 및 rollback Dialog Escape 후 **정확한 원래 버튼으로 포커스가 복귀**했다. 이 새 Step3 gate의 수리·검증이지 옛 StageB gate의 재승인이 아니다.

Production role403, source 서명 변조·만료, Origin/CSRF·비밀 비노출·role/path injection은 신규/기존 서버 unit에서 검증했다. Production denial은 주입된 서버 세션의 handler 검사이며 실제 Supabase login·production HTTPS 세션 검증으로 세지 않는다. race/unknown receipt/LOW 위험도는 결정적 unit 사례이고 외부 장애나 실데이터 결과가 아니다.

## 스크린샷

최종 actual Chromium PNG **12개**. 합성 이미지가 아니며 fullPage 높이와 viewport 높이는 다르다. [`SCREENSHOTS.json`](evidence/run-20261117-092707/SCREENSHOTS.json)에 정확한 크기·파일명을 기록했다.

- [1440 대시보드](evidence/run-20261117-092707/24-final-browser-desktop1440-pending.png), [1280 대시보드](evidence/run-20261117-092707/24-final-browser-desktop1280-pending.png)
- [PM HIGH 차단](evidence/run-20261117-092707/24-final-browser-desktop-pm-high-blocked.png), [PM60](evidence/run-20261117-092707/24-final-browser-desktop-pm-verified60.png), [DEV95](evidence/run-20261117-092707/24-final-browser-desktop-dev95.png)
- [ADMIN100](evidence/run-20261117-092707/24-final-browser-desktop-admin100.png), [복구55](evidence/run-20261117-092707/24-final-browser-desktop-admin-rollback55.png), [화면 내 거절](evidence/run-20261117-092707/24-final-browser-desktop-local-rejection.png)
- [390 Diff](evidence/run-20261117-092707/24-final-browser-mobile390-pending.png), [390 실행60](evidence/run-20261117-092707/24-final-browser-mobile390-verified60.png), [390 복구55](evidence/run-20261117-092707/24-final-browser-mobile390-rollback55.png), [실제 만료401](evidence/run-20261117-092707/24-final-browser-actual-expiry401.png)

## 실패·수정 기록과 종료

원문 RED/GREEN/실패 로그는 같은 ignored run 안에 남겼다. risk01→02, context03→04, local role05→06, dashboard07→10, plan evidence13→14, rollback receipt21→22가 실제 기능 실패→통과다.08 JSX import/parse 및09/11/12 타입 오류는 설정/구현 오류 기록이며 기능 RED로 세지 않는다.

16-browser는 긴 TMPDIR의 Chromium Unix socket 경로 제한으로 launch RC1이었다. HOME/cache/DB는 계속 ignored private에 두고 socket TMPDIR만 짧은 `frontend/.cache/t*` 전용 경로로 옮겨, 검증 후 그 소유 경로만 정리했다.18-visual-red는 실제 Audit Trail viewport ratio0을 발견했고 트리/타임라인 내부 스크롤로 수정했다.20-browser는13220 EADDRINUSE 시작 실패였다. 다른 프로세스를 종료하지 않고 후속 실행은 빈 loopback 포트를 배정했다. 각 실패의 child RC/stdout/stderr를 보존했다.

최종 검증 명령 child RC는0이고, 상주 서버는 finally에서 의도적으로 SIGTERM 종료했다(backend -15, Next143; 성공 RC로 덮어쓰지 않음). 짧은 socket cache는 정리했고 private DB/identity는 ignored·로컬 전용으로 보존했다. 비밀 검사와 listener 정리 결과는 `VERIFICATION.json`을 따른다.

외부/수락 한계와 재실행은 [SETUP](SETUP.md), 구현/미지원 경계는 [CAPABILITIES](CAPABILITIES.md). 실제 Supabase/JWKS/TLS/live SaaS/LLM/배포·사업 CLI·로드맵 통합·production 다중 instance 세션·전역 감사 조회·durable Reject는 이 작업에 포함하지 않았다. 부모가 후보를 동결한 뒤 독립 QA를 수행해야 한다.
