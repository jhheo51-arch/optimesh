# OptiMesh 배포 준비 안내

최초 계정 구축과 서비스별 설정 순서는 [DEVOPS.md](DEVOPS.md)를 따릅니다. 프롬프트 6에서 Render/Railway 선언 파일과 선택적 `FRONTEND_URL` CORS, 운영 프로세스 옵션을 추가했으며 기존 BFF와 Vercel 설정은 재사용합니다. 아래는 프롬프트 5에서 정리한 구조, 연결 등록과 복원 상세 설명입니다. 실제 배포 수락은 아직 없습니다.

## 문제 정의

대상은 포트폴리오 방문자와 서버에 연결을 등록한 운영자다. 방문자는 키 없이 모의 데모를 체험하고, 운영자는 인증과 소유권 검사를 거쳐 등록된 SaaS를 진단한다. 이 문서는 배포 준비와 사람의 설정 절차이며 실제 배포 완료 보고가 아니다.

## 문제 해결

### 구성과 기존 계약

| 위치 | 역할 |
|---|---|
| `/` | 다크 모드 랜딩과 가정 입력 ROI 시뮬레이터 |
| `/dashboard?demo=1` | 브라우저 메모리만 쓰는 공개 모의 데모, 토큰과 업무 API 호출 없음 |
| `/dashboard` | 실제 인증을 사용하는 기존 워크벤치 |
| Next.js `/api/session` | Supabase Auth 로그인과 암호화 세션 쿠키 |
| Next.js `/api/business/[action]` | 고정 4개 업무 API만 전달하는 서버 중계 계층 |
| FastAPI | 기존 JWT, 소유권, 역할, 어댑터, 계획과 감사 저장 |
| Supabase PostgreSQL | 운영 DB와 Supabase Auth. 로컬 SQLite는 운영 대체재가 아님 |

프롬프트 5 대조 후 사용자가 **기존 계약 유지, 서버에 미리 설정한 연결만 사용**을 선택했다. 새 연결 API, `mock_mode` 입력 필드, 브라우저 PAT/Service Key 수집, OAuth는 추가하지 않았다. 서버 DB의 workspace 종류와 암호화 설정으로 Mock과 실제 어댑터가 구분된다. 기존 4개 POST와 원본 DDL은 유지한다.

프록시는 기존 BFF를 사용한다. Vercel의 외부 URL rewrite로 `/api` 전체를 넘기면 세션, 출처, 요청 형식 검사를 우회할 수 있으므로 그러한 rewrite는 추가하지 않는다. 브라우저는 같은 Origin의 Next.js API만 호출하고 Next.js 서버가 `OPTIMESH_BACKEND_URL`로 인증된 요청만 보낸다. CORS 허용을 넓힐 필요가 없다.

### 환경변수

프로젝트의 `.env.example`이 전체 이름과 자리표시자를 제공한다. 자동으로 읽지 않으므로 클라우드 설정에 서비스별로 등록한다. 아래 비밀은 Git, 이미지 빌드 인자, 로그, 브라우저, `NEXT_PUBLIC_*` 변수에 넣지 않는다.

| 환경 | 필수 설정 |
|---|---|
| Backend | `OPTIMESH_AUTH_MODE=supabase`, TLS `OPTIMESH_DATABASE_URL`, `OPTIMESH_DB_SSLROOTCERT=system`, `OPTIMESH_JWT_ISSUER`, `OPTIMESH_JWT_AUDIENCE=authenticated`, `OPTIMESH_JWKS_URL` |
| Backend 연결 키 | `OPTIMESH_CONNECTION_KEY_FILE` 또는 Docker 진입점의 `OPTIMESH_CONNECTION_KEY` 중 하나. 재배포에도 동일한 Fernet 키를 보존 |
| Backend 정책 | `OPTIMESH_PLANNER_MODE=rule`, 필요한 경우 기존 `OPTIMESH_ROLE_SCOPES`. 역할은 서버가 관리 |
| Frontend | 정확한 HTTPS `OPTIMESH_APP_ORIGIN`, HTTPS `OPTIMESH_BACKEND_URL`, Auth 프로젝트의 `OPTIMESH_SUPABASE_URL`, `OPTIMESH_SUPABASE_PUBLISHABLE_KEY` |
| Frontend 세션 | `OPTIMESH_SESSION_KEY`: 무작위 32바이트를 64자리 16진수로 인코딩한 안정적인 서버 비밀 |
| Frontend 연결 목록 | `OPTIMESH_REGISTERED_CONNECTIONS`: 아래 형식의 공개 메타데이터 JSON, 비밀 없음 |
| 공개 운영 설정 | `OPTIMESH_LOCAL_DEMO=0`, `OPTIMESH_ALLOW_LOCAL_PRODUCTION_BUILD=0`, `OPTIMESH_LOCAL_DATA_DIR` 미설정 |
| 호스팅 | Backend `PORT`는 호스팅 값 사용. 기본값 8000 |

