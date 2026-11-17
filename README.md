# OptiMesh (옵티메시)

범용 SaaS 메타데이터 오퍼레이터: Diagnose → Plan → Approve → Execute & Verify → Rollback.

**현재 방향(2026-11-16 사용자 정정): Jira Cloud + Confluence Cloud를 중심으로 프로젝트 담당자·업무·문서의 운영 정책을 점검하고 승인된 변경만 실행하는 본제품(1) + Salesforce CRM 직무 역량을 입증하는 응용(+1). 최종 제출 전 네이버웍스 연동 필수.** 기존 벤치마킹 루프를 유지하며 회사 맞춤 CRM 전용 제품으로 바꾸지 않는다. 현대오토에버 목표는 **신입공채**이며 별도 경력공고의 3년 요건을 적용하지 않는다. **작업 전 [프로젝트 방향성·분석틀·1+1 결정](docs/PROJECT_DIRECTION.md)을 먼저 읽는다.** Jira/Confluence/Salesforce/NAVER WORKS 신규 연동은 아직 미구현이다. Web을 유지하는 [얇은 운영 CLI 설계](docs/CLI_DESIGN.md)도 기록했으나 현재 CLI에는 초기화·서버 기동만 있다. 이번 Step2는 이 로드맵 전체의 구현이 아니다.

**최신: 프롬프트3 / Step3 frontend LOCAL PASS(2026-11-17).** 3단 대시보드·SaaS/위험도/JSON Diff·부분 승인·화면 내 Reject·검증된 Mock 역할 전환·관찰 메타데이터/서버 감사·수동 롤백을 구현했다. 최초 독립 FAIL3건은 보존하고 한정 수리 후 별도 후보를 재수락했다. 프런트35/타입/빌드, backend447/SQL14 회귀, 원래 독립5·신규49·브라우저 canonical36을 각각 확인했다(합산 고유 수 아님). PM55→60→55, DEV55→95→55, ADMIN55→100→55와 확정 부분 실패의 UI 복구를 실제 로컬 DB/브라우저에서 검증했다. [Step3 최종 수락·한계](docs/step3/ACCEPTANCE.md), [독립 전체 재검증](docs/step3/QA_RECHECK.md), [초기 FAIL](docs/step3/QA_REPORT.md)을 참조한다. 서버4POST·역할 범위·브랜치 삭제 차단은 유지한다.

**이전: 프롬프트2 / Step2 backend LOCAL PASS(2026-11-16).** 실제 추상 어댑터5메서드, GitHub GH-01 REST, 진단 전용 GH-02, token-free-SaaS Mock **55→100→55**, 계약4POST routes를 구현했다. **사용자 결정대로 브랜치 삭제·복원은 차단**한다. 기존275·Step2 172, 별도 독립51·보안10, SQL14·실제 HTTP9 흐름이 통과했다. 프런트 unit10·타입도 확인했다. 최초 페이지 누락 FAIL은 보존하고 제한 수리 후 독립 재검증했다. [현재 최종 수락·제약](docs/step2/ACCEPTANCE.md)과 [독립 재검증](docs/step2/QA_RECHECK.md)을 참조한다. [프롬프트2 전 점검](docs/PROMPT2_READINESS.md)은 역사 기록이다.

현재는 **개발 체크포인트**다. Step2 backend와 Step3 frontend의 명시 범위만 각각 로컬 수락했다. **과거 Stage B 결합 QA와 전체 제품은 PARTIAL/PAUSED이며 출시 판정은 아니다.** 새 Step3의 Dialog 포커스 검증 PASS는 과거 실패 증거를 지우거나 당시 전체 gate를 해제하지 않는다. 실제 SaaS·Supabase 인증·live LLM 연결/배포는 미실행이다. 요청창은 현재 규칙 기반이며, 메타데이터/감사는 관찰된 현재 컨텍스트·응답 기반이다. Reject는 화면 검토 거절이고 서버 PENDING을 유지한다. [현재 체크포인트·업로드 범위](docs/CHECKPOINT.md)를 확인한다.

