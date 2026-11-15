# Stage A API handoff (2026-11-15)

현재 인계 대상은 Stage A B1/N1 repair-1 수정 소스이며 다음 트리거는 부모의 candidate-2 생성·독립 QA 재검증이다. candidate-1의 독립 QA FAIL 판정은 역사 기록으로 그대로 유지한다. 프런트엔드·LLM·실제 SaaS 작업은 이 단계에서 구현하지 않았다. 고정 계약은 `CONTRACTS.json`이며 `001_init_optimesh.sql`과 Step 1 증거/manifest는 그대로 보존했다.

기계 판독 계약: [openapi.json](openapi.json). 런타임 `/openapi.json`도 같은 모델에서 생성된다. 모든 업무 endpoint는 POST이고 Bearer 인증을 요구한다. UUID는 JSON 문자열이다. 요청의 추가 필드는 거부한다. actor_id를 body에서 받지 않는다.

## HTTP 계약

| 경로 | 요청 JSON | 정상 응답 |
| --- | --- | --- |
| `/api/v1/scan` | `workspace_id` | workspace_id, health_score(0..100), raw_health_score, collected_at, issues |
| `/api/v1/plan` | workspace_id, user_prompt(공백만 불가, 최대 8000자) | PlanResponse: 원본 plan/Diff, PENDING, 빈 선택/실행/audit |
| `/api/v1/plan/{plan_id}/approve` | approved_item_ids(빈 목록·중복·미지 ID 금지), actor_role(PM/DEV/ADMIN) | PlanResponse: 선택 실행 영수증·실제 재조회·audit·errors |
| `/api/v1/plan/{plan_id}/rollback` | actor_role | PlanResponse: rollback_results·audit·errors; 검증 성공 때만 ROLLED_BACK |

Issue/PlanItem은 id, target_resource, action_type, before, after, resource_ref(workspace_id, saas_type, id)를 가진다. Issue에는 kind와 severity도 있다. 참조는 해당 workspace의 실제 저장 메타데이터 레코드와 대조한다. Stage A의 데이터는 **sandbox fixture**이며 `github/supabase/notion`은 역할 범위를 판별하는 metadata 종류이지 라이브 SaaS 연결을 뜻하지 않는다.

PlanResponse의 status는 고정 PENDING/APPROVED/REJECTED/EXECUTED/ROLLED_BACK만 사용한다. 추가 필드는 approved_item_ids, execution_results, rollback_results, errors, audit다. Receipt는 item_id, target_resource, attempted, write_ok, verified, actual, error, unknown만 공개한다. claim token·lease·hash·DB 설정·암호화 토큰·내부 audit ID 연결은 응답에서 제거한다. audit는 공개 계약 필드 8개만 반환한다. 스냅샷은 DB에 저장하지만 응답에는 공개하지 않는다.

scan은 자원·plan·audit를 변경하지 않는다. plan은 원본 계획 레코드만 저장하며 자원 쓰기·스냅샷·실행 감사가 없다. 초기 mock score는 55, 전체 실행은 100, 전체 rollback은 55다. 점수 raw는 정확한 `100-(Critical*15+Medium*5+Low)`, display만 0..100 제한이다.

## 응답·오류를 소비하는 방법

HTTP 오류 형태는 `{"error":{"code":"...","message":"...","item_id":null}}`다. validation 오류에도 입력값·토큰을 반사하지 않는다.

| HTTP | 의미 / 대표 code |
| --- | --- |
| 401 | authentication_required, invalid_identity (서명/만료/issuer/audience/알고리즘/JWKS 획득 실패 포함) |
| 403 | local_loopback_required, role_mismatch, role_not_authorized, scope_forbidden |
| 404 | not_found: 존재하지 않거나 소유권 없는 workspace/plan을 동일하게 처리 |
| 409 | invalid_selected_ids, stale_diff, plan_integrity_failed, selection_already_frozen, execution_in_progress, unknown_crash_outcome, rollback_conflict, rollback_unavailable, snapshot_integrity_failed, rollback_already_attempted |
| 422 | invalid_request: OpenAPI 형상·UUID·추가 필드·문자열/목록 검증 실패 |
| 503 | snapshot_commit_failed, audit_insert_failed, database_unavailable, service_unavailable |

