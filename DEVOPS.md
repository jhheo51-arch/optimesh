# OptiMesh 클라우드 구축 순서

## 문제 정의

계정과 비밀이 없는 상태에서 배포 파일만으로 실제 서비스를 완성할 수는 없다. 이 문서는 프롬프트 5의 코드를 재사용하여 Supabase, Vercel과 Backend 호스팅을 연결하는 최초 구축 순서다. GitHub 로그인과 권한 승인, 요금제 선택, 비밀 입력은 사용자가 담당한다. 현재 실제 클라우드 배포와 연결 성공을 확인한 기록은 없다.

## 문제 해결

### 1. 저장소와 배포 환경 선택

GitHub의 `jhheo51-arch/optimesh`를 사용한다. 이 문서와 설정이 포함된 커밋이 원격에 반영됐는지 먼저 확인한다. Backend는 **Render 또는 Railway 중 하나만** 선택한다. Preview와 운영 프로젝트, DB와 비밀을 구분하고 실제 고객 자료가 없는 테스트 환경부터 시작한다. 요금제와 생성할 리소스는 첫 적용 화면에서 확인한다.

| 서비스 | 소스/구성 |
|---|---|
| Vercel | 저장소 Root Directory `frontend`, 기존 `frontend/vercel.json` |
| Render | 저장소 루트의 `render.yaml`, Dockerfile `backend/Dockerfile`, context `backend` |
| Railway | 서비스 Root Directory `/backend`, Config File 경로 `/backend/railway.json` |

