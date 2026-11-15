# Stage B frontend 생산자 보고서

2026-11-15 KST. Next.js 프런트엔드 및 실제 로컬 백엔드 브라우저 흐름 구현을 완료했다. 변경 범위는 `frontend/**`, `docs/stage-b/frontend/**` 및 허용된 frontend 전용 scratch/cache다. backend 코드·사용자 영구 `.data`·root 상태/계약 파일은 수정하지 않았다. 에이전트 생성, 터널, 배포, 외부 서비스 쓰기는 수행하지 않았다. **이 보고서는 생산자 자체 검증이며 독립 QA 또는 combined candidate 승인이 아니다.**

## 결과와 실제 RC

| 검증 | 실제 결과 | 증거 |
| --- | --- | --- |
| 단위/컴포넌트/서버 BFF | 10/10 통과, RC0 | [최종 unit.log](evidence/run-20261115-222754/unit.log) |
| TypeScript | RC0 | [typecheck.log](evidence/run-20261115-222754/typecheck.log) |
| Next production build | Next16.4.6, RC0 | [build.log](evidence/run-20261115-222754/build.log) |
| 실제 Chromium launch | RC0 | [probe](evidence/run-20261115-223041/browser-launch-probe.log) |
| 전용 fixture init | RC0 | [init](evidence/run-20261115-223041/fixture-init.log) |
| main browser | 16 시나리오 통과, RC0, JS page error 0 | [browser.log](evidence/run-20261115-223041/browser.log), [구조화 결과](evidence/run-20261115-223041/browser-results.json) |
| 실제 무설정 Next UI | 4 시나리오 통과, RC0 | [setup 결과](evidence/run-20261115-223041/setup-browser-results.json) |
| npm audit --json | RC0, high/critical/전체 취약점 0 | [audit 최종 JSON](evidence/npm-audit-02.json) |
| 최종 앱 묶음 실행 | overall RC0 | [build run child RC](evidence/run-20261115-222754/child-rc.json) |
| 브라우저 후속 실행 | overall RC0, 빌드 재실행 안 함 | [browser child RC](evidence/run-20261115-223041/child-rc.json), [실제 빌드 출처](evidence/run-20261115-223041/build-reused.json) |

최종 브라우저가 사용한 production build ID는 `T1NdFErVqgo6UInXjVrW5`다. 이후 앱 소스/의존성 변경은 없으며 검증 스크립트·문서만 보강했다. 백그라운드 서버는 검증 후 소유 process group에 SIGTERM으로 종료했다. backend -15, Next 143은 의도된 종료 RC이며 테스트 RC0으로 바꾸지 않았다. [종료 기록](evidence/run-20261115-223041/server-cleanup.json). 종료 후 18100/13100/13101 listener가 없음을 확인했다.

## 구현

- Next App Router + TypeScript + Tailwind4. 공식 shadcn `new-york` registry의 Button, Checkbox, Dialog, Badge, Card 소스를 실제 화면에 사용한다. 디자인은 `popular-web-designs/templates/supabase.md`의 charcoal171717 / border2e2e2e / emerald3ecf8e를 적용하고 시스템 한글 sans를 사용한다. 한글 원격 폰트 요청은 없다.
- 데스크톱 sidebar, 모바일 접근 가능한 탐색, workspace identity/UUID 입력, 진단 score/raw/collected_at·종류·severity·resource를 실제 응답에서 표시한다. 초기 점수·차트·연결 상태를 만들지 않는다.
- 명령 → 원본 Before/After → 기본 미선택 → 전체 선택/해제 및 개수 → 선택 요약/역할 표시 승인 Dialog → 실제 receipts/errors/audit → 명시적 롤백 Dialog → 실제 재진단. PENDING에는 `승인 전: 변경 없음`을 표시한다.
- workspace 변경·새 계획은 선택을 초기화한다. HTTP200 APPROVED/errors/UNKNOWN은 성공으로 표시하지 않는다. 401은 재로그인과 승인 비활성화, 403/409/503은 명확한 오류로 표시한다. 충돌·timeout 후 쓰기를 자동 재시도하지 않고 기존 계획 ID와 응답을 보존한다. GET 상태 API를 만들거나 폴링하지 않는다.
- BFF는 서버 설정의 trusted base에 네 backend 업무 경로만 구성한다. 클라이언트는 upstream/path/identity 파일을 선택하지 못한다. 요청 스키마는 strict하며 body의 actor_role을 받지 않고 세션 역할을 넣는다. 최종 소유권·권한은 backend가 검증한다.
- Origin/Host/Sec-Fetch-Site/custom-header 검사, JSON 크기 제한, redirect 차단, 15초 upstream timeout. cookie는 opaque random / HttpOnly / SameSite Strict이며 HTTPS에서 Secure. 토큰·키는 서버 메모리/신뢰된 파일에만 존재한다. [실제 fixture 비밀 비노출 검사](evidence/secret-scan-final.json).
- 명시적인 local opt-in에 한해 고정 `identities.json`/`admin.jwt`/`auth.key`를 읽는다. server 파일의 token_file 경로와 request의 임의 path/role은 사용하지 않는다. production 설정이 없으면 설정 화면이며 local fallback은 없다.
- Production Supabase 로그인은 서버의 실제 Auth REST token 교환과 `/auth/v1/user` 검증으로 연결했다. refresh token은 버리고 access 만료/최대1시간에 재로그인을 요구한다. 자동 refresh 후 write 재전송은 없다. **실제 Supabase 로그인은 실행하지 않았으며 인증 protocol 테스트는 명시적 fetch 대역이다.**