**200 자체를 실행 성공으로 해석하지 않는다.** 상태 APPROVED와 항목별 오류를 함께 반환할 수 있다. write/timeout/read-back 실패나 감사 저장 실패는 EXECUTED가 아니다. errors는 구조화된 누적 이력이며 이후 성공한 rollback 응답에도 과거 실패가 남는다. rollback 성공은 실행의 성공과 별개다.

동일 선택으로 완료한 approve 반복은 기존 결과만 반환한다. 선택을 바꾸는 재승인은 409다. 진행 중인 claim은 409이며 자동 재실행하지 않는다. 실패한 execute도 같은 선택으로 쓰기를 재생하지 않는다. 완료한 rollback 반복은 기존 결과다. rollback 일부가 시도된 후 실패/중단되면 `rollback_already_attempted` 등으로 차단하며 자동 반복하지 않는다. 현재 GET 상태 조회 endpoint는 계약 범위에 없으므로 구현하지 않았다. 미확정 실행의 자세한 조사는 운영자의 DB 조회가 필요하다.

## 인증과 인가

기본 모드는 `supabase`이며 설정이 없으면 앱 생성부터 실패한다. 익명 또는 자동 local fallback은 없다.

Production은 설정된 HTTPS JWKS에서 키를 가져와 **RS256/ES256** JWT 서명을 검증한다. issuer/audience/sub(UUID)/iat/exp를 요구하고 시간·서명·알고리즘을 검사한다. nbf는 있으면 검사하며 Supabase의 일반 access token을 위해 필수로 강제하지 않는다. JWT에서 서버 관리 `app_metadata.optimesh_role`만 인정한다. user_metadata나 body의 actor_role은 권한의 근거가 아니다. scan/plan을 포함한 모든 업무 endpoint는 검증된 서버 관리 PM/DEV/ADMIN 역할을 요구한다. app_metadata 또는 역할이 누락·null·미인식·잘못된 형상이면 API 인증/인가 경계에서 DB 호출 전에 정제된 401/403으로 거부한다. 암호 검증기는 역할이 없음을 None으로 표현할 수 있지만 업무 API는 그 identity를 허용하지 않는다. user_metadata/body 역할로 보완하지 않으며, body 역할이 검증된 역할과 다르면 403이다. 서명된 token의 유효기간 내 사용자/역할 취소를 별도 조회하지는 않는다.

모든 endpoint가 workspace 소유권을 검사한다. ADMIN도 다른 소유자의 workspace를 다룰 수 없다. 허용된 서버 관리 역할(PM/DEV/ADMIN)을 검증한 소유자만 scan/plan을 읽을 수 있고, 쓰기/복구는 **선택 자원의 실제 DB metadata 종류**를 기준으로 다음 범위를 검사한다.

| 역할 | 기본 쓰기/rollback 범위 |
| --- | --- |
| PM | notion |
| DEV | github, supabase |
| ADMIN | github, supabase, notion |

정책은 서버 환경 `OPTIMESH_ROLE_SCOPES`의 JSON으로만 변경한다. 허용 역할·종류는 고정 enum 안에서 검증하며 요청에서 바꿀 수 없다. Supabase app_metadata 역할 설정과 실제 auth.users 등록은 신뢰된 외부 관리자 작업이며 이번 코드가 사용자 입력으로 수행하지 않는다.

Local은 명시적 `--local-dir` 또는 `OPTIMESH_AUTH_MODE=local`에서만 켠다. 32자 이상 비밀로 HS256 서명하고 peer loopback만 허용한다. CLI는 127.0.0.1에만 bind하고 proxy headers/access log를 끈다. local 모드를 공용 reverse proxy 뒤에 노출하지 않는다. local 파일을 읽을 수 있는 OS 사용자는 token을 발급할 수 있으므로 production 인증으로 사용할 수 없다. 초기 token은 1시간 유효하며 refresh/login endpoint는 없다.

## 영속 저장과 재시작 복구 알고리즘

