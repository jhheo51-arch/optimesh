# Stage A bounded repair-1 — B1 / N1

2026-11-15. 부모가 지정한 두 정책 수정만 한 번의 correction batch로 적용했다. candidate-1의 [독립 FAIL 보고](../stage-a-qa/run-1/REPORT.md)와 verdict.json은 변경하지 않았다. 아래 결과는 생산자의 수정 후 검사이며 **독립 QA 승인 또는 candidate-2 생성이 아니다**. 다음 트리거는 부모의 candidate-2 생성 및 재검증이다.

## 변경한 동작과 정확한 위치

| 파일·현재 줄 | 변경 |
| --- | --- |
| backend/app/auth.py:82–84 | app_metadata가 dict인 경우만 역할을 추출한다. 정확한 문자열 PM/DEV/ADMIN만 인정하고 나머지는 권한 없음(None)으로 정규화한다. user_metadata/body로 대체하지 않는다. |
| backend/app/api.py:106–110 | JWT 검증 결과를 받은 API identity 경계에서 역할 없음은 정제된 403 role_not_authorized로 거부한다. 모든 업무 endpoint에 적용되며 DB service 호출 전이다. 기존 401/403 오류 형상은 유지한다. |
| backend/app/durable.py:238–241 | 공통 _check_claim: authoritative phase/token 불일치는 claim_fenced, 일치하더라도 lease_until <= 현재 시각이면 claim_expired. 거부 자체는 DB를 변경하지 않는다. |
| backend/app/durable.py:247–260 | apply의 attempted marker 트랜잭션과 자원 변경 트랜잭션 각각에서 workspace 잠금 아래 공통 검사를 호출한다. 만료 claim은 marker/resource/receipt/audit/lease를 바꾸거나 묵시 갱신하지 않는다. 유효 claim 갱신은 유지한다. |
| backend/app/durable.py:303–310 | finish도 동일 검사를 감사/완료 상태 변경 전에 수행한다. 만료된 실행/rollback claim으로 감사 완료를 허용하지 않는다. |
| backend/tests/test_stage_a_repair_1.py:47 | local/실제 RSA 비대칭 JWT fixture × 네 endpoint × 12개 metadata/role 오류 형상. user_metadata와 body의 ADMIN이 잘못된 서버 역할을 보완하지 못함을 확인한다. HTTP 오류 정제 및 DB 모든 관련 테이블 불변을 검사한다. |
| backend/tests/test_stage_a_repair_1.py:94,107,117 | 실행/rollback 각각에서 만료 직전·정확한 경계 거부, apply/finish 무변경, 정상 갱신, marker 이후 만료의 두 번째 검사 검증. |
| docs/stage-a/API_HANDOFF.md:43,45,67,134 | 읽기를 포함한 strict role, strict expiry 및 candidate-1 FAIL 이력을 명확히 했다. README.md:5,31 / STATE.md:5,31도 같은 현재 상태를 반영한다. |

[changes.diff](evidence/changes.diff)에 기존 여섯 파일의 정확한 unified diff가 있다. api.py의 원본은 알려진 경계 수정의 정확한 역변환으로 재구성한 뒤 candidate-1 원본 SHA256과 일치함을 검사했다. 나머지 원본은 수정 전 사본이다. 기존 producer 테스트는 수정하지 않고 새 집중 테스트 파일만 추가했다.

B1은 기존 read 정책과 QA 정책의 모호함이었다. 교차 tenant 접근이나 권한 승격을 입증한 것으로 표현하지 않는다. 부모가 고른 정책에 따라 **모든 업무 endpoint에서 허용 역할이 필요**하다. 암호 검증기의 None 표현은 내부 파싱 결과일 뿐 업무 접근 허용을 뜻하지 않는다. 소유권과 PM notion / DEV github+supabase / ADMIN 전체 범위는 유지한다.

N1도 원래 recover-triggered fencing 의미에서 중복 실행을 입증한 결과는 아니었다. 이제 recover 전이라도 만료 claim은 apply/finish에서 거부한다. phase/token/lease를 같은 잠금/트랜잭션에서 검사하며 phase/token 불일치는 기존 claim_fenced, 유효 token의 만료는 claim_expired로 구분한다. 만료 검사 자체는 새 status·자동 fencing·재시도를 만들지 않는다. 이후 recover가 기존 UNKNOWN/fencing/무재생 절차를 수행한다. 공개 FAILED enum이나 broad retry는 추가하지 않았다.

## 실제 RED / GREEN / 검증 (모두 새 증거)

