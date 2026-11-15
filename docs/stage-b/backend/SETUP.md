# Backend setup / integration handoff

기존 4개 POST 요청과 ScanResponse/PlanResponse 및 오류 모델은 유지한다. [openapi.json](openapi.json)과 `bfinal-wire.txt`가 이를 확인한다. 기존 strict JWT PM/DEV/ADMIN, 소유권, 역할 범위, lease 만료 차단을 사용한다. root README/STATE/env/ignore나 frontend는 이 backend 작업에서 수정하지 않았다.

## 설치·기본 mock

일반 환경에서는 root에서:

```bash
python3 -m venv backend/.venv
backend/.venv/bin/python -m pip install -r backend/requirements.lock
cd backend
npm ci --ignore-scripts --no-audit --no-fund
# 새 local 디렉터리에서 최초 1회만 init. 기존 데이터가 있으면 생략한다.
.venv/bin/python -m app.cli --local-dir .data init
.venv/bin/python -m app.cli --local-dir .data serve --port 8000
```

이번 호스트의 기존 venv/의존성을 그대로 사용했고 추가 전역 설치는 없었다. ensurepip 없는 호스트는 기존 Step1 문서의 `pip --python backend/.venv/bin/python ... -r backend/requirements.lock` 방식을 사용한다. 새 직접 의존성 httpx/cryptography/pydantic은 이미 lock에 정확한 버전으로 설치되어 있어 재설치하지 않았다.

app.api가 **IntegratedStore**를 사용한다. 기존 Store는 core/dev DB 경로로 남겼으며 별도로 직접 구성한 Store를 live adapter로 부르지 않는다. Mock registry는 기존 sandbox read와 durable apply를 사용하고, 등록된 external workspace에 target/key가 없으면 setup 오류로 거부한다. DB fixture로 조용히 대체하지 않는다.

## 계획 모드와 사용자 명령

- 명시적 local Mock 기본은 `rule`. external provisioning은 planner_mode(rule 또는 anthropic)를 필수로 갖는다. 서버 `OPTIMESH_PLANNER_MODE`로 override할 수 있다. 알 수 없는 모드/LLM 장애를 rules로 조용히 바꾸지 않는다.
- 현재 범위의 명령은 `fix`, `fix all`, `fix all issues`, `fix sandbox`, `Remediate sandbox issues`, `전체 문제 해결`, `전체 수정`, 또는 **`fix ids: pr-1,table-1`** 형식이다. external ID도 scan/plan의 정확한 ID를 사용한다(예: `fix ids: github:pr:1`). 미인식 명령·미지/중복 ID는 409 unsupported_planning_instruction이다. 임의 자연어를 ‘모든 이슈 해결’로 해석하지 않는다.
- scan은 deterministic rule evidence만 사용한다. LLM mode는 plan에서만 작동한다. 모델은 요청된 집합을 변경할 수 없고 독립적인 기존 metadata action의 순서만 선택할 수 있다. 의존성이 있는 계획은 지원하지 않는다.
- Anthropic에 보내는 것은 issue_1 등의 별칭과 enum/bool/people 유무로 마스킹한 before/after, 정해진 intent뿐이다. raw prompt·resource UUID·repo URL·사람 이름/email·PR/page 내용·토큰은 보내지 않는다. 응답은 strict JSON-schema/semantic 검증 후 canonical 서버 Diff로 대체한다.
- approve/restart에서는 저장된 원본 계획과 FrozenPlanner만 사용하며 model을 다시 호출하지 않는다.
- wire에 planner_mode 필드를 추가하지 않았다. 프런트엔드의 모드 표시는 **신뢰된 서버/session 설정**과 맞춰야 한다. 기본 demo는 `Sandbox / 규칙 기반 / 실제 SaaS 미연결`이고, 외부 LLM 성공이나 live SaaS 연결을 현재 demo로 표시하면 안 된다.

## 연결 설정: trusted operator only

실제 credential은 없으며 아래는 실행하지 않은 외부 설정 절차다. token/DSN을 CLI 인자나 채팅에 넣지 않는다. 별도 secret manager/0600 private ephemeral 파일로 제공한다. 앱이 DB에 저장하는 연결 설정·token은 server Fernet key로 암호화하여 **workspaces.encrypted_token**에만 보관한다. envelope는 workspace/owner와 결합한다. 입력 secret 파일·server key의 저장소 보안/rotation은 운영자 책임이며 KMS/자동 rotation은 미구현이다. 앱은 입력 credential 파일을 복사하거나 지우지 않는다.

```bash
# backend cwd; private directory를 먼저 준비한다. keygen은 기존 파일을 덮어쓰지 않는다.
.venv/bin/python -m app.connection_setup keygen --out /PRIVATE/PATH/connection.key
export OPTIMESH_CONNECTION_KEY_FILE=/PRIVATE/PATH/connection.key
# 서버 전용 private JSON을 준비한 뒤 NEW workspace UUID/실제 owner UUID로 provision한다.
.venv/bin/python -m app.connection_setup provision \
  --local-database /PRIVATE/PATH/dev.sqlite \
  --workspace-id NEW_WORKSPACE_UUID --owner-id OWNER_UUID \
  --config-file /PRIVATE/PATH/connection.json
```

