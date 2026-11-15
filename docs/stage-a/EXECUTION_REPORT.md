# Stage A 실행 보고

2026-11-15, Python 3.14.4 / Node v22.22.1. 범위는 backend durable API + rollback뿐이다. 상세 계약·인증·복구·외부 설정은 [API_HANDOFF.md](API_HANDOFF.md), 기계 계약은 [openapi.json](openapi.json)이다.

## 최종 실제 결과

| 항목 | 실제 결과 | 원문 증거 |
| --- | --- | --- |
| 기존 회귀 테스트 | 43 passed, 13 warnings in 0.53s, RC=0 | evidence/final-a-regression.txt |
| 신규 Stage A 테스트 | 55 passed, 13 warnings in 3.21s, RC=0 | evidence/final-a-stage-a.txt |
| 실제 uvicorn HTTP + 재시작 | 부분 55→60→프로세스 재시작→중복 없음→rollback55, audit 2개; 전체 55→100→55, audit 10개; 인증 거부 | evidence/final-a-http.txt, RC=0 |
| 기존 코어 데모 | 부분 55→60, 전체 55→100, 반복 쓰기 없음 | evidence/final-a-core-demo.txt, RC=0 |
| 001 SQL | 격리 PGlite PostgreSQL 18.6, 기존 14 checks PASS | evidence/final-a-sql-001.txt, RC=0 |
| 002 SQL + 실제 psycopg SQL 저장소 | 추가 8 checks PASS + 실제 LangGraph 55→100→서비스 재구성→rollback55, audit 10개 | evidence/final-a-sql-stage-a.txt, RC=0 |
| OpenAPI | 4개 POST/인증/형상/오류 모델 생성 | evidence/final-a-openapi-fixed.txt, RC=0 |
| 보존 검사 | Step1 증거 및 001의 과거 hash 16개 일치, CONTRACTS/brief 일치, 기존 ignore 패턴 유지 | evidence/final-a-integrity.txt, RC=0 |

총 **98개**는 최종 기존 43 + 신규 55의 분리 실행 합계다. 신규는 HTTP/저장/프로세스 44 + JWT 11이다. 초기의 96개 전체 실행 기록은 이후 테스트를 추가하기 전 결과이며 최종 98개 단일 명령 실행으로 바꿔 말하지 않는다. 두 pytest 실행의 13개 경고는 같은 langsmith Python 3.14 deprecation 경고이며 숨기지 않았다.

일괄 runner의 `final-a-summary.json`은 OpenAPI 도우미의 import 경로 오류(RC=1)를 그대로 보존한다. 나머지 6개 검증은 그 실행에서 모두 RC=0이었다. 경로만 수정한 뒤 OpenAPI 도우미를 별도 실행해 RC=0을 얻었고 변경 없는 테스트/데모를 다시 돌리지 않았다. 처음의 실패를 삭제하거나 전체 runner가 RC=0이었다고 주장하지 않는다.

## TDD와 오류 교정

| RED | 관측 | GREEN |
| --- | --- | --- |
| a02-http-red.txt, RC=2 | app.api 없음으로 실제 collection 실패 | a04-http-green.txt: 32 passed |
| a03-http-first-green.txt, RC=1 | 초기 실행에서 31 passed/1 failed: 테스트 helper가 빈 인증 헤더를 기본 토큰으로 치환 | helper의 None/빈 dict 구분 수정, a04 |
| a06-isolation-audit-red.txt, RC=1 | 2 failed: CAS 실패 항목이 다른 계획 변경을 rollback; 실제 SQL audit INSERT 실패가 errors에 누락 | a07-isolation-audit-green.txt: 34 passed |
| a14-recovery-audit-red.txt, RC=1 | 만료 claim 복구 중 audit 실패가 fencing까지 rollback | SAVEPOINT로 audit만 rollback, a15-recovery-audit-green.txt: 1 passed |

`a10-sql-wire.txt`는 PGlite 소켓의 빠른 연결 교체 실험에서 실제 영수증 불일치로 RC=1이었다. 이를 성공으로 숨기지 않았다. `a11-sql-wire-single-session.txt`와 최종 SQL 증거는 한 세션 재사용 transport로 RC=0이다. production Store는 psycopg/TLS/새 연결을 그대로 사용한다. PGlite 한 세션은 실제 PostgreSQL 다중 세션 동시성이나 원격 TLS 검증의 대체물이 아니다.

실제 프로세스 종료는 `a13-crash-evidence.txt`에서 child의 의도한 RC=17을 확인한다. 먼저 한 항목을 DB commit한 뒤 os._exit로 종료하고, lease 만료/fencing 후 남은 항목을 재생하지 않으며 이전 값을 복구한다. 만료를 기다리는 대신 테스트에서 lease_until=0을 명시적으로 설정한다. 다중 독립 프로세스 claim 경쟁은 a09-process-claims.txt와 최종 신규 테스트에 포함된다.