SQLite는 **명시적 dev/test fallback**이다. WAL + synchronous FULL + BEGIN IMMEDIATE로 프로세스 간 claim을 직렬화한다. Production repository는 psycopg로 실제 Supabase PostgreSQL을 대상으로 하며 SQL 트랜잭션과 workspace `FOR UPDATE` 잠금을 사용한다. 모든 production 트랜잭션은 `SET LOCAL ROLE service_role`을 적용한다. PostgreSQL 연결은 verify-full 및 기본 system CA를 사용한다. TLS 인증서 경로는 서버 설정으로 교체할 수 있다. SQLite가 Supabase를 흉내 내는 프로덕션 구현이라는 주장은 하지 않는다.

`002_stage_a_durable_internals.sql`은 **추가 내부 테이블** optimesh_resources와 optimesh_control만 만든다. 전자는 sandbox 리소스의 현재 메타데이터, 후자는 원본 hash·선택·claim·lease·영수증·오류·snapshot hash를 저장한다. metadata/data는 JSON 형상을 CHECK하는 text이며 공용 계약의 plan_json/rollback_snapshot은 기존 JSONB 그대로다. 두 내부 테이블은 FORCE RLS, client grant/policy 없음, 신뢰된 service_role만 SELECT/INSERT/UPDATE 허용이다. public 3개 테이블의 열/enum과 001은 변경하지 않았다.

1. plan은 실제 StateGraph + MemorySaver로 context_retriever → action_planner → **executor 직전**까지 실행한다. callable 이름 tool_executor와 노드 executor 매핑을 유지한다. 원본 계획과 SHA256을 DB에 보관한다. Step A planner는 규칙 기반이며 자연어 의미 해석/LLM을 구현하지 않았다.
2. approve는 소유권, 검증 역할, 정확한 선택 목록, 원본 hash, 자원 참조/범위, 모든 선택 항목의 live before-image 일치를 검사한다. 낡은 Diff는 쓰기 없이 거부한다.
3. 선택 목록·검증 actor·snapshot·snapshot hash·APPROVED·claim/lease를 **트랜잭션 커밋**한다. snapshot 실패 때 첫 자원 쓰기를 수행하지 않는다. 별도 DB 연결에서 스냅샷이 보인 뒤 쓰기가 시작되는 테스트가 있다.
4. **MemorySaver는 영속 저장이 아니다.** 승인 요청은 DB에 저장된 정확한 원본을 FrozenPlanner로 다시 주입해 같은 plan UUID/thread_id의 새 MemorySaver 런타임을 executor 직전까지 만든다. 의미적 재계획은 하지 않는다. update_state로 승인 정보를 적용하고 invoke(None)로 재개한다. core의 persisted_plan_id 인자는 신뢰된 service만 사용한다.
5. 각 선택 항목의 attempted marker를 먼저 커밋한 다음, 유효 claim과 live 값 CAS를 다시 검사해 자원을 쓴다. marker 트랜잭션과 자원 쓰기 트랜잭션 각각에서 같은 workspace 잠금 아래 DB의 token·phase·lease_until을 검사한다. lease_until <= 현재 시각이면 recover 호출 전이라도 claim_expired로 거부하며 자원·receipt·audit·lease를 변경하거나 만료 claim을 묵시적으로 갱신하지 않는다. 두 트랜잭션 사이의 만료도 두 번째 검사로 차단한다. finish도 감사/완료 상태 쓰기 전에 같은 검사를 한다. 정상 유효 claim만 갱신할 수 있다. DB sandbox의 자원 변경과 관측 영수증을 한 트랜잭션에 저장하고 실제 값을 다시 SELECT한다. 변경 뒤 timeout도 actual과 실패로 남긴다. 다른 계획이 먼저 바꿔 CAS 실패한 항목은 자기 변경으로 분류하지 않는다.
6. verifier_and_logger 단계는 DB 영수증으로 audit를 append한다. 감사 INSERT 실패는 별도 errors와 APPROVED를 유지한다. 모든 선택이 검증되고 audit 트랜잭션도 성공해야 EXECUTED다. 동일 receipt의 audit UUID는 DB에서 고정해 재기록을 중복 INSERT하지 않는다.
7. 재시작 직후 유효 lease(기본 60초)는 실행 중으로 보고 409를 반환한다. 만료된 claim에 대한 approve/rollback 요청은 workspace 잠금 아래 token을 fence하고 내부 phase UNKNOWN과 unknown_crash_outcome을 기록한다. 확인된 post-image를 보존하고, 미관측 attempted 항목은 before/after 중 하나인 경우만 보수적으로 읽어 둔다. 자원 쓰기를 자동 재생하지 않는다. audit 실패 시 SAVEPOINT로 audit만 되돌리고 fencing/오류는 커밋한다.
8. rollback은 저장 snapshot hash와 실제 시도/변경 영수증을 사용한다. 알려진 비변경 항목과 비선택 항목을 제외하고 역할/소유권을 재검사한다. 현재 값이 저장된 post-image와 다르면 덮어쓰지 않는다. 미관측 결과도 임의의 현재 값을 자기 post-image로 인정하지 않는다. 복구 claim을 커밋한 뒤 항목별 비교·복원·실제 재조회·audit를 수행한다. 필요한 복원이 모두 검증된 경우만 ROLLED_BACK이다. 미저장 실행 audit가 있으면 복구 전에 먼저 재기록하며 실패하면 진행하지 않는다.

