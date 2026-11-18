# 프롬프트 6 배포 구성과 로컬 검증

확인일: 2026-11-18 KST. 실제 배포가 아닌 구성 파일과 운영 절차의 구현 기록이다.

## 문제 정의

프롬프트 6의 배포 패키징을 기존 프롬프트 5와 대조했다. 운영용 Dockerfile, 고정 의존성, production Uvicorn 진입점, Vercel 설정과 인증된 BFF 프록시가 이미 있었다. 이를 중복 생성하거나 기존 로그인과 토큰 보관 경로를 우회하지 않고 부족한 호스팅 설정과 운영 설명을 추가한다.

| 요청 | 대조 결과 | 이번 처리 |
|---|---|---|
| Gunicorn/Uvicorn production 설정 | 기존 `app.production`과 Uvicorn 존재 | 기본 worker 1개와 정상 종료 대기 30초를 환경변수로 제어. Uvicorn 기본 프로세스 관리자 재사용 |
| Render/Railway 설정 | 가이드만 있고 호스팅 선언 파일 없음 | 루트 `render.yaml`, `backend/railway.json` 추가 |
| FRONTEND_URL CORS | 서버 BFF 구조에서는 CORS 불필요 | 환경변수가 있을 때만 정확한 HTTPS Origin에 제한된 CORSMiddleware 적용 |
| vercel.json | 프롬프트 5에서 구현과 빌드 확인 | 그대로 재사용, 변경 없음 |
| API 프록시 또는 NEXT_PUBLIC_API_URL | 인증/CSRF/스키마 검사 BFF와 서버용 OPTIMESH_BACKEND_URL 존재 | 기존 서버 프록시 선택. 공개 백엔드 환경변수나 wildcard rewrite 추가 안 함 |
| DEVOPS.md | DEPLOYMENT.md에 구조와 운영자 등록 절차 존재 | 최초 구축 순서와 변수 매핑 문서 추가, 기존 상세 절차는 링크로 재사용 |
| 실제 토큰 연결 완료라는 전제 | 사용자가 서버 사전 등록만 사용하도록 결정했으며 실제 SaaS는 미검증 | 기존 결정 유지. OAuth, 브라우저 비밀 입력과 새 연결 API 추가 없음 |

## 문제 해결

`FRONTEND_URL`은 하나의 HTTPS Origin만 허용하며 생략하면 CORS가 꺼진다. wildcard, HTTP, 사용자정보, 여러 URL, 경로, 쿼리/fragment와 잘못된 port를 거부한다. 사전 요청의 허용 메서드는 기존 업무용 POST, 추가 허용 헤더는 Authorization/Content-Type이며 cross-origin cookie는 허용하지 않는다. 인증과 서버의 역할/소유권 검사는 그대로 수행한다.

기존 Uvicorn 운영 진입점에 `WEB_CONCURRENCY`와 `OPTIMESH_GRACEFUL_TIMEOUT`을 추가하고 양수 검증을 수행한다. 기본값은 운용 설정일 뿐 측정된 처리량 보장이 아니다. 잘못된 CORS 설정은 리스너를 열기 전에 거부한다. reload와 접근 로그, proxy header 신뢰는 켜지 않고 서버 식별 헤더도 끈다. 비밀 임시 파일의 사용자 전용 권한과 안정적인 암호화 키 보존은 유지한다. 새 의존성이나 Gunicorn은 필요하지 않아 추가하지 않았다.

Render는 기본 탐색 위치에 맞춰 루트 Blueprint에서 backend Dockerfile/context와 secret 입력을 지정한다. Railway는 서비스 root `/backend`와 config path `/backend/railway.json`을 별도로 설정하도록 안내한다. DB 자동 migration이나 공개 배포 API 호출을 추가하지 않았다. 최초 검증 전 Render 자동 배포는 off이며, 반복 자동화는 가이드의 검증 완료 단계에서 활성화한다. 계정과 비밀 입력까지 끝난 완전 무인 배포로 소개하지 않는다.

## 결과 검토

새로운 검사 4개는 실제 FastAPI TestClient, CORS 사전 요청과 인증 거절, 잘못된 Origin 설정, production 옵션 전달과 실패 처리, 호스팅 파일의 로컬 YAML/JSON과 실제 경로/secret 선언을 검증한다. 기존 production 2개를 포함한 집중 6개는 통과했다. worker 옵션은 Uvicorn 실행을 대역으로 대체해 확인했으므로 실제 다중 프로세스 부하 검증과 구분한다.

| 실제 실행 | 결과 |
|---|---|
| 집중 검사 | 새 배포 검사 4개와 기존 production 2개, 모두 통과 |
| 전체 Backend | 461 passed, 13 warnings, 실패와 건너뜀 없음. 91.67초 |
| 격리 PGlite SQL | 14 checks 통과, 실제 Supabase 미적용 |
| 계약 대조 | 기존 OpenAPI schema/path 검사가 전체 회귀에 포함되어 통과 |
| 파일 검사 | YAML/JSON 구조, 실제 Docker 경로와 secret 입력 선언 통과. 원격 provider schema 검증은 미실행 |

집중 6개는 전체 461개에 포함되며 중복 실행을 고유 테스트 수에 더하지 않는다. 경고 13개는 기존 LangSmith deprecation이다. 원본 `CONTRACTS.json`, migration, 프런트 코드와 `frontend/vercel.json`은 변경하지 않았다. Backend API에는 CORS 구성 호출만 추가했으며 기존 4개 업무 route와 요청/응답 schema는 유지한다.

### 사용 제한

Docker와 Render/Railway/Vercel CLI가 없고 계정, 비밀과 배포 도메인을 사용하지 않았다. 컨테이너 빌드/실행과 원격 Blueprint/schema 검증, 실제 호스팅, Supabase migration/Auth/JWKS/TLS, 실제 SaaS 스캔은 미검증이다. YAML/JSON과 경로 검사는 클라우드의 배포 성공 증거가 아니다. `openapi.json` health check는 프로세스 응답이며 DB나 SaaS 상태를 검증하지 않는다.

이번 작업은 UI 변경이 없어 프롬프트 5의 화면 검사를 반복하지 않았다. WSL과 Hermes는 사용하지 않았다. 기존 운영 쿠키의 중앙 폐기 저장소와 공유 rate limit, roadmap 연동과 업무 CLI 등 과거 한계도 유지한다.

### 앞으로 추진

사용자가 Backend 호스팅 하나를 선택하고 계정/비밀을 마련하면 [DEVOPS.md](../../DEVOPS.md) 순서로 첫 Preview를 구축한다. 기존 SQL과 권한을 검토 적용하고 인증/소유권 격리, 실제 읽기 스캔과 쓰기 거부, 비밀 비노출과 복원을 해당 HTTPS 배포에서 확인한다. 이 기준과 실제 배포 URL을 확보한 후 운영 공개와 반복 자동 배포를 완료로 기록한다.

공식 자료 확인일: 2026-11-18. [Render Blueprint](https://render.com/docs/blueprint-spec), [Railway config](https://docs.railway.com/config-as-code/reference), [Railway monorepo](https://docs.railway.com/deployments/monorepo), [Uvicorn](https://uvicorn.dev/deployment/).
