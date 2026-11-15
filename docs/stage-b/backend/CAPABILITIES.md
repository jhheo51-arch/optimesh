# Stage B backend capability matrix

2026-11-15. **아래 통과는 로컬 transport double/격리 DB 검증이다. live SaaS·모델·Supabase 계정에 접속한 결과가 아니다.** Stage A candidate-2의 로컬 PASS와 외부 미검증 경계를 유지한다. 독립 Stage B 승인은 부모가 수행한다.

| 기능 | 구현·허용 범위 | 실제 검증 | 실행 불가·미검증 |
| --- | --- | --- | --- |
| Mock | registry에서 기존 DB sandbox metadata 조회. 쓰기/복원은 기존 durable apply만 사용. 규칙 모드 기본값 유지 | 실제 API/uvicorn 재시작, 부분 55→60→55 및 전체 55→100→55, 기존 보안·claim 테스트 | 실제 SaaS 연결 아님 |
| GitHub | 고정 api.github.com; 서버 설정 owner/repo; REST PR 목록/조회, 30일 등 설정된 stale 기준; state close/reopen만 허용 | 공식 method/path/query/version/header/body를 검사하는 HTTP double을 실제 API/Service/graph/DB 실행에 연결. 선택 실행·재조회·정상 rollback·pagination·최근 활동으로 stale 해소·rate/auth/timeout·expiry·crash/감사 실패 검사. psycopg 통합도 HTTP double 사용 | merged PR, 다른 repo/target/작업, 임의 URL 불가. 실제 권한·호스팅·ETag/CAS 미검증. updated_at은 API가 바꾸므로 reopening이 과거 stale 점수까지 복원한다고 보장하지 않음 |
| Notion | 고정 api.notion.com, 단일 설정 data source; 확인된 people property ID만 사용. owner 없는 page에 설정된 허용 person UUID 하나를 할당하고 저장한 빈 목록으로 복원 | API/Service flow의 read/query/PATCH/read-back/정상 rollback, datasource/people property/user identity, cursor pagination, filter_properties, 외부 post-image 충돌 및 timeout 검사 | database legacy query, content/block/title 수정, 임의 owner 선택 불가. people 25명 이상은 property pagination을 구현하지 않아 명시 거부. live integration 공유·권한·서비스 동작 미검증 |
| Supabase RLS | 고정 api.supabase.com Management API; 설정 project ref + public/custom schema의 allowlisted ordinary table만. 고정 pg_catalog SELECT 및 fully quoted ALTER TABLE ENABLE/DISABLE ROW LEVEL SECURITY만 생성 | Management HTTP double을 API/Service flow에 연결해 선택 실행/read-back/정상 restore·권한/timeout 확인. **실제 어댑터가 생성한** catalog/ENABLE/DISABLE SQL을 PGlite에서 실행 | API endpoint는 공식 문서상 Beta/experimental. 정책 생성·grant·FORCE RLS·partitioned/system tables·임의 SQL 불가. 실제 Management API 응답/권한/TLS 미검증. RLS 활성화가 올바른 정책 설정까지 뜻하지 않음 |
| LLM | 서버가 명시 선택한 Anthropic Messages HTTP, JSON-schema forced tool. known issue 별칭의 선택/순서와 고정 after만 검증. immutable canonical before/after/ref는 서버 metadata에서 복사 | 실제 provider client를 MockTransport 및 실제 loopback HTTP double에 연결. API plan, 선택/재시작 승인에서 모델 재호출 없음, hallucination/추가 필드/타입/SQL/path/다른 workspace/unsafe changes/dependencies/범위·provider 오류·stale metadata 검사 | live 모델 call/품질·비용·모델 가용성 미검증. OpenAI/다른 provider·custom gateway 미구현. 자연어 일반 해석이나 내용 분석을 주장하지 않음 |

## 정상 실행과 미확정 실행의 경계