## 실제 로컬 검증과 대역의 구분

실제 uvicorn+Next+새 SQLite fixture에서 desktop1440×1000 / mobile390×844 viewport를 **navigation 전에 설정·assert**했다. native Playwright click/keyboard Space/Tab/Enter를 사용했다. evaluate는 모바일 document width 측정만 수행했으며 DOM click이나 handler probe를 사용하지 않았다. [viewport/native action/network 메타데이터](evidence/run-20261115-223041/browser-results.json).

실제 백엔드: scan55 → PENDING 후 다시 scan55 → pr-1만 승인60 → 영수증/감사 확인 → rollback55, 전체5개 승인100 → 별도 브라우저에서 실제 빈 계획 확인 → 원래 계획 rollback55. 새 계획/UUID 변경 시 선택 reset, 두 실제 세션의 stale Diff409, 자동 write 재시도 없음, 로그아웃의 서버 세션 삭제도 검증했다. 모바일도 실제55→60→55와 가로 page overflow 없음을 확인했다.

명시적 browser 전송 대역: HTTP200 APPROVED+errors+UNKNOWN, 503 write 미확정, 403 표시, 401 세션 만료, 빈 계획. 지연 scan은 실제 backend 응답의 전달만 지연했다. 대역 구간은 network 결과의 DOUBLE_START/END로 표시하며 실제 장애 주입/외부 SaaS 증거로 세지 않는다. BFF 단위 테스트의 로컬 HTTP server 및 Supabase protocol 대역 역시 backend/Supabase live 검증과 구분한다.

추가 실제 무설정 Next 서버(13101): backend/Supabase 미설정 화면, 업무 버튼 비활성, session null/configured false, Origin 없는 session POST403, native keyboard skip navigation을 확인했다.

## 스크린샷

최종 브라우저 실행의 실제 fullPage PNG 12개다. 캡처용 이미지 합성/시뮬레이션은 없다. viewport와 PNG 전체 높이는 별개다. [실제 PNG 크기](evidence/run-20261115-223041/screenshot-metadata.json).

- [desktop 진단55](evidence/run-20261115-223041/desktop-scan55.png), [PENDING Diff](evidence/run-20261115-223041/desktop-pending.png)
- [부분 실행60](evidence/run-20261115-223041/desktop-one-executed60.png), [전체 실행100](evidence/run-20261115-223041/desktop-full100.png), [복구55](evidence/run-20261115-223041/desktop-rollback55.png)
- [실제 빈 계획](evidence/run-20261115-223041/desktop-actual-empty-plan.png), [실제 conflict409](evidence/run-20261115-223041/desktop-actual-conflict409.png), [전송 대역 부분 실패](evidence/run-20261115-223041/desktop-double-partial.png)
- [mobile PENDING](evidence/run-20261115-223041/mobile-pending390.png), [mobile 실행60](evidence/run-20261115-223041/mobile-executed60.png), [mobile 복구55](evidence/run-20261115-223041/mobile-rollback55.png), [실제 무설정 화면](evidence/run-20261115-223041/mobile-actual-unconfigured.png)

## 실패·수정 이력 보존