실제 FastAPI 4개 endpoint, 검증된 identity 기반 소유권/역할 범위, 영속 계획·선택 영수증·감사·sandbox 자원, 실행 전 snapshot commit, 재시작 fencing, rollback을 제공한다. LangGraph StateGraph + MemorySaver와 `executor` 노드/`tool_executor` 함수 매핑을 유지한다.

[API 인계·복구·외부 설정](docs/stage-a/API_HANDOFF.md), [OpenAPI](docs/stage-a/openapi.json), [실행 보고·원문 증거](docs/stage-a/EXECUTION_REPORT.md)를 참조한다. 기존 Step 1의 미구현 목록은 과거 기록이며 현재 상태는 Stage A 문서와 STATE.md가 대체한다. `CONTRACTS.json`, `001` migration과 과거 Step 1 증거/manifest는 보존했다.

일반 환경의 설치와 명시적 local quick start:

```bash
python3 -m venv backend/.venv
backend/.venv/bin/python -m pip install -r backend/requirements.lock
cd backend
npm ci --ignore-scripts --no-audit --no-fund
.venv/bin/python -m app.cli --local-dir .data init
.venv/bin/python -m app.cli --local-dir .data serve --port 8000
```

로컬 서버는 loopback에만 bind한다. token/secret은 `.data/`의 private 파일에 저장하며 출력하지 않는다. 실제 HTTP 호출 예와 ensurepip 없는 호스트의 기존 pip workaround는 인계 문서에 있다. production은 환경변수를 명시적으로 설정해야 하며 인증 없는 자동 fallback은 없다. `.env.example`은 placeholder만 포함하고 자동 로드되지 않는다.

## 아래는 초기 Stage A·Repair 역사 기록

초기 Stage A 시점의 검증 기록은 다음과 같다(최신 체크포인트의 전체 수락 판정이 아님): 기존 pytest 43개 + 신규 55개, 총 98개 분리 통과(각 실행 13개 dependency warning), 실제 uvicorn 재시작 HTTP, 부분 55→60→55 및 전체 55→100→55다. 격리 PGlite의 기존 SQL 14개 + 추가 8개 검사와 psycopg/LangGraph 저장·복구 흐름을 통과했다. PGlite wire 검증은 단일 비TLS 연결 재사용 제한이며 실패한 초기 실험도 증거에 남겼다.

```bash
# backend cwd; label은 매번 새 이름
.venv/bin/python scripts/stage_a_verify.py review-new-label
```

SQLite는 dev/test fallback이다. Production 저장소는 psycopg/Supabase PostgreSQL과 verify-full TLS를 대상으로 하지만 현재 credential/target이 없어 실제 원격 연결·migration·배포는 미실행이다. MemorySaver 자체는 비영속이며 DB의 정확한 원본 계획으로 런타임을 재구성한다. 원격 exactly-once나 DB 관리자까지 막는 감사 불변성을 보장하지 않는다. LLM·실제 SaaS·프런트엔드는 다음 단계이며 이 Stage A에서는 구현하지 않았다.

Repair-1은 scan/plan을 포함한 모든 업무 endpoint에서 서버 관리 PM/DEV/ADMIN 역할을 필수로 하고, 역할 누락·잘못된 metadata는 DB 호출 전에 거부한다. 실행·rollback apply의 각 트랜잭션 및 finish는 잠금 아래 token/phase/lease를 검사하며 만료 claim을 쓰거나 묵시 갱신하지 않는다. 소유권·자원 범위와 기존 recover/fencing/무재생 정책은 유지한다.

이번 제한된 재검증: 집중 108개, 기존 회귀 98개, 수정하지 않은 원본 QA 10개가 각각 통과했다. HTTP 재시작/복구 1회와 PGlite 8개 검사+psycopg 흐름도 통과했다. 이는 부모의 독립 재승인이나 Supabase live 검증을 뜻하지 않는다. [수정·실행·제약 보고](docs/stage-a-repair-1/REPORT.md)를 참조한다.