내부 UNKNOWN/ERROR/EXECUTING은 public status enum에 추가한 값이 아니다. 애플리케이션 DB를 조작할 수 있는 관리자까지 방어하는 hash/감사 불변성은 주장하지 않는다. audit 001 트리거와 SQLite UPDATE/DELETE 거부를 유지하지만 소유자/슈퍼유저는 DDL로 우회할 수 있다.

## 설치·시작 명령

일반 환경의 프로젝트 루트:

```bash
python3 -m venv backend/.venv
backend/.venv/bin/python -m pip install -r backend/requirements.lock
cd backend
npm ci --ignore-scripts --no-audit --no-fund
.venv/bin/python -m app.cli --local-dir .data init
.venv/bin/python -m app.cli --local-dir .data serve --port 8000
```

초기화는 기존 DB/비밀 파일을 덮어쓰지 않는다. `.data/`에 DB, 0600 auth.key/token/identities 파일을 만들고 credential은 출력하지 않는다. 두 소유자를 생성하며 admin은 ADMIN, other는 PM이다. local 데이터/키/token은 ignore한다. token이 만료되면 신뢰된 운영자가 `issue_local_token`으로 갱신해야 하며 초기화로 기존 DB를 덮어쓰면 안 된다.

호스트의 ensurepip 부재는 기존 Step 1 문서의 workaround를 유지한다. 실제 설치는 기존 pip의 --python으로 backend/.venv만 대상으로 했고 시스템/Hermes 패키지를 설치하지 않았다. 이제 설치 도우미는 lock 파일을 사용한다:

```bash
python3 backend/scripts/stage_a_install.py
```

다른 터미널에서 local HTTP 호출 예 (backend cwd, 토큰 내용을 출력하지 않음):

```python
import json
from pathlib import Path
import httpx
root = Path('.data')
owner = json.loads((root / 'identities.json').read_text())[0]
with httpx.Client(base_url='http://127.0.0.1:8000',
                  headers={'Authorization': 'Bearer ' + (root / 'admin.jwt').read_text()}) as client:
    body = {'workspace_id': owner['workspace_id']}
    print(client.post('/api/v1/scan', json=body).json()['health_score'])
    p = client.post('/api/v1/plan', json={**body, 'user_prompt': 'fix sandbox'}).json()
    print(p['plan'])  # Diff를 검토하고 선택한다.
    url = '/api/v1/plan/' + p['plan_id']
    print(client.post(url + '/approve', json={
        'approved_item_ids': ['pr-1'], 'actor_role': 'ADMIN'}).json()['status'])
    print(client.post(url + '/rollback', json={'actor_role': 'ADMIN'}).json()['status'])
```

운영 설정은 `.env.example`에 **placeholder만** 있다. 파일을 자동 로드하지 않는다. production의 정확한 외부 준비물:

