# Step 1 구현·실행 기록

2026-11-15 실행 기준. 기존 STEP1_READINESS.md의 ‘구현 전/미실행’ 설명은 과거 준비 기록이며, 현재 상태는 이 문서와 STATE.md가 대체한다. CONTRACTS.json 및 원문 추출본, 구현 브리프는 변경하지 않았다.

## 구현 범위

- migration: 계약의 정확한 3개 테이블·열·enum을 유지한다. UUID PK/FK, timestamptz 기본값, JSONB 형상, 점수 CHECK, 조회 인덱스, workspace updated_at 트리거를 제공한다.
- TypedDict: 컨텍스트·리소스·Diff·상태·선택 ID·actor·snapshot·결과·audit·errors를 분리했다. TypedDict는 런타임 인증/검증 프레임워크가 아니다.
- 그래프: context_retriever → action_planner → executor → verifier_and_logger → END. **함수 tool_executor를 노드 executor에 등록**하며 interrupt_before=["executor"]를 보존했다.
- 주입 가능한 MetadataRepository와 Planner Protocol, 실제 동작하는 결정론적 Sandbox/RulePlanner를 제공한다. RulePlanner는 프롬프트의 의미를 추론하지 않고 모든 미해결 sandbox 문제를 제안한다.
- score.raw = 100 - (Critical × 15 + Medium × 5 + Low). score.display만 0..100으로 제한한다. (2,3,0) → 55, (0,0,0) → 100, (10,0,0) → raw -50/display 0. 음수·실수·bool·문자 등 count는 거부한다.

## 설치 및 재현

일반적인 Python 3.11+ 환경에서는 프로젝트 루트에서 실행한다. 실제 검증 환경은 Python 3.14.4, Node v22.22.1이며 다른 Python 버전에서의 실행은 검증하지 않았다. requirements.lock은 전이 의존성까지 정확한 설치 버전을 고정한다. Node는 SQL WASM 검증용이다.

```bash
python3 -m venv backend/.venv
backend/.venv/bin/python -m pip install -r backend/requirements.lock
cd backend
npm ci --ignore-scripts --no-audit --no-fund
.venv/bin/python -m pytest -q
.venv/bin/python demo.py
node verify_sql.mjs
```

이번 호스트에서는 첫 venv 명령이 ensurepip 부재로 RC=1이었다. apt나 시스템 설정을 변경하지 않고, 해당 명령이 생성한 프로젝트 venv를 대상으로 이미 설치된 pip의 --python 옵션을 사용했다. 전역/Hermes 인터프리터에는 패키지를 설치하지 않았다. 실제 설치 명령(RC=0):

```bash
/home/jhheo51/.local/share/oh-my-wiki/venv/bin/pip --python backend/.venv/bin/python install langgraph pytest pglast
cd backend
npm install --save-dev --save-exact --ignore-scripts --no-audit --no-fund @electric-sql/pglite
```

해당 호스트에서 lock 재설치가 필요하면 프로젝트 루트에서 다음 명령을 사용한다. 다른 호스트에서는 사용 가능한 pip 실행 파일로 대체한다.

```bash
/home/jhheo51/.local/share/oh-my-wiki/venv/bin/pip --python backend/.venv/bin/python install -r backend/requirements.lock
```

버전: LangGraph 1.2.22, checkpoint 4.3.2, pytest 9.2.0, pglast 8.8, PGlite 0.5.16/PostgreSQL 18.6 WASM. Python 패키지 전체는 backend/requirements.lock, SQL 도구는 backend/package-lock.json에 고정했다.

## 실제 TDD 및 실행 증거

모든 증거 파일은 docs/evidence/step1/에 있으며 실행 UTC·cwd·정확한 명령·stdout/stderr·반환 코드를 포함한다. backend/record.py는 명령을 직접 실행하며 예상 결과를 합성하지 않는다.

