# Step 2 로컬 실행과 검증

기존 `backend/.venv`와 project-local node_modules만 사용한다. 설치/업그레이드 명령이 아니며 새 dependency가 필요하지 않았다. 모든 명령은 아래 cwd에서 실행한다.

```bash
cd /home/jhheo51/projects/optimesh/backend
```

## SaaS token 없이 자동 HTTP smoke

```bash
.venv/bin/python scripts/stage_a_http_e2e.py
```

실제 loopback uvicorn을 자식 프로세스로 시작하고 temp SQLite/서명된 local identity를 만든다. 부분 승인→프로세스 재시작→중복 요청→rollback 및 전체 55→100→55와 거절 요청을 검증한다. 자신이 띄운 서버와 임시 디렉터리를 정리하며 token을 출력하지 않는다. Step 2 실제 성공 로그는 `../docs/step2/evidence/s24-final-http.txt`이다. 대화에서 live SaaS를 사용하라는 명령은 아니다.

## 수동 로컬 서버

새 디렉터리 이름을 사용한다. init은 기존 key/DB를 덮어쓰지 않는다. 생성 파일은 ignored evidence 아래에만 둔다.

```bash
.venv/bin/python -m app.cli --local-dir ../docs/step2/evidence/manual-demo init
OPTIMESH_PLANNER_MODE=rule .venv/bin/python -m app.cli --local-dir ../docs/step2/evidence/manual-demo serve --port 8000
```

서버는 `127.0.0.1:8000`에 bind한다. `identities.json`의 workspace_id와 `admin.jwt`를 로컬 클라이언트에서 읽어 Bearer header에 넣는다. 파일 내용을 채팅/로그/명령 인자로 출력하지 않는다. JWT 기본 유효기간은 1시간이다. 익명 scan도 거절된다. 새 business CLI 명령을 추가하지 않았으며 기존 init/serve를 재사용한다.

네 요청은 순서대로 아래와 같다. body 예시는 placeholder이며 `Content-Type: application/json`, `Authorization: Bearer <local-file-token>`이 필요하다.

| POST 경로 | JSON body | 확인 |
| --- | --- | --- |
| `/api/v1/scan` | `{"workspace_id":"<local-workspace-uuid>"}` | 55, 5개 실제 mock 문제 |
| `/api/v1/plan` | `{"workspace_id":"<same-uuid>","user_prompt":"fix all"}` | PENDING, 쓰기/audit 없음 |
| `/api/v1/plan/<returned-plan-id>/approve` | `{"approved_item_ids":["pr-1"],"actor_role":"ADMIN"}` | 선택 실행 후 score60; 전체 plan ID 선택 시100 |
| `/api/v1/plan/<returned-plan-id>/rollback` | `{"actor_role":"ADMIN"}` | ROLLED_BACK, scan55 |

OpenAPI는 `/openapi.json`, interactive docs는 `/docs`이다. 네 POST는 app.api.routes에 있고 `from app.api import create_app`도 유지된다. 재시작은 동일 local-dir로 serve하면 되며 init을 다시 실행하지 않는다. 서버 종료는 자신이 실행한 터미널에서 Ctrl-C로 한다.

## 제한된 재검증 / 새 evidence

```bash
.venv/bin/python scripts/step2_verify.py YOUR_NEW_UNIQUE_LABEL
```

명령을 실행하면 새 `docs/step2/evidence/<label>-*.txt`와 summary를 만들며 같은 label 덮어쓰기를 거절한다. focused, 기존 regression, SQL14, 실제 HTTP를 각각 실행하고 개별 RC를 보존한다. 개별 테스트 명령과 현재 결과는 REPORT.md를 따른다. `step2_record.py <새-label> <정확한 명령...>`으로 한 component만 실행할 수도 있다. 각 child process group 제한은 180초이고 timeout 시 자신의 그룹만 종료한다. global 환경, 다른 agent, daemon을 건드리지 않는다.

보호 목록이 있는 현재 생산자 작업 트리에서는 다음으로 사전 hash 818개와 evidence ignore를 확인한다.

```bash
.venv/bin/python scripts/step2_record.py YOUR_NEW_INTEGRITY_LABEL .venv/bin/python scripts/step2_integrity.py
```

`protected-before.json`은 사전에 생성한 로컬 evidence다. 공유 root를 부모가 이후 변경했다면 그 변경은 별도로 reconcile해야 하며 script가 과거 hash를 새 값으로 바꾸지는 않는다. 최종 생산자 manifest는 `../docs/step2/evidence/manifest-final.json`에 있다. ignored evidence는 Git publication에 포함되지 않는다.

## GitHub 서버 설정 경로 (이번 전달에서 실행하지 않음)

라이브 target/credential이 없고 원격 호출도 승인 범위가 아니므로 아래는 준비 절차만 설명한다. 기존 server-only `app.connection_setup`을 사용한다. 운영자가 별도 안전한 private 파일을 만들어야 하며 실제 token을 command argument, browser/body, chat에 넣지 않는다. keygen/provision은 기존 파일/workspace를 덮어쓰지 않는다.

설정 모양:

```json
{
  "kind":"github",
  "token":"SERVER_PRIVATE_PLACEHOLDER_ONLY",
  "owner":"TRUSTED_OWNER",
  "repo":"TRUSTED_REPOSITORY",
  "stale_days":30,
  "planner_mode":"rule",
  "allow_writes":false,
  "branch_diagnostics":true
}
```

GH-02를 원하지 않는 기존 config는 마지막 필드가 없어도 그대로 유효하다. true이면 실제 registry/API 경로에서 읽기 진단하며 allow_writes=false도 진단 가능하다. true로 바꿔도 branch 실행은 허용되지 않는다. 기존 암호화 연결을 자동 수정하지 않으므로 운영자가 별도 검토한 새로운 workspace 연결을 provision해야 한다.

기존 도구의 명령 형식만 제시한다. placeholder 경로는 이번에 생성하거나 실행하지 않았다.

```bash
.venv/bin/python -m app.connection_setup keygen --out /PRIVATE/NEW/connection.key
OPTIMESH_CONNECTION_KEY_FILE=/PRIVATE/NEW/connection.key .venv/bin/python -m app.connection_setup provision --local-database /PRIVATE/NEW/dev.sqlite --config-file /PRIVATE/NEW/github.json --workspace-id WORKSPACE_UUID --owner-id OWNER_UUID
```

이 예시는 명시적인 dev SQLite provisioning이며 Supabase 연결로 부르지 않는다. 원격 DB setup/migration 명령은 이 전달에 없다. production에 필요한 비밀 아닌 환경 이름과 실제 미검증 경계는 CAPABILITIES.md에 있다. live 계정 수용/실제 PR close/reopen은 부모의 별도 통제 단계에 남아 있다.
