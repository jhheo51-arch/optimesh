# OptiMesh frontend

현재 Step3 UI와 제작 검증은 [Step3 SETUP](../docs/step3/producer/SETUP.md), [REPORT](../docs/step3/producer/REPORT.md)를 따릅니다. **Mock Sandbox toggle → Quick Scan → 계획 → 역할별 선택 승인 → 확인 후 롤백**이며, 헤더 역할 전환은 명시적 로컬 demo에만 제공됩니다. Reject는 화면 검토 거절이고 서버 계획은 PENDING을 유지합니다. 아래 기존 실행환경 설명은 유지하되 StageB 검증 스크립트는 그 역사적 gate용이며 Step3 수락으로 재실행하지 않습니다.

실제 Next.js App Router / TypeScript / Tailwind 4 워크벤치입니다. 공식 shadcn `new-york` registry의 Button, Checkbox, Dialog, Badge, Card 소스를 `src/components/ui/`에 포함하고 실제 화면에서 사용합니다. 로컬 화면에는 **Sandbox / 규칙 기반 / 실제 SaaS 미연결**을 명시합니다.

## 설치 및 시작

Node 22 이상과 npm이 필요합니다. 이 디렉터리에서 실행하세요.

```bash
npm ci --ignore-scripts --no-audit --no-fund --cache .cache/npm
cp .env.example .env.local
```

`.env.local`에서 다음을 설정합니다. 파일과 환경 변수는 서버 전용이며 브라우저에 전달하지 않습니다.

```dotenv
OPTIMESH_APP_ORIGIN=http://127.0.0.1:3100
OPTIMESH_BACKEND_URL=http://127.0.0.1:8100
OPTIMESH_LOCAL_DEMO=1
OPTIMESH_ALLOW_LOCAL_PRODUCTION_BUILD=0
OPTIMESH_LOCAL_DATA_DIR=/absolute/path/to/trusted/private-fixture
```

로컬 fixture는 사용자 영구 `.data`와 분리하세요. 저장소 루트에서 예를 들어 다음과 같이 준비합니다. backend 코드는 변경하지 않습니다.

```bash
fixture_dir=$(mktemp -d /home/jhheo51/.hermes/cache/scratch/optimesh-stage-b-frontend-manual-XXXXXX)
cd backend
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m app.cli --local-dir "$fixture_dir" init
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m app.cli --local-dir "$fixture_dir" serve --port 8100
```

생성된 절대 디렉터리를 `OPTIMESH_LOCAL_DATA_DIR`에 지정합니다. `identities.json`, `auth.key`, `admin.jwt`는 신뢰된 서버 파일입니다. 토큰 파일을 출력하거나 브라우저에 복사하지 마세요. 앱은 고정 파일명만 읽고 `identities.json`의 `token_file` 경로 및 요청에서 제공한 identity/path는 사용하지 않습니다. 초기 JWT 만료 후에는 운영자가 backend 절차로 갱신해야 합니다.

별도 터미널의 `frontend/`에서:

```bash
npm run dev -- --port 3100
```

`http://127.0.0.1:3100`에서 **Sandbox 세션 시작 → 진단 → `전체 문제 해결` 또는 `fix ids: pr-1,table-1` 입력 → 계획 생성 → 항목 선택 → 승인 대화상자 → 실행 → 롤백 검토** 순서로 사용합니다. localhost와 127.0.0.1을 섞지 마세요. Origin과 Host가 정확히 일치해야 합니다.

최적화 빌드로 로컬 실행하려면 `npm run build` 후 `OPTIMESH_ALLOW_LOCAL_PRODUCTION_BUILD=1 npm start -- --port 3100`을 사용합니다. 이 opt-in은 loopback 데모만 위한 설정입니다. 공개 서버나 reverse proxy 뒤에서 local mode를 사용하지 마세요. 두 npm start/dev 명령은 127.0.0.1에 bind합니다.

## Production 인증 연결

로컬 모드를 끄고 HTTPS 앱 Origin과 HTTPS backend base를 명시합니다. 별도 경로·쿼리·userinfo가 있는 base URL은 거부합니다.

```dotenv
OPTIMESH_LOCAL_DEMO=0
OPTIMESH_ALLOW_LOCAL_PRODUCTION_BUILD=0
OPTIMESH_APP_ORIGIN=https://your-console.example
OPTIMESH_BACKEND_URL=https://your-backend.example
OPTIMESH_SUPABASE_URL=https://your-project.supabase.co
OPTIMESH_SUPABASE_PUBLISHABLE_KEY=your-public-publishable-key
```

설정된 Supabase Auth REST `/auth/v1/token?grant_type=password`로 서버가 로그인하고 `/auth/v1/user`로 identity와 서버 관리 `app_metadata.optimesh_role`을 확인합니다. user_metadata/body 역할은 사용하지 않습니다. access token은 서버 메모리에만 저장하며 refresh token은 보관하지 않습니다. access token 만료 또는 최대 1시간 이후에는 401과 재로그인을 요구합니다. approve/rollback의 자동 refresh·재시도는 없습니다. 운영자가 backend JWT 검증 설정·소유 workspace·서버 관리 역할을 별도로 준비해야 합니다. 목록 API가 없으므로 소유한 workspace UUID를 직접 입력합니다.