| 증거 | 실제 관측 결과 |
| --- | --- |
| 01-score-state-red.txt | 없는 health 모듈로 수집 오류, RC=2 |
| 02-score-state-green.txt | 19 passed, RC=0 |
| 03-graph-red.txt | 없는 graph 모듈로 수집 오류, RC=2 |
| 04-graph-green.txt | 16 passed, RC=0 |
| 05-schema-red.txt | 없는 migration으로 3 failed, RC=1 |
| 06-schema-green.txt | SQL AST 구조 검사 3 passed, RC=0 |
| 09-side-effect-red.txt | 변경 후 예외의 actual 필드 누락: 1 failed/19 passed, RC=1 |
| 10-side-effect-green.txt | 예외 때도 재조회하도록 수정: 20 passed, RC=0 |
| 14-final-suite.txt | **43 passed, 13 warnings in 0.46s**, RC=0 |
| 12-final-demo.txt | 부분 55→60, 전체 55→100, 반복 재개 추가 쓰기 없음, RC=0 |
| 15-final-sql-runtime.txt | **14 SQL 런타임 checks PASS**, RC=0 |
| 13-environment.txt | 도구 발견·버전·설치된 compile API·원본 SHA256, RC=0 |

최종 pytest 세부 수: 상태/점수 20, 그래프 20, SQL AST 3. 의존성 langsmith가 Python 3.14의 asyncio.iscoroutinefunction deprecation 경고 13개를 발생시킨다. 경고를 숨기지 않았다. 초기 GREEN 기록과 최종 테스트 수가 다른 것은 이후 실패 경로 및 Low 산식 테스트를 추가했기 때문이다.

증거 재생성은 backend에서 예를 들어 다음과 같이 실행한다. 기존 증거를 보존하려면 새로운 label을 사용한다.

```bash
.venv/bin/python record.py local-tests .venv/bin/python -m pytest -q
.venv/bin/python record.py local-demo .venv/bin/python demo.py
.venv/bin/python record.py local-sql node verify_sql.mjs
```

## 승인과 오류 처리

첫 invoke는 PENDING, next=("executor",), 쓰기 0건, rollback_snapshot=None, audit=[]로 멈춘다. 동일한 thread_id에 대해 update_state로 status=APPROVED, approved_item_ids, actor의 UUID/role을 설정한 뒤 invoke(None, config)로 재개한다. demo.py가 실행 예제다. dynamic interrupt의 Command(resume=...)는 사용하지 않는다.

초기 입력의 승인·스냅샷·감사는 초기화한다. 승인 없는 재개, 빈/중복/알 수 없는 선택 ID, 잘못된 actor 역할/UUID, 변조된 계획/워크스페이스/plan_id, 재사용 초기 입력을 거부한다. UUID 형식과 PM/DEV/ADMIN enum만 검증하며 **이는 인증이 아니다**. 세 역할 모두 sandbox에서 같은 승인 권한을 갖는다. 서버에서 실제 로그인 사용자·워크스페이스 소유권·역할 정책을 검증할 API가 후속 단계에 필요하다. Python graph/update_state 인터페이스는 신뢰된 호스트 전용이며 외부 사용자에게 직접 노출하면 안 된다.

선택 항목의 현재 값을 모두 읽은 다음 첫 쓰기를 수행한다. 스냅샷은 계획 시점이 아닌 실행 직전 값이며 비선택 항목은 보존된다. 스냅샷 획득 실패는 전체 쓰기를 중단한다. 실행 항목별 예외를 기록하고 나머지 선택 항목을 계속 시도한다. 쓰기 후에는 성공·예외 여부와 무관하게 실제 상태를 재조회한다. 변경 후 timeout이 발생해도 실제 값은 기록하고 EXECUTION_FAILED로 남긴다. 정상 쓰기와 재조회가 일치하면 SUCCESS, 불일치/재조회 실패는 VERIFICATION_FAILED다.

모든 선택 실행·재조회·감사 저장이 성공한 경우만 EXECUTED다. 실패 상태 enum을 새로 만들지 않고 APPROVED를 유지하며 errors와 항목별 결과로 실패를 표시한다. snapshot 실패는 실행 자체가 없으므로 실행 감사도 없다. audit 저장 실패 시 state.audit는 생성된 감사 후보이며 저장 증거가 아니고 errors에 persistence 실패가 남는다. snapshot/receipt 및 ledger는 메모리에만 있다.

## SQL 검증 수준과 권한

