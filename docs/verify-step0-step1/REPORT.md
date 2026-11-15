# 최초 계약~프롬프트 1 재검증 및 일일 종료

검증 시각: 2026-11-15 22:54 KST 이후. 검증자: TED(부모 오케스트레이터). 범위는 프롬프트 0 계약 고정/디렉터리 준비 및 프롬프트 1 DB·TypedDict·LangGraph·점수 계산이다. 신규 기능 구현/수리는 수행하지 않았다. 이 기록은 후속 Stage B 전체 수락, 실제 Supabase 적용, PDF의 시장·경쟁사 주장 팩트체크가 아니다.

## 판정

**프롬프트 0 준비 및 프롬프트 1 명시적 구현 요구: 로컬 검증 PASS.**

현재 파일에 대해 최초 Step 1 테스트를 다시 실행한 결과다. 최초 배포 당시 파일과 현재 전체 트리가 동일하다고 주장하지 않는다. 기존 Step 1 원시 증거는 덮어쓰지 않았다.

| 요구 | 소스/증거 | 확인 |
|---|---|---|
| 프로젝트 경로/디렉터리 | `/home/jhheo51/projects/optimesh`, backend/, frontend/, supabase/migrations/ | 존재 |
| 사용자 3대 계약 고정 | CONTRACTS.json | 스택/테이블/enum/4개 POST 경로 보존. 프롬프트 0은 계약·준비 단계이며 당시 4개 REST API 전체 구현을 요구한 것은 아님 |
| 3개 테이블 DDL | supabase/migrations/001_init_optimesh.sql | 정확한 열·enum, UUID/FK/JSONB/제약, RLS·토큰 열 제한·감사 변경 방지. 원래 Step 1 해시와 동일 |
| UniversalAgentState | backend/app/core/state.py | TypedDict, context/plan/approval/actor/snapshot/results/audit/errors. 원래 해시 동일 |
| LangGraph | backend/app/core/graph.py | StateGraph + MemorySaver, context_retriever→action_planner→executor→verifier_and_logger; callable tool_executor를 executor 노드에 등록하여 interrupt_before=["executor"] 유지 |
| 점수 | backend/app/core/health.py | raw=100-(Critical*15+Medium*5+Low*1), display만0~100 제한; 잘못된 count 거부. 원래 해시 동일 |
| 역할/재현 안내 | docs/STEP1_IMPLEMENTED.md | 최초 구현·테스트·한계 문서 보존 |

## 이번 실제 재실행

증거 디렉터리: `docs/verify-step0-step1/run-20261115-225427/`.