| 실행 | 실제 결과 | 원문 |
| --- | --- | --- |
| 수정 전 집중 RED | **42 failed, 66 passed**, 13 warnings, RC=1 | evidence/r01-focused-red.txt |
| 수정 후 집중 GREEN | **108 passed**, 13 warnings, 3.84s, RC=0 | evidence/r02-focused-green.txt |
| 수정 후 기존 전체 회귀 1회 | **98 passed**, 13 warnings, 3.28s, RC=0 | evidence/r03-existing-regression.txt |
| 변경 없는 원본 QA 1회 | **10 passed**, 13 warnings, 0.63s, RC=0 | evidence/r04-original-qa.txt |
| 실제 loopback uvicorn restart/rollback 1회 | 부분 55→60→재시작→중복 없음→55/audit2, 전체 55→100→55/audit10; 거부 경로 통과, RC=0 | evidence/r05-loopback-restart.txt |
| durable SQL 경로 검사 1회 | **8 checks** + psycopg/실제 LangGraph 55→100→서비스 재구성→55/audit10, probe와 Node RC=0 | evidence/r06-postgres-sql-wire.txt |

GREEN pytest 합계 **216개**는 집중108 + 기존98 + QA10의 별도 실행 합계다. 단일 전체 실행 수치가 아니다. 원본 QA의 네 역할 사례와 lease 사례를 포함한 10개 모두를 그대로 재실행했다. 각 pytest의 13개 경고는 기존 langsmith/Python 3.14 deprecation이며 숨기지 않았다.

RED에서 pytest가 fixture의 임시 local JWT 표현을 출력한 42개 줄만 가렸다. 명령·실패 assertion·수치·반환 코드는 유지했으며 첫 줄에 후처리 내용을 표시했다. 이는 새 repair 증거의 보안 정제이고 과거 증거 수정이 아니다. 실제 사용자 credential은 없었다. 이후 fixture repr은 credential을 노출하지 않게 했다. 전체 JWT literal이 남아 있지 않음을 확인했다.

모든 실행 명령·cwd·시간·출력·RC는 위 원문에 있다. recorder는 새 label을 exclusive create하여 과거 증거를 덮어쓰지 않는다. 실행은 다음 명령들로 이루어졌다(프로젝트 루트):

```bash
backend/.venv/bin/python docs/stage-a-repair-1/record.py r01-focused-red .venv/bin/python -m pytest tests/test_stage_a_repair_1.py -q
# 한 번의 소스 수정 후:
backend/.venv/bin/python docs/stage-a-repair-1/record.py r02-focused-green .venv/bin/python -m pytest tests/test_stage_a_repair_1.py -q
backend/.venv/bin/python docs/stage-a-repair-1/verify.py
```

과거 label은 재사용하지 않는다. verify.py는 기존 회귀·원본 QA·HTTP·SQL을 각각 한 번 실행해 각 RC를 보존하고 하나라도 실패하면 1로 종료한다. 원본 QA는 PYTHONDONTWRITEBYTECODE=1, no cacheprovider, importlib 모드로 읽기 실행했으며 QA 경로에 파일을 만들지 않았다. 설치·원격 접속·새 에이전트는 없었다.

## 보존과 새 manifest

[evidence/integrity.json](evidence/integrity.json): 보호 대상 **148개 hash 동일**, Step1/StageA 과거 증거 및 QA 디렉터리의 파일 목록도 동일하다. CONTRACTS, 모든 migration(001 포함), locks, .gitignore, 원본 producer artifacts.json, 부모 candidate-1, QA REPORT/verdict/test 모두 보존했다. candidate-1 67개 항목 중 현재 달라진 것은 승인된 auth.py/api.py/durable.py/API_HANDOFF/README/STATE 여섯 파일뿐이다. 집중 테스트와 repair 문서/도우미/증거는 새 파일이다.

새 [artifacts.json](artifacts.json)은 원본 producer manifest와 부모 candidate-1 경로/hash를 lineage로 포함하고, 수정 파일 목록·현재 소스 hash·새 repair 파일 hash를 담는다. 부모 소유 candidate-2를 생성하거나 기존 producer manifest를 덮어쓰지 않았다.

## 남은 한계와 경계

두 수정의 로컬 검사에 미해결 실패는 없다. 그러나 candidate-1 FAIL을 PASS로 다시 쓰지 않으며 독립 재승인은 부모/QA가 결정한다. N2(실패/중단 rollback 자동 이어하기 없음)는 그대로다. live Supabase JWT/JWKS/verify-full DB 연결·실제 PostgreSQL 다중 세션·원격 배포는 미실행이다. SQL probe는 기존대로 단일 비TLS loopback 연결 재사용이며 production TLS/다중 세션의 대체물이 아니다. 원격 exactly-once와 DB 관리자까지 막는 audit 불변성을 주장하지 않는다. LLM/SaaS/UI/추가 단계는 시작하지 않았다.