production에서는 `--local-database` 대신 기존 `OPTIMESH_DATABASE_URL` 보안 환경을 사용한다. 기존 Stage A의 PostgreSQL TLS/역할/auth.users 및 schema 준비가 먼저 필요하다. 앱/utility는 원격 migration을 실행하지 않는다. provisioning은 새로운 workspace만 INSERT하며 기존 데이터/connection을 덮어쓰지 않는다. mock workspace를 external로 변환하지 않는다. 이 utility 자체는 SaaS API를 호출하지 않는다.

서버 JSON의 정확한 필드(아래 token은 placeholder):

```json
{"kind":"github","token":"<APPLICATION_GITHUB_TOKEN>","owner":"CONFIGURED_OWNER","repo":"CONFIGURED_REPO","stale_days":30,"planner_mode":"rule","allow_writes":false}
```

Notion은 공통 kind/token/planner_mode/allow_writes에 data_source_id(UUID), property_id(확인된 people property ID), owner_user_id(허용 person UUID)를 사용한다. Supabase는 project_ref(20자리 lowercase/digit), schema, tables(1..100개의 ordinary table 이름)를 사용한다. public 또는 지정된 application schema만 허용하며 pg_*, auth/storage 등 system schema는 거부한다. 임의 base_url/credential_path/SQL/extra 필드는 없다. GitHub는 github.com SaaS REST만, Notion은 data source API만 지원한다. 각 workspace에는 연결 하나만 등록한다.

처음에는 allow_writes=false로 두고 target/권한과 [제한](CAPABILITIES.md)을 검토해야 한다. true로 설정해 새 connection을 provisioning한 경우에도 사용자의 부분 승인이 있어야 실행된다. 현재 utility에는 기존 connection 변경/rotation 기능이 없어 기존 workspace를 갱신하지 않는다. 연결 ciphertext가 변경되면 pending plan의 binding이 맞지 않아 거부한다.

## LLM opt-in

`backend/.env.example`은 placeholder이며 자동 로드하지 않는다. 애플리케이션 전용 provider key를 별도 안전한 파일로 주입한다. agent/Codex/Hermes/provider 설정의 key를 재사용하거나 복사하지 않는다.

```bash
export OPTIMESH_PLANNER_MODE=anthropic
export OPTIMESH_LLM_PROVIDER=anthropic
export OPTIMESH_LLM_METADATA_OPT_IN=true
export OPTIMESH_LLM_MODEL=CONFIGURED_MODEL_ID
export OPTIMESH_LLM_BASE_URL=https://api.anthropic.com
export OPTIMESH_LLM_KEY_FILE=/PRIVATE/PATH/application-anthropic.key
```

opt-in이 없으면 key 파일을 읽기 전에 거부한다. provider/model/base/key가 잘못되거나 provider timeout/auth/rate-limit/잘못된 output이면 명시적으로 실패하며 fallback하지 않는다. 현재 official Anthropic endpoint만 허용하며 arbitrary gateway/다른 provider는 지원하지 않는다. 실제 model call은 수행하지 않았다. 구현은 제한된 metadata selector/sequence 경로이며 LLM의 일반 자연어 분석·진단 정확도를 검증한 것이 아니다.

## 실제 외부 준비물 — 비밀 아닌 식별 정보부터

| 연결 | 필요한 비밀 아닌 값·대상 | 안전한 secret 주입 / 권한 |
| --- | --- | --- |
| 애플리케이션 DB/auth | Supabase project ref/DB host, issuer/JWKS origin, owner user UUID, role 설정 | Stage A DSN/CA/SET ROLE 권한, auth.users/app_metadata 준비. live TLS/JWKS는 아직 미검증 |
| GitHub | owner/repo, stale_days, 새 workspace/owner UUID | 지정 repo의 Pull requests read/write application token, secret JSON 입력 |
| Notion | 공유된 data_source UUID, people property ID, 허용 person UUID | 연결의 read/update content 및 해당 user 조회 권한. 실제 page/user 접근 확인 필요 |
| Supabase RLS | Management project_ref, application schema와 정확한 ordinary table 목록 | 별도 Management token의 metadata query/DDL 권한. service-role Data API key와 혼동하지 않음 |
| LLM | Anthropic provider 선택, 사용할 model ID, 명시적 metadata-sharing 동의 | 애플리케이션 전용 key 파일. 실제 모델 가용성·가격·응답 품질은 미검증 |

어느 실제 target/credential도 발견하거나 연결하지 않았다. 사용자에게 비밀을 채팅에 붙여넣도록 요청하지 않는다. 부모가 대상 환경과 권한을 확인한 뒤 독립 QA 및 별도 live 단계로 진행한다.

## 검증 명령

```bash
cd backend
# 새 label 사용. 이전 증거와 b18의 빈 파일은 덮어쓰지 않는다.
.venv/bin/python scripts/stage_b_verify.py review-new-label
```

검증은 default Mock/HTTP double/loopback/PGlite만 사용한다. 각 component의 raw stdout/stderr/RC를 새 evidence에 보관하고 하나라도 실패하면 전체가 실패한다. recorder는 120초 제한과 자신이 만든 새 process group만 종료하는 cleanup을 갖고, HTTP/SQL helper도 자기 server/child를 finally로 정리한다. 루트/프런트엔드 전체 hash는 검사하지 않는다. 테스트 후 UI/browser acceptance는 부모/프런트엔드 소유다.
