# Stage B backend consolidated report

2026-11-15. 원래 backend 소유 세션에서 이어서 구현했다. 범위는 backend adapter/LLM 통합이며 프런트엔드·root STATE/README/env/ignore·shared docs·기존 evidence/candidate manifest는 수정하지 않았다. **부모의 결합 freeze와 독립 QA는 아직 별도 단계**다. Stage A candidate-2의 225-test 로컬 PASS 이력은 유지하고 live credential/TLS/multisession이 검증되었다고 해석하지 않는다.

## 결과와 인계 경계

- 실제 API의 Store를 IntegratedStore로 연결했다. BaseSaaSAdapter protocol, registry, GitHub/Notion/Supabase 공식 HTTP client와 Mock 경로가 실제 scan/plan/approve/rollback에서 사용된다. 쓰기 클래스를 미사용 상태로 두고 통합 완료라고 표시한 것이 아니다.
- 네 endpoint와 모든 request/response component schema는 Stage A와 같다. 새로운 공개 필드/상태 enum/테이블 열은 없다. API info만 현재 기능과 조건을 설명한다. strict server role/소유권/범위와 executor/MemorySaver/원본 계획 재시작 복원을 유지했다.
- 연결 전체를 workspace/owner와 결합한 authenticated Fernet ciphertext로 workspaces.encrypted_token에 저장한다. trusted provisioning만 존재하고 client가 URL/path/SQL/credential 위치를 선택할 수 없다. 기존 workspace/credential을 덮어쓰지 않는다.
- 원격 snapshot commit → durable intent → token/phase/lease와 live before-image 확인 → allowlisted HTTP mutation → read-back → receipt/audit로 통합했다. 원격 네트워크와 DB를 atomic transaction이라고 부르지 않는다. HTTP mutation 동안 DB transaction을 잡고 있지 않음을 별도 연결 테스트로 확인했다. health read도 audit/finish 트랜잭션 밖에서 수행하고 마지막 claim 검사를 거친다.
- LLM 경로는 명시적 Anthropic/metadata-sharing opt-in에서만 활성화한다. 실제 Messages HTTP client/forced JSON-schema tool을 사용하되 raw prompt·record contents·target UUID·credential을 보내지 않는다. 모델의 after/target을 신뢰하지 않고 canonical 서버 Diff를 보존한다. Rule 모드는 명시적 선택이며 provider 실패를 자동 rules/all-issues로 대체하지 않는다.
- 안전 경계상 **HTTP 완료가 확인되지 않은 원격 시도의 자동 rollback은 unavailable**이다(409 remote_outcome_unknown). actual을 읽어도 늦은 원래 요청과 경쟁할 수 있으므로 무작정 복구하지 않는다. 확인된 정상 원격 쓰기의 read-back/rollback은 세 어댑터 API flow에서 통과했다. 정확한 범위는 [CAPABILITIES.md](CAPABILITIES.md), 시작·설정·비밀 아닌 입력 목록은 [SETUP.md](SETUP.md)다.

## 현재 소스로 실제 실행한 최종 증거

최종 단일 bounded verification 호출: backend cwd에서 `.venv/bin/python scripts/stage_b_verify.py bfinal`.

| component | 관측 결과 | 원문 / RC |
| --- | --- | --- |
| Stage B focused | **69 passed**, 13 warnings, 3.35s | evidence/bfinal-focused.txt / 0 |
| 기존 backend regression | **206 passed**, 13 warnings, 8.12s | evidence/bfinal-regression.txt / 0 |
| 변경 없는 Stage A 원본·경계 QA | **19 passed**, 13 warnings, 2.58s | evidence/bfinal-prior-qa.txt / 0 |
| default real uvicorn HTTP | subset 55→60→restart→no duplicate→55, audit2; full 55→100→55, audit10. 익명/교차 tenant/역할 불일치 거부 | evidence/bfinal-mock-http.txt / 0 |
| isolated SQL / psycopg | 실제 SupabaseAdapter가 생성한 quoted catalog/ENABLE/DISABLE RLS SQL을 PGlite에서 실행. 실제 psycopg IntegratedStore + encrypted connection + LangGraph + GitHub HTTP double 선택 쓰기/read-back/rollback, audit2 | evidence/bfinal-sql.txt / emitter0, probe0, Node0 |
| wire | 4개 endpoint와 모든 request/response component schema 동일 | evidence/bfinal-wire.txt / 0 |
| component integrity | parent candidate-2의 backend 범위: 과거 파일 27개 동일, 예상 source 변경 4개. 001/002 동일. frontend/root-state 전체 hash는 읽지 않음 | evidence/bfinal-integrity.txt / 0 |