무설정은 설정 필요 화면이며 익명/local fallback이 없습니다. 실제 Supabase 인증·TLS·외부 SaaS·LLM은 이번 로컬 검증에서 실행하지 않았습니다.

## 보안 및 운영 경계

- HttpOnly / SameSite=Strict의 무작위 opaque 세션 cookie를 사용하며 HTTPS Origin에서는 Secure입니다. 로그아웃은 서버 세션 삭제 및 cookie 만료를 수행합니다. Supabase 전체 세션을 전역 취소하는 기능은 아닙니다.
- 모든 변경 및 session 생성/삭제는 설정된 Origin, 정확한 Host, `Sec-Fetch-Site`, `x-optimesh` custom header를 검사합니다. forwarded header를 신뢰해 Origin을 바꾸지 않습니다. 인증 없는 GET session은 비밀을 반환하지 않으며 응답은 no-store입니다.
- BFF는 scan, plan, UUID plan의 approve/rollback 네 업무 경로만 구성합니다. 브라우저는 backend URL·Authorization·identity 경로를 선택할 수 없습니다. body의 actor_role은 받지 않고 서버 세션에서 넣으며 최종 권한은 backend가 검증합니다.
- 프로세스 메모리 세션: 재시작 시 재로그인이 필요합니다. 여러 worker/instance 간 공유 세션은 구현하지 않았습니다. Production 운영 시 단일 프로세스 또는 별도 검토된 공유 세션 저장소가 필요합니다. 역방향 프록시는 외부 Host/Origin을 보존하고 직접 접근을 차단하도록 별도 검토해야 합니다. 로컬 데모에 proxy를 붙이지 마세요.
- upstream fetch는 redirect를 따라가지 않고 15초 제한, 브라우저 요청은 20초 제한입니다. 쓰기 실패/충돌은 계획을 보존하고 자동 재시도하지 않습니다. GET 상태 API가 없어 상태 polling도 없습니다. 재진단은 읽기만 수행합니다.
- CSP는 same-origin 연결/리소스, frame 차단을 적용합니다. Next 초기 hydration과 Radix inline style 때문에 inline script/style은 허용되어 있어 nonce 기반 CSP 강화를 주장하지 않습니다.
- plan 생성은 자원 변경이 없고 모든 checkbox는 미선택으로 시작합니다. HTTP200도 status/receipts/errors와 함께 판단합니다. 복구 성공과 과거 오류 이력은 별도로 표시합니다.

## 검증

저장소 루트에서 inspect 가능한 단일 실행기:

```bash
python3 frontend/scripts/verify.py
```

unit → typecheck → build → 프로젝트 내부 Chromium 설치 및 launch probe → 전용 fixture 초기화 → 실제 uvicorn/Next → desktop 1440×1000 및 mobile 390×844 Playwright를 순서대로 실행합니다. backend와 root 파일은 쓰지 않으며 fixture만 지정된 scratch 하위에 생성합니다. 포트 18100, 13100, 13101이 비어 있어야 합니다. 모든 로그·스크린샷·network의 비밀 없는 메타데이터·child RC는 `docs/stage-b/frontend/evidence/run-<timestamp>/`의 새 폴더에 저장합니다. cookie/Authorization/token은 기록하지 않습니다. 자체 시작한 서버는 finally에서 종료하고 private fixture는 조사용으로 남깁니다.

이 호스트처럼 NSS/NSPR/ALSA 또는 한글 폰트가 없으면 `python3 frontend/scripts/browser-runtime.py`(저장소 루트)를 먼저 실행하세요. 공식 Ubuntu HTTPS 패키지를 SHA256 확인 후 `frontend/.cache/browser-runtime/`에만 추출하며 apt나 시스템 설치는 하지 않습니다. 검증기는 이 디렉터리를 발견하면 해당 프로세스에만 라이브러리·fontconfig 경로를 지정합니다.

이미 완전히 다운로드된 full Chromium은 `--existing-browser`로 재사용할 수 있습니다. `--browser-only`는 기존 빌드를 사용하는 도구 수정 후의 브라우저 재검증 전용이며 빌드 결과로 취급하지 않습니다. 미완료·실패 실행은 덮어쓰지 않습니다. 최종 실제 결과와 제한은 `docs/stage-b/frontend/REPORT.md`를 확인하세요.

출처: [Next Route Handlers](https://nextjs.org/docs/app/getting-started/route-handlers), [shadcn registry](https://ui.shadcn.com/docs/registry), [Supabase password auth](https://supabase.com/docs/guides/auth/passwords), [Playwright requirements](https://playwright.dev/docs/intro#system-requirements).