선택적 LLM 변수는 `.env.example`에 있지만 이번 배포에서 동의 옵션은 false, planner는 rule로 유지한다. 실제 SaaS 계정 토큰은 프런트 환경변수가 아니라 암호화된 DB 연결 설정에 들어간다. 서비스 키와 애플리케이션 인증용 publishable key는 서로 다르다.

### 배포 전 준비

1. Supabase 테스트 프로젝트와 운영 프로젝트를 구분한다. 기존 `supabase/migrations/001_init_optimesh.sql` 다음 `supabase/migrations/002_stage_a_durable_internals.sql`을 순서대로 검토 적용한다. 기존 프로젝트에 무조건 재적용하지 않는다. 앱 시작 시 원격 DDL은 자동 실행하지 않는다.
2. DB 로그인에 기존 코드가 사용하는 `SET LOCAL ROLE service_role` 권한을 마련한다. TLS 서버 인증서를 검증하고 사용자별 격리를 테스트한다. TLS 검증을 끄지 않는다.
3. Supabase Auth에 운영자를 만들고, 신뢰된 관리 경로에서 `app_metadata.optimesh_role`을 PM/DEV/ADMIN 중 필요한 값으로 지정한다. 브라우저의 `user_metadata`나 역할 입력값은 권한이 아니다. 비대칭 JWT와 HTTPS issuer/JWKS를 구성한다.
4. 안정적인 연결 암호화 키와 세션 암호화 키를 비밀관리 시스템에 생성 보관한다. 재시작마다 새 연결 키를 만들면 기존 암호문을 읽을 수 없다. 비밀의 실제 값을 출력하는 명령은 이 안내에 포함하지 않는다.

### 운영자의 실제 연결 등록

신뢰할 수 있는 관리자 컴퓨터나 운영 터미널에서만 기존 `python -m app.connection_setup`을 사용한다. 키 파일은 `keygen`으로 생성할 수 있으며, 새 Windows 파일에는 사용자 전용 ACL, Unix 파일에는 `0600`이 적용된다. 기존 파일은 덮어쓰지 않는다. 클라우드에 env 키를 쓰면 로컬 운영자 CLI에는 **같은 키의 비공개 파일**을 설정한다. Docker가 만든 임시 경로를 다른 컴퓨터에서 사용하지 않는다.

아래 JSON은 형식 예시이며 실제 토큰을 담은 파일은 비공개 경로에 만들고 사용 후 조직의 비밀 관리 절차를 따른다. `allow_writes`는 false로 시작한다. GitHub fine-grained PAT는 대상 저장소와 필요한 읽기 권한만 부여한다.

```json
{
  "kind": "github",
  "token": "PRIVATE_PAT_FROM_SECRET_MANAGER",
  "owner": "TARGET_OWNER",
  "repo": "TARGET_REPOSITORY",
  "stale_days": 30,
  "planner_mode": "rule",
  "allow_writes": false
}
```

`stale_days: 30`은 설정 형식 예시이며 조직의 확정된 정책으로 교체한다. 사용자와 workspace UUID도 실제 등록 대상으로 교체한다. 각 연결은 새 workspace에만 등록하며 기존 계획의 연결을 바꿔치기하지 않는다.