pytest 합계는 **294개 = 신규69 + 기존206 + QA19의 분리 실행 합계**다. SQL/HTTP assertion을 pytest 수에 섞지 않았다. 기존225도 현재 소스로 206+19를 재실행한 결과다. 각 pytest의 13 warnings는 기존 langsmith의 Python 3.14 deprecation이며 숨기지 않았다. `bfinal-summary.json`의 7개 반환 코드가 모두 0이다. 검증 스크립트는 앞 실패를 `&&`로 가리지 않고 각 명령/RC를 보존하며 전체 실패도 반환한다.

최종 테스트에는 공식 request method/path/query/version/header/body, GitHub 및 Notion pagination, auth/rate/timeout, schema/property/user/target validation, encrypted setup·cross-tenant·role·lease·stale metadata·selected items·third-party post-image·audit failure·crash/no-replay·unknown rollback 차단을 포함한다. 모델은 malformed/extra/hallucination/action/SQL/path/workspace/type/after/dependency/duplicate/scope/injection·timeout/auth/rate를 검사한다. 새 app에 model key/client가 없어도 저장 plan approve/rollback이 가능하고 model 재호출이 없음을 확인했다.

LLM 테스트 중 하나는 actual loopback TCP HTTP server를 띄워 **실제 AnthropicHTTP client의 POST /v1/messages**를 받는다. 공식 origin은 test-only transport에서 127.0.0.1로 바꾸고 원래 method/path/header/schema를 검증한다. 이는 로컬 provider double이며 live Anthropic 응답을 받았다는 뜻이 아니다. 나머지 transport double도 모두 명시적으로 local MockTransport다.

## 실제 RED/GREEN 및 중단 이력

모든 raw 명령/UTC/cwd/stdout+stderr/RC는 이 디렉터리 evidence에 보존한다. 파일명에 green이 있어도 실제 RC가 실패인 기록을 성공으로 해석하지 않는다.

| 증거 | 실제 관측 / 처리 |
| --- | --- |
| b01-adapter-red | adapter config 모듈 미구현 collection 실패 RC2 → b03 4 passed |
| b02-adapter-green | 초기 planning relative import 오류 2 failed/2 passed, RC1; import 수정 후 b03 |
| b04-three-adapter-flows | retry 테스트가 안전한 read까지 쓰기 재생으로 계산하여 2 failed/12 passed, RC1. mutation만 세도록 test assertion을 수정. 실제 반복 mutation은 없었음 |
| b05-llm-red | PlanningConfig 미구현 collection 실패 RC2 → b08 17 passed |
| b06-llm-green | scope 오류 test가 실제 요청된 alias issue_2를 사용해 1 failed/16 passed, RC1; 다른 알려진 scope alias로 교정해 b08 |
| b10-protocol-tests | kind=list 설정이 TypeError로 빠지는 실제 형상 처리 오류 1 failed/50 passed, RC1 → type guard 추가 |
| b11-live-metadata-red | PR state가 같아도 최근 activity로 stale 조건이 해소된 계획을 실행하던 오류 1 failed, RC1 → actionable 재검사 |
| b13-attribution-stale-red | 명시적 HTTP 거부 뒤 타 actor의 변경을 자기 mutation으로 처리하던 경우와, model 대기 중 바뀐 metadata plan 저장을 허용하던 경우: 2 failed, RC1 → attribution/저장 전 stale 검사, b14 55 passed |
| b16-unknown-rollback-red | 불명확한 원격 완료의 자동 rollback을 차단하지 않던 정책 1 failed, RC1 → 보수적 unavailable 경계, b17 66 passed |
| **b18-integrated-postgres.txt** | **0 bytes, 실행 미완료/증거 없음. RC 알 수 없음. 성공·실행 완료로 계산하지 않는다. 빈 파일을 그대로 보존** |
| b19 / b20 | 재개 후 fresh focused69 / 실제 SQL·psycopg를 새 label로 성공 실행. b18 성공으로 소급하지 않음 |
| b26-pending-outcome-red | 요청 중 lease 만료로 관측을 저장하지 못한 intent가 unknown=false로 표시되던 문제 1 failed, RC1 → intent를 unknown=true로 먼저 commit하고 확정 관측 때만 해소, b27 1 passed |
| bfinal-* | 위 최종 표의 현재 소스 전체 bounded 검증 모두 RC0 |

