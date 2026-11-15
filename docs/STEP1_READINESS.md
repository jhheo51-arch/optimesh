# Step 1 구현 준비

Step 1의 상세 실행 프롬프트는 아직 제공되지 않았다. 아래는 준비 체크리스트이며 승인된 기능 구현 결과가 아니다.

## 구현 시작 시
1. CONTRACTS.json 및 STATE.md를 읽고 범위를 확인한다.
2. 지정 스택의 실제 라이브러리 API/호환성을 공식 문서로 확인하고 프로젝트별 의존성을 고정한다.
3. backend/, frontend/, supabase/migrations/ 내부에서 작업하며 실제 토큰·키는 커밋하지 않는다.
4. 메타데이터 어댑터 인터페이스 및 토큰 없는 Mock Sandbox를 우선 검토한다 (PDF pp.2–4).
5. 테스트를 먼저 작성하고 실행 결과를 남긴다. 런타임 미구현을 테스트 통과로 표시하지 않는다.

## 이후 기능 검증 기준 (아직 미실행)
- scan: read-only 진단, Health Score 0~100, 이슈 및 근거/수집 시각 구분.
- plan: PENDING 저장, plan_id + Before/After JSON Diff 반환, executor 직전 정지 및 쓰기 0건.
- approve: approved_item_ids만 처리, actor_role을 인증 정보와 검증, 실행 직전 snapshot 확보, 실행 후 재조회 및 감사 로그 기록.
- rollback: snapshot 기반 복구, 재조회 및 감사 로그 기록.
- 안전성: 잘못된 항목 ID/권한, 중복·동시 승인, 프로세스 재시작, 부분 API 실패에서 승인 우회 방지.
- Mock: 방치 PR 2건·RLS 미설정 테이블 2건·소유자 없는 페이지 1건, 총 55점 → 전체 승인·해결 후 100점.
- baseline: 동일한 3→5→10건 시나리오로 정확도·소요시간·실패 회귀를 기록 (PDF p.3).

## 범위 제한
현재 단계에서는 SQL, API, UI, 에이전트 런타임을 생성하거나 외부 SaaS를 변경하지 않는다.