- `tdd-01-red.log`: Node의 TypeScript 직접 실행 미지원 설정 실패. 기능 RED로 주장하지 않는다. 이후 설치된 tsx로 origin/path/session/panel의 실제 실패→통과를 기록했다. 로그를 덮어쓰지 않았다.
- `run-20261115-213431`: unit/type/build RC0이나 Playwright1.57의 Ubuntu26.04 미지원으로 browser-install RC1, 전체 실패.
- `run-20261115-213912`: download가 중단됐고 child-rc.json이 없어 미확정. 완주/성공으로 세지 않는다. 완성 표시가 있던 chrome 파일도0바이트였음을 [검사 기록](evidence/interrupted-cache-inspection-01.json)으로 보존했고 캐시는 별도 `.cache/interrupted-browser-*`로 이동했다.
- `npm-audit-01.json`: Zod high1/esbuild low1. 공식 npm 확인 후 Zod4.6.7, tsx4.23.15로 패치했다. 최종 audit02는0건이다.
- `run-20261115-220821`, `221057`: 앱 빌드는 통과했지만 각각0바이트/필수 shared library 부재로 browser probe 실패. 정상 Chromium을 재다운로드하고 공식 Ubuntu 패키지를 SHA256 확인 후 frontend cache에만 추출했다. apt·OS override·시스템/글로벌 설치는 없다. [런타임 패키지 출처와 해시](evidence/browser-runtime-packages-01.json).
- malformed upstream write 응답이422로 처리되는 실패를 `tdd-10`에서 확인하고 미확정503으로 수정해 `tdd-11`에서 통과했다.
- `run-20261115-222010`: 실제 scan55 성공 후 현행 backend의 명시적 명령 규칙 때문에 unsupported_planning_instruction409. backend를 변경하지 않고 지원 명령 `전체 문제 해결`/`fix ids: …`로 UI/테스트 안내를 맞췄다.
- `run-20261115-222245`: 실제 데스크톱 흐름 등12개 통과 후 401 시 승인 UI가 활성인 결함을 발견했다. 서버는 차단하고 있었으며 UI도 비활성화하도록 고쳐222553·222754·223041에서 통과했다.
- 초기 browser-only metadata의 source 필드에는 과거 run213431이 상수로 남아 있었다. 221057은 실제220821 빌드, 222245는 실제222010 빌드를 재사용했다. 원본은 유지하며 여기서 정정한다. 최종223041은 last-build provenance를 기록해 실제222754와 정확히 연결한다.

## 파일·재실행·외부 한계

[frontend README](../../../frontend/README.md)에 npm ci, 환경 설정, 정확한 로컬 시작, Production 설정과 재실행 절차를 적었다. [검증 스크립트](../../../frontend/scripts/verify.py)는 시간 제한·독점 evidence 디렉터리·자체 서버 cleanup을 포함한다. main browser와 setup browser는 별도 inspect 가능한 모듈이다. backend 코드 hash는 component manifest에 포함하지 않는다.

주요 파일: `src/app/` 페이지·layout·CSS·BFF route, `src/lib/` 계약/schema·security·server/session, `src/components/` Workbench·PlanPanel·실제 shadcn UI5개, `tests/`4개 테스트 파일, `scripts/` 검증/브라우저/runtime helpers, package/lock/config/env example/README. 정확한 파일별 SHA256은 [컴포넌트 manifest](COMPONENT_MANIFEST.json)에 수록한다. 생성 캐시·node_modules·.next·scratch는 제외한다.

잔여 외부 준비: 실제 HTTPS app/backend Origin, Supabase project/publishable key와 사용자/서버 관리 역할/소유 workspace, backend production JWT 검증 설정이 필요하다. 현재 production 세션 저장소는 process memory이며 재시작 시 재로그인, 여러 instance 공유는 미구현이다. logout은 앱 세션 삭제이며 Supabase 전체 세션 revoke를 주장하지 않는다. local demo를 proxy/public network에 노출하면 안 된다. CSP는 hydration/Radix inline을 허용하여 nonce 기반 CSP 강화를 주장하지 않는다.

실제 Supabase/TLS/multisession 배포/LLM/live SaaS 호출·쓰기·롤백·배포는 실행하지 않았다. 부모의 combined candidate 동결 및 독립 UI/integration/security QA가 다음 단계다.

공식 참고: [Next Route Handlers](https://nextjs.org/docs/app/getting-started/route-handlers), [shadcn](https://ui.shadcn.com/docs/registry), [Supabase password auth](https://supabase.com/docs/guides/auth/passwords), [Playwright supported OS](https://playwright.dev/docs/intro#system-requirements).