```text
# backend 폴더, 인증된 운영 환경변수 설정 후 실행
python -m app.connection_setup provision --workspace-id <NEW_WORKSPACE_UUID> --owner-id <AUTH_USER_UUID> --config-file <PRIVATE_CONFIG_PATH>
```

Supabase RLS 어댑터의 config는 `kind`, `token`, `project_ref`, `schema`, `tables`, `planner_mode`, `allow_writes`다. `token`은 **Management API PAT**이며 프로젝트 URL의 Service Key가 아니다. 접근을 특정 프로젝트와 필요한 조회 권한으로 제한한다. 테이블 목록은 명시적으로 지정하고 접근 거부나 불완전한 조회를 정상 결과로 처리하지 않는다. `allow_writes=false`는 모든 외부 변경을 거부하지만 진단을 위한 공식 SQL API의 HTTP POST까지 GET으로 바꾸는 뜻은 아니다.

Frontend의 `OPTIMESH_REGISTERED_CONNECTIONS`에는 다음 메타데이터만 등록한다. 이름과 UUID는 운영자가 설정한 값이며 목록 자체가 권한을 부여하지 않는다. 서버는 로그인한 소유자에 해당하는 항목만 브라우저에 반환하고 FastAPI는 다시 소유권을 검사한다.

```json
[{"owner_id":"AUTH_USER_UUID","workspace_id":"NEW_WORKSPACE_UUID","provider":"github","label":"검토할 저장소"}]
```

로그인 후 Connect Real SaaS에서 연결을 선택하고 읽기 스캔을 실행한다. 목록 표시만으로 실제 접근 성공을 주장하지 않는다. 별도 SaaS OAuth나 토큰 입력창은 없다. GitHub 브랜치 삭제와 복원 차단은 유지한다. 새 경로의 연결을 실제로 등록하기 전에는 UI가 등록 항목 없음으로 표시된다.

### Railway 또는 Render Backend

저장소의 서비스 루트와 Docker 빌드 문맥을 **backend**로 지정한다. Dockerfile은 app과 고정 requirements만 포함하며 DB, 키, 테스트 fixture와 `.env`를 복사하지 않는다. 사용자 10001로 실행하고 `python -m app.production`이 `0.0.0.0:$PORT`를 사용한다. 로컬 인증으로는 기동을 거부하며 접근 로그와 proxy header 신뢰를 기본으로 끈다.

```text
# Docker가 설치된 환경에서, backend 폴더에서 실행할 명령 예시
docker build -t optimesh-backend:step5 .
```

Railway는 GitHub 저장소로 새 서비스를 만들고 root directory를 backend로 지정한다. Render는 Docker Web Service와 같은 root directory를 사용한다. 각 서비스의 Secret 설정에 Backend 변수를 넣고 HTTPS 도메인을 확보한다. 직접 자동 배포 버튼이나 API 호출을 실행한 것은 아니다.

Health check 경로는 `/openapi.json`이다. 이는 프로세스가 요청을 받는다는 검사이며 DB, JWT, 외부 SaaS 건강 검사를 대신하지 않는다. 배포 승인 전 소유자 인증 요청과 실제 읽기 스캔을 따로 확인한다. 부하에 맞는 워커 수와 DB 연결 수는 별도 측정한다.

### Vercel Frontend

GitHub 저장소를 가져오고 Root Directory를 **frontend**, Framework를 Next.js로 설정한다. `frontend/vercel.json`을 사용한다. Node 24 환경을 선택하고 Frontend 변수만 해당 서비스의 비밀 설정에 등록한다. 운영과 Preview의 Origin과 비밀을 분리하며 운영 쿠키를 임의 Preview 도메인에 재사용하지 않는다.

먼저 Preview에서 `/`, `/dashboard?demo=1`, `/dashboard`를 확인한다. 공개 Sandbox는 서버 연결이 미설정이어도 동작한다. 운영 워크벤치는 설정 부족 시 인증 없는 fallback을 제공하지 않는다. backend 공개 URL을 `OPTIMESH_BACKEND_URL`로 설정하고 Frontend의 정확한 최종 HTTPS URL을 `OPTIMESH_APP_ORIGIN`으로 설정한다.