psql/postgres/initdb/docker를 발견하지 못했다. pglast AST 검사는 문법과 구조만 검사한다. 추가로 verify_sql.mjs가 **격리된 PGlite 메모리 DB**에서 실제 migration 및 14개 권한/제약 검사를 실행했다. 이 스크립트는 Supabase auth.users·auth.uid()·역할을 로컬 대체물로 구성한다. JWT를 검증하지 않는다. 실제 Supabase, PostgREST, 확장/배포 환경에서의 검증이나 원격 마이그레이션 적용은 수행하지 않았다.

authenticated는 자기 workspace/plan/audit만 SELECT할 수 있고 클라이언트 write policy는 없다. workspaces는 encrypted_token을 제외한 열에만 SELECT 권한을 주므로 token과 SELECT *는 거부된다. anon에는 권한이 없다. service_role은 신뢰된 서버 역할로 token 읽기 및 workspace/plan 쓰기, audit SELECT/INSERT를 허용한다. Supabase의 해당 역할이 BYPASSRLS라는 전제이며 클라이언트에 키를 노출하면 안 된다. encrypted_token은 암호문 보관 열일 뿐 암호화/KMS 구현은 이번 범위에 없다.

audit UPDATE/DELETE/TRUNCATE 권한을 제한하고 트리거로 통상 DML도 거부한다. FK RESTRICT가 부모 삭제를 통한 감사 유실을 차단한다. **소유자·슈퍼유저는 트리거나 테이블을 변경/삭제할 수 있으므로 superuser-proof 불변 저장소가 아니다.** 신뢰된 서버의 허위 INSERT까지 방지하는 인증 체계도 아니다. pglast가 아닌 런타임 검사에서 token 조회 거부, 소유자 격리, 익명 거부, 서버 INSERT 허용, 감사 변경 거부, CHECK/FK를 확인했다.

## 한계와 다음 단계

MemorySaver는 재시작 시 체크포인트를 잃는다. sandbox의 자원·감사·소비 ledger는 단일 프로세스 비영속 메모리다. 하나의 Sandbox 인스턴스는 하나의 공유 자원 집합이며 다중 workspace DB 저장소가 아니다. 잠금과 소비 표시는 동일 그래프 인스턴스의 반복 실행을 차단하는 방어이며 production exactly-once 보장이 아니다. 실패한 실행은 자동 재시도하지 않는다.

스냅샷은 쓰기 전에 메모리에서 확보되지만 durable DB commit은 하지 않는다. 프로세스 중단 시 복구, 멀티프로세스 동시 실행, 원자적 쓰기+감사 저장, 외부 변경과의 경쟁/낡은 Diff 충돌, idempotency key, durable checkpoint가 후속 통합 과제다. 스냅샷은 최신 값을 보관하지만 낡은 계획의 쓰기를 자동 차단하지 않는다.

REST API·프런트엔드·LLM·실제 SaaS·DB repository 연결·자동 롤백은 구현하지 않았다. Step 1은 롤백 스냅샷만 제공하며 rollback helper는 선택 범위였다. 다음 단계는 서버 인증·역할별 인가 및 durable DB repository/checkpointer/idempotency 설계를 먼저 확정한 뒤 고정된 API 계약을 연결하는 것이다.

## 근거와 원본 보존

계약은 CONTRACTS.json, docs/master-blueprint.extracted.txt pp.2–4, STEP1_IMPLEMENTATION_BRIEF.md에 따른다. 노드명 충돌은 브리프의 안전 기본값에 따라 executor를 유지했다. 정적 breakpoint의 checkpointer·동일 thread_id·None 재개 방식은 [공식 interrupts 문서](https://docs.langchain.com/oss/python/langgraph/interrupts), [StateGraph 레퍼런스](https://reference.langchain.com/python/langgraph/graphs)와 실제 설치된 StateGraph.compile 소스를 확인했다. LangGraph API 소스 위치와 시그니처는 환경 증거에 있다.

omw find "optimesh Step1" --limit 5는 sqlite3.OperationalError: unable to open database file, RC=1로 실패해 위키 내용은 근거로 사용하지 않았다. 전역 위키 설정은 변경하지 않았다. 프로젝트는 .git이 없어 git status는 RC=128이었다. 변경 산출물 목록과 SHA256은 docs/evidence/step1/artifacts.txt에 기록한다. 원래 .gitkeep들은 보존했다.