Render는 Blueprint를 저장소 루트에서 찾으므로 `render.yaml`을 루트에 둔다. Railway는 서비스 Root Directory를 설정해도 Config File 경로가 자동으로 따라가지 않으므로 두 값을 각각 지정한다. 호스팅 계정에 현재 비공개 GitHub 저장소의 접근 권한을 부여해야 한다. [Render 공식 설명](https://render.com/docs/blueprint-spec), [Railway 공식 설명](https://docs.railway.com/deployments/monorepo)

### 2. Supabase DB 준비

Supabase에 OptiMesh 전용 테스트 프로젝트를 만들고 Project URL과 연결 정보를 비밀관리 도구에 보관한다. 관리자 연결로 기존 `supabase/migrations/001_init_optimesh.sql`, `002_stage_a_durable_internals.sql` 순서로 검토 적용한다. 기존 DB에 무조건 재적용하지 않는다. 필요한 `auth.users`, `auth.uid()`, `service_role` 전제를 먼저 확인한다.

Backend의 PostgreSQL 로그인에는 기존 코드가 사용하는 `SET LOCAL ROLE service_role` 권한이 필요하다. TLS 호스트명과 인증서 검증은 유지한다. DB 역할과 migration 적용은 이 단계의 명시적 운영 작업이며 앱 기동이나 Docker build가 자동 수행하지 않는다. 백업과 사용자별 격리 확인 전 운영 DB로 승격하지 않는다.

### 3. Supabase 로그인 계정 준비

Supabase Auth에 테스트 사용자를 만들고 이메일 확인 등 프로젝트가 요구하는 인증 절차를 완료한다. 신뢰된 관리자 경로에서 `app_metadata.optimesh_role`에 필요한 PM/DEV/ADMIN 값을 지정한다. 공개 가입만으로 ADMIN이 되게 설정하지 않는다. 프런트가 사용하는 email/password 로그인이 활성화되어 있어야 한다.

비대칭 서명 JWT와 issuer, JWKS URL을 확인한다. `OPTIMESH_JWT_ISSUER`와 `OPTIMESH_JWKS_URL`은 같은 HTTPS Origin이어야 하며 audience는 `authenticated`다. user_metadata나 브라우저 요청의 역할로 서버 권한을 대체하지 않는다. 해당 계정으로 발급된 JWT의 실제 검증은 Backend 배포 후 따로 수행한다.

### 4. 비밀 생성과 보관

연결 암호화용 안정적인 Fernet 키와 Frontend 세션 암호화용 무작위 32바이트 키(64자리 16진수)를 별도로 생성한다. 생성 절차는 비공개 운영 환경에서 진행하고 값을 채팅, 로그, Git이나 Docker 빌드 인자에 출력하지 않는다. 호스팅의 Secret 설정에 직접 입력한다. Vercel은 공개 설정과 비밀에 서로 다른 타입을 제공한다. [Vercel 공식 설명](https://vercel.com/changelog/environment-variables-now-use-config-and-secret-types)

재배포 때 연결 암호화 키를 바꾸면 기존 연결 암호문을 읽을 수 없다. 동일 키를 보존하고 DB 백업과 별도로 관리한다. `OPTIMESH_CONNECTION_KEY`와 `OPTIMESH_CONNECTION_KEY_FILE`은 동시에 설정하지 않는다. 브라우저용 `NEXT_PUBLIC_*` 변수에는 키와 토큰을 넣지 않는다.

### 5. Vercel 프로젝트와 Frontend URL 확보

Vercel에서 저장소를 가져오고 Root Directory를 `frontend`, Framework를 Next.js, Node를 24로 설정한다. 기존 `vercel.json`의 설치와 빌드 명령을 사용한다. 최초 Preview에서는 비밀 없이 랜딩과 `/dashboard?demo=1`의 모의 데모만 확인해도 된다. 이때 `/dashboard` 운영 워크벤치는 설정 필요 상태가 정상이며 실제 연결 완료가 아니다.

Vercel이 발급한 실제 HTTPS URL을 확인한다. Preview와 운영은 도메인과 비밀을 분리한다. 브라우저의 주소창에서 확인한 **정확한 Origin**을 다음 Backend의 `FRONTEND_URL`과 Frontend의 `OPTIMESH_APP_ORIGIN`에 각각 입력한다. URL 끝의 경로, 쿼리와 wildcard를 넣지 않는다.

### 6. Backend 호스팅 구축

Render를 선택하면 루트 `render.yaml`을 Blueprint로 읽는다. 비밀과 사용자별 URL은 `sync: false` 입력값으로 남아 있다. Dockerfile CMD가 기존 `python -m app.production`을 실행하므로 별도 Gunicorn 설치나 이중 실행 명령을 추가하지 않는다. `autoDeployTrigger`는 최초 검증 전 `off`이며, 첫 적용과 배포는 사용자 계정에서 수행한다.

Railway를 선택하면 빈 서비스를 만들고 Root Directory `/backend`, Config File `/backend/railway.json`을 설정한다. 공식 monorepo 안내처럼 설정과 변수를 준비한 뒤 소스를 연결하고 배포한다. `railway.json`의 Docker builder와 같은 운영 진입점을 사용한다. 성공 후 Public Networking에서 HTTPS 도메인을 확보하고 실제 `PORT`를 확인한다. 다른 Backend 서비스를 중복 생성할 필요는 없다.

두 서비스 모두 다음 값을 Backend 환경변수에 등록한다. 전체 예시는 루트 `.env.example`에 있고, 로컬 파일을 호스팅이 자동으로 읽는다고 가정하지 않는다.

| 변수 | 입력 기준 |
|---|---|
| `OPTIMESH_AUTH_MODE` | `supabase` 고정, local 인증은 클라우드 진입점이 거부 |
| `OPTIMESH_DATABASE_URL` | TLS PostgreSQL 비밀 연결 문자열 |
| `OPTIMESH_DB_SSLROOTCERT` | `system` 또는 신뢰할 수 있는 CA 파일 경로 |
| `OPTIMESH_JWT_ISSUER` / `OPTIMESH_JWKS_URL` | 해당 Auth 프로젝트의 HTTPS 주소 |
| `OPTIMESH_JWT_AUDIENCE` | `authenticated` |
| `OPTIMESH_CONNECTION_KEY` | 4단계에서 보존한 Fernet 키. 파일 마운트라면 대신 `_FILE` 사용 |
| `OPTIMESH_PLANNER_MODE` | `rule`, 이번 작업에서 LLM을 켜지 않음 |
| `FRONTEND_URL` | 정확한 HTTPS Frontend Origin 하나. 생략하면 CORS 비활성화 |
| `WEB_CONCURRENCY` | 기본 `1`. 늘리기 전 실제 DB 부하와 다중 프로세스 검증 필요 |
| `OPTIMESH_GRACEFUL_TIMEOUT` | 기본 `30`초. 측정한 요청 종료 시간에 맞춰 검토 |
| `PORT` | 호스팅이 주입하는 값 사용 |

Uvicorn의 기본 프로세스 관리 기능을 재사용하며 reload는 켜지 않는다. proxy header 신뢰, 접근 로그와 서버 식별 헤더는 끈다. 신뢰할 수 없는 forwarded header를 근거로 local 인증을 허용하지 않는다. [Uvicorn 공식 설명](https://uvicorn.dev/deployment/)

Health check는 `/openapi.json`이다. 200은 프로세스 응답 확인이며 DB, JWT, SaaS의 정상 동작 증거가 아니다. 호스팅 빌드나 health check 실패 시 비밀 원문을 로그로 출력하지 말고 설정 이름과 오류 유형으로 원인을 좁힌다.

### 7. Vercel 환경변수 연결과 재배포

Backend의 실제 HTTPS 주소를 확보한 뒤 Vercel의 해당 Preview/운영 환경에 아래 값을 등록하고 재배포한다.

| Frontend 변수 | 입력 기준 |
|---|---|
| `OPTIMESH_APP_ORIGIN` | 브라우저가 여는 정확한 HTTPS Origin, 경로와 끝 slash 없음 |
| `OPTIMESH_BACKEND_URL` | Backend HTTPS Origin. 서버 전용 |
| `OPTIMESH_SUPABASE_URL` | 로그인용 Supabase Project URL |
| `OPTIMESH_SUPABASE_PUBLISHABLE_KEY` | 로그인용 publishable key. Service Key가 아님 |
| `OPTIMESH_SESSION_KEY` | 4단계의 Frontend 전용 64자리 비밀 |
| `OPTIMESH_LOCAL_DEMO` / `OPTIMESH_ALLOW_LOCAL_PRODUCTION_BUILD` | 둘 다 `0` |
| `OPTIMESH_LOCAL_DATA_DIR` | 운영에서는 설정하지 않음 |
| `OPTIMESH_REGISTERED_CONNECTIONS` | 처음 `[]`, 연결 등록 후 소유자별 메타데이터만 추가 |

브라우저는 `/api/session`, `/api/business/scan` 등 같은 Origin의 Next.js API만 호출한다. 기존 BFF가 Host/Origin/CSRF, 엄격한 스키마와 암호화 쿠키를 검사한 뒤 Backend의 고정 4개 API로 전달한다. `NEXT_PUBLIC_API_URL`이나 `/api` 전체를 넘기는 rewrite는 추가하지 않는다. 이는 프롬프트 6이 제시한 **API 라우트 프록시 또는 공개 환경변수** 중 기존 서버 프록시를 재사용한 선택이다.

`FRONTEND_URL`은 선택적 CORS 허용값이며 BFF의 서버 간 요청에는 필요하지 않다. 설정하면 해당 Origin에 CORS 응답을 제공하며 사전 요청의 허용 범위는 POST와 추가 헤더 Authorization/Content-Type이다. `*`, `*.vercel.app`, 여러 URL, HTTP, 사용자정보, 경로/쿼리/fragment는 거부한다. 쿠키를 동반한 Backend CORS는 허용하지 않는다. CORS 허용은 JWT 인증이나 소유권 검사를 대체하지 않는다.

### 8. 실제 연결 등록과 배포 수락

기존 [DEPLOYMENT.md의 운영자 연결 등록](DEPLOYMENT.md#운영자의-실제-연결-등록)을 따른다. 토큰은 서버에서 암호화하며 초기 `allow_writes`는 false다. GitHub는 대상 저장소에 제한한 PAT, Supabase RLS는 Management API PAT를 사용한다. 사용자 결정에 따라 웹에서 비밀을 입력하거나 OAuth를 수행하지 않는다.

완료 검사는 아래 순서다.

1. 공개 랜딩과 모의 데모의 독립 상태를 확인한다.
2. Supabase 계정으로 로그인하고 쿠키와 실제 Backend JWT 검증을 확인한다.
3. 본인 연결 목록과 읽기 스캔 성공, 타인 workspace 거절을 확인한다.
4. 읽기 전용 연결의 외부 쓰기 거부와 오류 표시를 확인한다.
5. HTTPS 경로, DB TLS와 권한 격리, 브라우저/로그의 비밀 비노출, 백업과 복원 절차를 확인한다.

이 조건을 충족한 후 반복 배포를 자동화한다. Render는 CI 검사도 준비한 뒤 `autoDeployTrigger: checksPass`로 전환할 수 있다. Railway와 Vercel은 각 프로젝트에서 GitHub 자동 배포와 Preview/운영 분리를 설정한다. 이 저장소는 현재 CI 파이프라인을 새로 설치하거나 원격 자동 배포를 활성화하지 않는다. 계정 승인과 비밀 입력을 생략하는 완전 무인 최초 구축으로 소개하지 않는다.

## 결과 검토

### 사용 제한

설정 파일 생성, 로컬 테스트와 클라우드의 실제 적용은 다르다. 이 PC에는 Docker/Render/Railway/Vercel CLI가 없고 계정과 비밀도 사용하지 않았으므로 컨테이너와 원격 구축은 미검증이다. YAML/JSON 로컬 구조와 경로를 검사해도 호스팅 제공자의 원격 Blueprint/schema 승인이나 배포 성공을 보장하지 않는다.

기존 운영 쿠키의 중앙 강제 폐기 저장소와 공유 rate limit은 없으며 최대 10분 만료와 backend JWT 검증을 사용한다. 운영 공개 전 호스팅의 공유 제한과 비밀 관리 정책을 확정한다. 실제 SaaS/Auth/JWKS/TLS, 원격 migration과 배포, Jira/Confluence, Salesforce, NAVER WORKS 및 업무 CLI의 미완료 항목은 별도다. 프롬프트 5 원문의 실제 토큰 입력 기능은 이후 사용자 결정으로 제외된 것이며 완료된 OAuth 기능으로 취급하지 않는다.

### 앞으로 추진

현재 소스와 호스팅 설정을 검토한 뒤 사용자가 서비스를 선택하고 계정과 비밀을 준비한다. 첫 Preview에서 8단계 수락 검사를 완료하면 운영 배포와 반복 자동화를 진행한다. 실패 시 기존 소스/이미지 버전과 검증된 DB 백업으로 복원하며 migration을 자동 역적용하지 않는다. 실제 배포 URL과 검증 기록을 확보했을 때만 라이브 완료로 표시한다.

문서와 공식 자료 확인일: 2026-11-18. 더 자세한 기존 구조와 복원 안내는 [DEPLOYMENT.md](DEPLOYMENT.md), 이번 로컬 결과는 [Step6 기록](docs/step6/ACCEPTANCE.md)을 따른다.