- 실제 Supabase project DB host/DSN, login credential의 보안 환경 주입, 해당 login의 service_role SET ROLE 권한과 CA 검증 설정.
- 사용자가 대상 환경을 확인한 뒤 001→002를 별도 검토·적용. 앱은 원격 DDL을 자동 실행하지 않는다. 이번 작업에서는 원격 적용을 한 번도 하지 않았다.
- Supabase HTTPS issuer, authenticated audience, 같은 origin의 JWKS URL. 실제 auth.users와 server-managed app_metadata.optimesh_role, workspace 소유권/fixture provisioning.
- 실제 SaaS/LLM adapter와 target/scope/credentials는 다음 단계다. 현재 production repository도 **DB의 sandbox metadata**를 실행할 뿐 SaaS API를 호출하지 않는다.

credential을 채팅으로 붙여넣지 않는다. 현재 이 정보가 없어 실제 Supabase JWT/JWKS·TLS DB 연결·원격 이행/배포는 미실행이다.

## 검증 범위·한계

[실행 기록](EXECUTION_REPORT.md)에 실제 명령·반환 코드와 RED/GREEN을 연결했다. Python 3.14.4에서 기존 43개 + 신규 55개를 분리 실행해 총 98개를 통과했다. Python 3.11+는 선언된 지원 범위이며 다른 버전 실행은 미검증이다.

SQLite의 별도 앱 인스턴스/프로세스 경쟁 claim, 실제 강제 종료·부분 실행·fencing·복원, 실제 loopback uvicorn 재시작 HTTP, 두 사용자 격리, 역할/서명/만료/변조, snapshot·write·audit 실패, stale diff, 충돌과 반복 rollback을 검사했다. Supabase crypto 테스트는 실제 RSA 검증을 사용하되 JWKS key retrieval만 fixture로 대체했다. live auth 성공이라는 뜻이 아니다.

PGlite에서 001 기존 14개와 002 추가 8개 SQL 검사를 실행했다. psycopg 저장소/실제 LangGraph로 55→100→55와 10개 audit를 실행했다. 소켓의 다중 연결 방식은 초기 실험에서 영수증 불일치로 실패했다. 최종 probe는 WASM 한 세션에 맞춰 **단일 연결 재사용·prepared statement 비활성화·loopback TLS 생략**을 transport에만 적용한다. production Store의 TLS/새 연결/DB 잠금은 그대로이며 실제 PostgreSQL 다중 세션·원격 TLS를 검증한 것으로 해석하지 않는다.

MemorySaver 소실은 DB reconstruction으로 처리하지만 DB 자체의 손실·관리자 조작을 복구하지 않는다. SQLite는 같은 파일을 공유하는 단일 호스트 개발용이고 분산 DB 대체물이 아니다. DB sandbox 자원/영수증 commit은 원자적이지만 실제 원격 네트워크 exactly-once는 보장하지 않는다. lease는 각 apply/finish의 유효기간이자 fencing/조사 기준이며 실행 재생 허가는 아니다. 만료 거부 자체는 새 상태나 자동 재시도를 만들지 않고, 이후 recover가 기존 UNKNOWN/fencing/무재생 절차로 처리한다. 실패/중단된 rollback의 자동 이어하기, 전체 DB 장애 중 오류 보관, 운영자 전용 재조정 UI/endpoint, 장기 감사 보관·변조 방지 저장소는 미구현이다. Stage B/C 착수는 부모의 QA 이후 별도 조율 대상이다.

## Repair-1 인계 이력

candidate-1 독립 판정은 [run-1 REPORT](../stage-a-qa/run-1/REPORT.md)와 verdict.json의 FAIL 그대로 보존한다. B1은 읽기 역할 정책의 모호함이며 교차 tenant 접근/승격을 입증한 결과가 아니었다. 부모가 모든 업무 endpoint의 역할을 필수로 명확히 했다. N1 역시 중복 실행 입증이 아닌 복구 트리거 의미 차이였으며 부모의 엄격한 만료 정책에 맞췄다. PM/DEV/ADMIN 자원 범위와 소유권 정책은 유지한다.

이번 수정의 RED/GREEN·기존 회귀·원본 QA 재실행·HTTP/SQL 증거는 [repair-1 보고](../stage-a-repair-1/REPORT.md)에 있다. 생산자의 원본 QA 테스트 재실행 성공은 독립 QA 재승인과 다르며 부모가 candidate-2를 생성하고 재검증한다. 기존 producer artifacts.json과 candidate-1은 덮어쓰지 않았다.