운영 세션은 AES-256-GCM으로 암호화한 HttpOnly, Secure, SameSite=Strict 쿠키다. 암호화에 앱 Origin을 결합하고 최대 10분 후 다시 로그인한다. Vercel 인스턴스 메모리에 의존하지 않으며 Supabase refresh token은 저장하지 않는다. 쿠키가 변조되거나 키가 바뀌면 인증을 거부한다. SaaS PAT는 쿠키에 포함되지 않는다.

### 배포 전 검증과 복원

1. 백엔드 회귀, 프런트 테스트, 타입 검사, production build와 SQL 검사를 통과시킨다.
2. 실제 HTTPS 환경에서 로그인, 쿠키 플래그, 소유자별 연결 목록, 타인 workspace 거부, 읽기 전용 스캔과 쓰기 거부를 확인한다. 브라우저 응답, 빌드 번들과 로그에 SaaS 비밀이 없는지 확인한다.
3. 공개 Sandbox를 서로 다른 탭과 기기에서 실행해 모의 상태가 섞이지 않는지 확인한다. 모의 데모는 백엔드 보안 검증의 증거로 세지 않는다.
4. 연결 키, DB와 소스 버전을 별도로 백업한다. DB는 살아 있는 파일 복사가 아니라 저장소의 일관된 스냅샷 절차를 사용한다. Hermes WSL DB를 가져오지 않는다.
5. 실패하면 호스팅의 직전 소스/이미지 버전으로 복원한다. DB migration은 자동 역적용하지 않는다. 연결 암호화 키는 보존하고, 세션 키 변경은 모든 기존 쿠키를 무효화한다.

## 결과 검토

### 사용 제한

Docker 이미지 빌드/실행, Railway/Render/Vercel 배포, 실제 Supabase DB migration과 SaaS 계정 연결은 이번 로컬 구현만으로 완료되지 않는다. 실제 확인 결과는 Step5 수락 기록을 따른다. `backend/requirements.txt`는 `requirements.lock`을 참조하므로 버전 목록이 둘로 갈라지지 않는다.

암호화 쿠키는 로그아웃 시 브라우저에서 지우지만 유출된 사본을 즉시 중앙에서 폐기하는 저장소는 없다. 최대 10분과 원래 JWT 만료를 넘길 수 없으며 FastAPI는 요청마다 JWT를 검증한다. 관리자가 세션 키를 교체하면 전체 쿠키가 무효화된다. 중앙 강제 로그아웃이 필요한 운영 환경에는 별도 공유 세션 저장소가 필요하다. 로그인 제한은 인스턴스 메모리이므로 공개 운영 전 호스팅의 공유 rate limit과 요청/로그 보관 정책도 설정한다.

실제 SaaS 연결, 원격 TLS, 운영 다중 세션과 외부 LLM 수락은 여전히 별도다. 랜딩의 ROI는 사용자 가정의 연간 시간과 비용 환산이며 실사용 고객 성과나 순 ROI가 아니다. 신규 Jira/Confluence, Salesforce, NAVER WORKS, 업무 CLI는 이 단계에 자동 포함하지 않는다.

### 앞으로 추진

로컬 검증 후 사용자가 계정, 대상 프로젝트, 비밀과 배포 도메인을 설정한다. Preview에서 실제 읽기 전용 수락을 마친 뒤 운영 공개를 결정한다. 최종 완료 기준은 HTTPS 운영 인증, 소유권 격리, 비밀 비노출, 실제 스캔, 실패와 복원 흐름을 해당 배포 환경에서 통과하는 것이다. 새 쓰기 권한은 별도 범위 승인과 검증 후에만 허용한다.

공식 자료 확인일: 2026-11-18.

- [Supabase Management API](https://supabase.com/docs/reference/api/introduction)
- [Supabase PAT 권한](https://supabase.com/docs/guides/platform/personal-access-tokens)
- [Vercel 설정](https://vercel.com/docs/project-configuration/vercel-json)
- [Vercel rewrite](https://vercel.com/docs/routing/rewrites)
- [Render FastAPI](https://render.com/docs/deploy-fastapi)
- [Railway health checks](https://docs.railway.com/deployments/healthchecks)