write/snapshot/timeout/mismatch fault는 테스트용 주입이며 실제 SaaS 네트워크 실패 실험이 아니다. audit INSERT 실패는 SQLite trigger가 실제 SQL INSERT를 거부하는 테스트도 별도로 포함한다. JWT 검증은 실제 RSA 암호 연산을 쓰되 키 검색만 fixture로 대체한다.

## 정확한 재현 명령

backend cwd에서 실행한다. label은 기존 증거를 덮어쓰지 않게 새 이름을 사용한다.

```bash
.venv/bin/python scripts/stage_a_verify.py review-new-label
```

스크립트는 다음 명령을 순서대로 실행하고 각각의 출력·UTC·cwd·return code를 `docs/stage-a/evidence/`에 새 파일로 남긴다. 앞 명령 실패를 `&&`로 숨기지 않고 모든 반환 코드를 보존하며 하나라도 실패하면 runner도 1로 종료한다.

```bash
.venv/bin/python -m pytest tests/test_graph.py tests/test_score_state.py tests/test_schema.py -q
.venv/bin/python -m pytest tests/test_stage_a.py tests/test_stage_a_auth.py -q
.venv/bin/python scripts/stage_a_http_e2e.py
.venv/bin/python demo.py
node verify_sql.mjs
node scripts/stage_a_sql.mjs
.venv/bin/python scripts/stage_a_openapi.py
```

실제 설치 명령은 a01-install.txt에 보존했다. 현재 설치 도우미는 정확한 requirements.lock을 설치한다. npm 최초 설치는 캐시 쓰기 EROFS로 실패했고, 동일한 `npm install --save-dev --save-exact --ignore-scripts --no-audit --no-fund @electric-sql/pglite-socket` 명령을 승인된 escalation으로 재실행해 RC=0을 얻었다. 시스템 apt/daemon/전역 설정이나 Hermes/전역 인터프리터 패키지를 변경하지 않았다.

주요 고정 버전: FastAPI 0.163.1, Starlette 1.10.0, Uvicorn 0.54.0, PyJWT 2.15.1, cryptography 50.0.2, psycopg/psycopg-binary 3.3.9, LangGraph 1.2.22/checkpoint 4.3.2, pytest 9.2.0, pglast 8.8, PGlite 0.5.16/socket 0.2.19. Python/Node 외 나머지는 backend lock 파일에 고정했다.

## 파일과 경계

[artifacts.json](artifacts.json)에 정확한 새/수정 파일과 SHA256을 기록한다. 핵심은 app/api.py, auth.py, durable.py, service.py, cli.py, core/graph.py의 persisted_plan_id seam, 추가 migration 002, HTTP/JWT 테스트, bounded 검증 스크립트, lock, .env.example, .gitignore, README/STATE, Stage A 문서/증거다. 과거 Step1 manifest는 당시 스냅샷이므로 Stage A에서 변경한 graph.py 등의 현재 hash와 달라지는 것이 정상이다. 과거 manifest를 갱신하지 않았다.

현재 omw recall은 registry SQLite 접근 오류로 실패해 위키 내용을 구현 근거로 사용하지 않았다. 구현은 제공된 CONTINUATION_PLAN/CONTRACTS/STATE/core와 설치된/공식 1차 문서에 근거한다. primary references: [FastAPI JWT](https://fastapi.tiangolo.com/tutorial/security/oauth2-jwt/), [PyJWT](https://pyjwt.readthedocs.io/en/stable/usage.html), [psycopg transactions](https://www.psycopg.org/psycopg3/docs/basic/transactions.html), [PGlite socket](https://pglite.dev/docs/pglite-socket), Step1에서 확인한 LangGraph 문서/설치 소스.

## 미실행과 외부 차단 사항

원격 Supabase migration·실제 TLS DSN/JWKS 연결·JWT 성공·실제 SaaS·LLM·프런트엔드·배포는 수행하지 않았다. project DB host와 보안 credential 주입, DB role 권한/CA, Supabase issuer/JWKS 및 auth.users/app_metadata 역할/소유권 provisioning이 필요하다. credential을 채팅에 붙여넣도록 요청하지 않는다.

DB sandbox의 영속성/동시성 검증과 production-ready 배포 인증은 서로 다르다. 원격 네트워크 exactly-once, 관리자의 DDL까지 막는 audit 불변성, 실패한 rollback 자동 이어하기, DB 전체 장애 중 오류 저장은 보장하지 않는다. 다음은 부모가 이 후보를 독립 QA하는 단계이며 이 세션은 Stage A 경계에서 종료한다.