- `.venv/bin/python -m pytest -p no:cacheprovider -q tests/test_score_state.py tests/test_graph.py tests/test_schema.py`: **43 passed, 13 warnings**, RC0.
- `.venv/bin/python demo.py`: RC0. PENDING에서 next=["executor"], 쓰기0; 선택1건55→60; 전체5건55→100; 반복 재개 시 추가 쓰기 없음.
- `node verify_sql.mjs`: **14 checks PASS**, RC0. 격리 PGlite에서 DDL 실행·소유자 격리·익명 차단·토큰 조회 차단·감사 INSERT/변경 금지·enum/CHECK/FK 확인.
- 모든 명령 cwd는 backend/. stdout/stderr 직접 캡처 및 실제 반환코드는 해당 디렉터리 results.json과 *.stdout/*.stderr에 보존했다. 실행 스크립트는 상위 run_review.py.
- 경고13개는 LangSmith의 Python3.14 asyncio.iscoroutinefunction deprecation. 실패는 아니지만 제거했다고 주장하지 않는다. Python3.11의 별도 실행 호환성은 이번에 검증하지 않았다.

## 원본/현재 구분

기존 Step 1 artifacts.txt와 현재 파일을 SHA256으로 비교했다. 현재 후속 개발 때문에 .gitignore, README.md, STATE.md, graph.py, backend package/lock/pyproject/requirements.lock이 최초 해시와 다르다. graph의 현행 선택적 persisted_plan_id seam은 후속 DB plan UUID 연결용이며 기존 interrupt 계약은 유지한다. 나머지 차이는 후속 개발의 현재 파일 상태라는 의미이며 과거 파일을 복구하거나 변경 이력을 만들어내지 않았다. 모든 비교 행은 results.json에 있다. migration001/상태·점수·Sandbox/원래3개 테스트/SQL검증 스크립트와 원시 Step1 증거는 원래 해시와 일치한다.

## Step 1의 명시적 한계

- MemorySaver/기본 Sandbox는 메모리 기반이며 재시작·운영 다중 프로세스 exactly-once 보장이 아니다.
- TypedDict/actor 형식 검사는 인증이 아니다. 신뢰된 호스트용 graph.update_state를 외부 사용자에게 직접 노출하면 안 된다.
- Step 1은 rollback snapshot과 읽기 재검증/감사 기반이며 실제 SaaS 복구·영속 인증/API/UI/LLM 전체 구현과 별개다.
- encrypted_token은 보관 열이며 Step 1 자체가 키관리/암호화를 구현한 것은 아니다.
- PGlite는 격리 PostgreSQL-WASM 검증이다. 실제 Supabase auth/JWT/PostgREST/운영 TLS 배포 성공으로 세지 않는다.
- 감사 변경 방어는 테이블/트리거를 변경할 수 있는 소유자·슈퍼유저까지 막는 불변 저장소가 아니다.

## 오늘 종료/후속 상태

사용자 지시에 따라 Stage B QA를 interrupt로 중단하고 증거/소유 프로세스 종료 기록만 보존하도록 지시했다. backend 제작·frontend 제작·독립 QA 세션 모두 idle, pending permission0을 직접 조회했다. 독립 QA의 `docs/stage-b-qa/run-1/PAUSED.md`를 확인했다. **PARTIAL/PAUSED, 최종 독립 수락 없음.** 새 개발·수리·추가 테스트는 자동 시작하지 않는다.

중단 기록에는 승인 Dialog를 Escape로 닫은 뒤 승인 버튼으로 포커스가 돌아오지 않은 관측이 있다. 다음 rollback false 행은 그 전 단계 미진행에 따른 의존성 차단이며 별도 rollback 결함으로 세지 않는다. 이번 범위인 프롬프트1 판정과 구분하고 다음 작업으로 보류했다. 이 브라우저 관측의 추가 재현/수리는 하지 않았다.

## GitHub 별도 저장소 제안 (미실행)

- 프로젝트 경로에는 .git이 없으며 Git 저장소가 아직 초기화되지 않았다. GitHub CLI는 jhheo51-arch 계정 인증 상태를 확인했다. Git init/commit/remote 생성/push는 수행하지 않았다.
- 제안: 독립 private 저장소 `optimesh` 하나에서 backend/frontend/migrations/계약/테스트/정제된 상태 문서를 함께 관리한다. main 및 후속작업 branch로 검증 상태를 구분하고 프로젝트 단계별 커밋/태그는 실제 저장한 스냅샷에만 붙인다.
- 현재 전체 소스에는 Step1 이후 코드도 있으므로 이를 최초 Step1 당시 코드인 것처럼 태그하거나 역사적 커밋을 합성하지 않는다. 초기 업로드는 '현재 체크포인트, Step1 검증 PASS/StageB QA PAUSED'로 명시하거나 실제 Step1 범위만 별도 검토한 스냅샷으로 분리한다.
- 업로드 전 explicit source allowlist/secret scan 필요. .env/토큰/키/로컬DB/개인 PDF·세션/원시 QA로그·fixture·브라우저 프로필·cache/.venv/node_modules/.next 제외. 예제 env는 placeholder만. private이라는 이유로 비밀 업로드를 허용하지 않는다.
- 저장소 생성·공개 범위·업로드는 사용자 결정 이후 별도 수행한다. 오늘은 제안만 한다.

공식 참고: GitHub Docs 'Creating a new repository', 'Removing sensitive data from a repository'.