재개 때 SQL helper 3개도 0 bytes여서 기존 소스 의도에 따라 복원하고 내용을 확인한 뒤 새 b20 및 bfinal에서 실행했다. 이전 b01–b17 기록은 다시 쓰지 않았다. b10에는 최초 작성 당시 pytest traceback의 합성 fixture token 표현 한 곳만 정제한 표시가 있다. 사용자 credential은 아니며 최종 테스트는 hidden fixture repr/short traceback을 사용한다.

재개 당시 검사 범위에서 종료할 이전 소유 child를 발견하지 못했다. 기존 daemon·다른 session/process는 건드리지 않았다. 새 recorder는 새 process group을 만들어 120초 timeout일 때 그 소유 group만 종료한다. HTTP/PGlite helper는 자기 child/server를 finally로 정리한다. 최종 기록의 timeout cleanup은 전부 false다.

## 소스·wire·기술 유지

- 신규 backend/app/adapters/{base,config,registry,github,notion,supabase}.py, integration.py, planning.py, connection_setup.py.
- 기존 api.py는 Store wiring과 honest info만, service.py는 planner 선택 seam만, durable.py는 health resources hook만 추가했다. 원본 core StateGraph/MemorySaver/executor와 auth/lease guard 코드는 유지한다.
- backend/.env.example은 placeholder, pyproject.toml의 새 직접 의존성은 이미 requirements.lock에 있는 httpx 0.28.1/cryptography 50.0.2/pydantic 2.14.3으로 고정했다. LangGraph 1.2.22, FastAPI 0.163.1, Uvicorn 0.54.0, psycopg 3.3.9를 그대로 사용한다. 설치나 시스템/전역/Hermes 변경은 없었다.
- SQL migration을 추가하거나 001/002를 수정하지 않았다. 기존 encrypted_token과 JSON 내부 control을 사용한다. 공개 3 table/column/enum과 4 endpoint shape를 변경하지 않았다.
- 최신 machine contract는 [openapi.json](openapi.json), component candidate 파일/hash/lineage는 [artifacts.json](artifacts.json)에 있다. frontend/root state 전체 manifest를 재실행하거나 parent candidate를 덮어쓰지 않는다.

## 정확한 미검증·제한과 다음 트리거

현재 실제 계정 credential/target이 없으므로 Supabase live JWT/JWKS, verify-full TLS DB, 운영 PostgreSQL 다중 세션, 실제 GitHub/Notion/Management API/Anthropic call, live permission·rate-limit·모델 품질/비용·배포를 검증하지 않았다. PGlite SQL/probe는 단일 재사용 비TLS loopback session이며 production TLS/multisession의 대체물이 아니다. HTTP double의 합성 응답을 live 결과로 표현하지 않는다.

remote CAS/원격 claim fencing이 검증된 것은 아니므로 마지막 read와 mutation 사이의 third-party race, 이미 보낸 요청의 취소, remote exactly-once를 보장하지 않는다. 미확정 request의 자동 rollback/재실행과 운영자 해소 endpoint, key rotation, arbitrary natural-language planning, dependent actions, 다른 LLM provider/gateway, Notion legacy/큰 people list, RLS 정책 설계는 구현하지 않았다. 지원하지 않는 경로는 명시 오류/차단이며 read-only를 완료된 reversible execution이라고 표시하지 않는다.

[CAPABILITIES.md](CAPABILITIES.md)의 어댑터별 구현/검증/불가 범위와 [SETUP.md](SETUP.md)의 비밀 아닌 owner/repo·data-source/property/user UUID·project/schema/table·model ID 및 안전한 credential 주입 준비물이 live 단계의 입력이다. credential을 채팅에 붙여넣도록 요청하지 않는다. 이번 전달은 backend 단일 bounded delivery로 끝내며 부모가 동시 frontend 결과와 합쳐 freeze·독립 QA·다음 단계 여부를 조율한다.