정상 원격 실행은 trusted `allow_writes=true`와 애플리케이션 승인 둘 다 필요하다. snapshot을 durable commit하고 intent를 먼저 저장한 후 HTTP를 보낸다. 현재 metadata의 before-image와 역할/소유권, 연결 binding, token/phase/lease를 검사하고 실제 read-back과 audit를 기록한다. 원격 HTTP mutation과 DB commit을 하나의 원자적 트랜잭션이라고 표현하지 않는다.

HTTP 완료를 확인하지 못한 timeout/crash/expired in-flight 요청은 actual이 관측되어도 원래 request가 늦게 끝날 가능성을 배제하지 않는다. intent는 `unknown=true`로 시작하며 확정된 관측 후에만 해소한다. 쓰기를 자동 재전송하지 않는다. 해당 요청에 대한 자동 rollback도 **409 remote_outcome_unknown**으로 차단한다. 운영자의 별도 확인/해소 경로는 아직 구현하지 않았다. 반면 응답·write_ok와 actual이 이미 저장된 뒤 프로세스만 중단된 경우에는 기존 recover/fencing 후 정상 guard로 rollback할 수 있다. Mock DB의 원자적 실행 복구와 이 원격 제한은 서로 다르다.

명시적 401/403/429 거부 뒤 다른 actor의 값이 관측되거나, Notion 등에서 expected/desired 어느 쪽도 아닌 post-image가 관측되면 자기 mutation으로 간주하지 않는다. 그 값을 복원 대상으로 삼지 않아 제3자 변경을 덮어쓰지 않는다. 이후 live 값이 저장 post-image와 달라도 rollback을 거부한다.

원격 API에는 이 구현이 검증한 atomic compare-and-swap/원격 claim fencing이 없다. 마지막 읽기와 PATCH/ALTER 사이의 외부 경쟁, 이미 전송한 요청의 취소를 완전히 막지는 못한다. **remote exactly-once나 운영 동시성 안전성의 완전한 보장이 아니다.** 운영 적용 전에는 부모가 해당 경계와 실제 target/권한/동시성 정책을 별도로 검토해야 한다. 이 작업은 live 접속·remote mutation을 하지 않았다.

## 공식 1차 근거와 버전

- [GitHub pull requests](https://docs.github.com/en/rest/pulls/pulls): GET list/get, PATCH state. 확인된 현재 예제의 `X-GitHub-Api-Version: 2026-03-10` 고정. 목록은 state=all, per_page=100, page, sort/direction으로 조회하며 최대 10페이지 초과는 partial 성공 대신 거부한다. 연결/요청 timeout 및 rate-limit 실패 시 자동 재시도하지 않는다.
- [Notion query data source](https://developers.notion.com/reference/query-a-data-source), [update page](https://developers.notion.com/reference/patch-page): `Notion-Version: 2026-03-11`, query의 filter_properties와 cursor 사용. data source/property/person identity 확인, 이름·email·title·body는 정규화/저장/LLM에 포함하지 않는다. REST 응답에 들어온 불필요한 필드는 버리며 해당 bytes 자체를 요청하지 않는다고 주장하지 않는다.
- [Supabase Management run query](https://supabase.com/docs/reference/api/v1-run-a-query): POST /v1/projects/{ref}/database/query, query/read_only. 이름은 서버 provisioning 단계의 ASCII identifier allowlist로 검사하고 ALTER는 schema/table을 각각 quote한다. SQL은 LLM 출력이나 client 문자열에서 만들지 않는다. catalog는 metadata만 읽으며 예상하지 못한 응답 envelope는 성공으로 해석하지 않는다.
- [Anthropic Messages](https://platform.claude.com/docs/en/api/messages/create): POST /v1/messages, anthropic-version 2023-06-01, x-api-key, tools/input_schema/tool_choice. 현재 구현은 1개의 정해진 tool_use만 받고 strict local 검증을 다시 한다.
