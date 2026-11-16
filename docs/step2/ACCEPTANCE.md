# Step2 최종 로컬 수락 — SaaS adapters & Quick Start Mock Sandbox

**2026-11-16: Step2 backend LOCAL PASS.** 제작, 부모 실제 HTTP, 별도 독립 기능 QA, 신선한 정적·보안 리뷰를 통과했다. 이는 **이 Step2의 로컬 수락**이며 전체 제품 출시·실계정 연동·배포 수락이 아니다. 옛 Stage B 결합 브라우저 QA와 전체 제품은 **PARTIAL/PAUSED**를 유지한다.

## 요청별 실제 산출물

| 요구 | 구현·검증 |
| --- | --- |
| 추상 어댑터 | `backend/app/adapters/base.py`: 실제 ABC `BaseSaaSAdapter`에 `fetch_metadata`, `run_diagnostics`, `execute_plan`, `create_snapshot`, `restore_snapshot`. 기존 low-level adapter와 단일 Store/Service 승인·소유권·감사 코어를 공유한다. |
| 실제 GitHub REST 코드 | `backend/app/adapters/github_adapter.py`: GH-01은 timezone-aware 최종 activity 기준 최소30일 이상인 미병합 열린 PR을 진단하며 승인된 PR만 close, 조건 확인 후 reopen. 기존 `github.py` import는 같은 구현으로 호환한다. |
| GH-02 사용자 결정 | 기본·보호·열린 PR 연결·미병합·불명확 증거를 제외하여 후보를 읽기 진단한다. **브랜치 삭제·복원은 전부 차단**하며 ADMIN/쓰기 허용에서도 직접 호출·위조 선택/계획을 거부한다. 삭제 계획을 생성하지 않는다. |
| Quick Start Mock | `backend/app/adapters/mock_adapter.py`: 실제 registry/API가 사용하는 `MockSandboxAdapter`. 외부 SaaS API 토큰 없이 로컬 서명 identity로 초기화한다. 별도 하드코딩 점수 데모가 아니라 영속 자원·선택 승인·snapshot/검증/감사를 사용한다. |
| 계약 REST4 | `backend/app/api/routes.py`에 실제4개 POST 구현. `app.api` 재수출 package로 기존 create_app/Store 주입·wire schema·권한 검증을 보존한다. shadow api.py는 없다. |

### Mock 점수와 정확한 복구

초기 GitHub 방치PR2개(Medium, -10), Supabase RLS미설정2개(Critical, -30), Notion 소유자누락1개(Medium, -5)로 **55점**이다. 기존 점수식과 공개 enum/계약을 바꾸지 않았다.

- PENDING: 자원·감사 쓰기 없음.
- PR 하나 승인: **55→60**, 비선택 자원은 원본 그대로; 롤백은 정확히55.
- 전체 승인: **55→100**; 롤백 후 **55** 및 원래5개 이슈·자원 전체 일치.
- 중복 승인/롤백, 실제 서버 재시작, 별도 workspace/Store 인스턴스 격리, 익명·다른 소유자·역할 위조·미지 선택 거부를 확인했다.
- token-free는 **외부 SaaS credential 불필요**라는 뜻이다. 내부 사용자/역할 검증을 없애지 않았다.

### 실제 endpoint

- `POST /api/v1/scan`
- `POST /api/v1/plan`
- `POST /api/v1/plan/{plan_id}/approve`
- `POST /api/v1/plan/{plan_id}/rollback`

## 실제 검사 수치

| 검증 | 실제 최종 결과 |
| --- | --- |
| 기존 backend 회귀 | **275 passed**, RC0 |
| Step2 제작 테스트 | **172 passed = 초기52 + pagination120**, RC0 |
| 수정 없는 독립 사례 | **51/51 passed**, RC0 |
| 추가 독립 보안 probe | **10/10 passed**, RC0 |
| 원래 SQL runtime | **14 checks**, RC0, 격리 PGlite 실행 |
| 부모 실제 HTTP | **9 workflows**, RC0, 실제 loopback uvicorn2회·fresh DB·재시작·55→100→55 |
| 독립 QA의 HTTP replay | 같은 부모 helper9 workflows 통과. 신규 독립 작성9개로 중복 집계하지 않음 |
| 기존 프런트 호환 | unit **10/10**, 타입 검사 RC0. 이번에 브라우저/build를 재실행했다는 뜻이 아님 |
| 독립 정적·보안 리뷰 | 최초 소스와 수정 delta 각각 PASS. 차단 보안/논리 오류 없음 |

기존275와 Step2 172는 겹치지 않는 backend 집합이다. 독립 검사·HTTP workflow·SQL check·반복 RED/GREEN은 하나의 새 고유 테스트 총계로 섞지 않는다. 각 pytest invocation에 기존 LangSmith deprecation 경고13개가 남았고 의존성 변경으로 숨기지 않았다.

기존 환경에서 portable backend 회귀: `cd backend && .venv/bin/python -m pytest tests -q -p no:cacheprovider`. SQL은 같은 cwd에서 `node verify_sql.mjs`. Quick Start 명령과 안전한 identity 사용은 [SETUP](SETUP.md)을 참고하되 그 파일의 최초52개 focused 명령은 수정 전 역사이며 현재 전체 회귀에는 새 pagination 테스트도 포함한다. 초기화는 새 로컬 디렉터리에서 수행하며 기존 사용자 데이터를 덮어쓰지 않는다.

## 최초 실패 → 제한 수정 → 독립 재수락

1. 후보1의 별도 독립51개에서 실제 S2-QA-01을 발견했다: 짧은 첫 open-PR page의 명시적 Link next를 놓쳐, 다음 page draft PR이 연결된 branch를 안전 후보로 오분류했다. 브랜치 쓰기는 없었다. 최초 QA는 **LOCAL FAIL**이며 [원본 보고](QA_REPORT.md)를 보존했다.
2. 원래 제작자에게 pagination만 제한 수리시켰다. portable RED/GREEN과120개 회귀, 원래52/기존275/SQL14/HTTP를 실제 실행했다. 변경은 GitHub 소스 하나·새 테스트·별도 [수리 보고](PAGINATION_FIX_REPORT.md)다.
3. 부모가 후보2 **74파일**을 고정하고 전후 해시 일치를 확인했다. 트리 SHA256: `84abb778082789c9711d80a571c238856321d709e97af041aba198ff15cb0007`.
4. 별도 QA가 동일 assertion51개와 새 보안10개, 전체 회귀·HTTP를 재실행했다. page2를 실제 읽고 해당 branch를 `associated_open_pr`로 제외했다. [최종 독립 재검증](QA_RECHECK.md)은 **LOCAL PASS**이며 과거 증거1280파일 불변을 확인했다. 부모도 실제 원문 RC·count·대상 해시·원본 assertion 동일성을 대조했다.

제작 [REPORT](REPORT.md)는 최초 후보 전달 기록이다. 현재 최종 권위는 **이 수락 요약 + QA_RECHECK**이며 원본 REPORT/QA_REPORT의 과거 상태를 덮어쓰지 않는다. 부모의 [검증 대조](PARENT_REVIEW.md)도 참조한다.

## 남은 범위와 공개/보존 경계

- GitHub REST transport double은 검증했지만 **실제 GitHub 계정·권한·Link 응답·원격 close/reopen은 미검증**이다. Link의 exact configured path/filter와 제한된 문법만 신뢰하며, numeric canonical alias·추가 attribute 등 미확인 형식은503으로 거절할 수 있다. 모르는 형식을 성공으로 인증하지 않는 안전한 호환성 제한이다.
- 실제 Supabase/JWKS/TLS·운영 다중세션·live LLM·배포는 미검증이다. 이번 SQL14를 운영 Supabase 성공이라고 부르지 않는다. 다른 GET 간 원격 상태의 원자적 locking/exactly-once나 PR close/reopen의 모든 알림/webhook 역전을 보장하지 않는다.
- Jira/Confluence 본제품 + Salesforce 응용1+1·Web+얇은CLI·최종 NAVER WORKS 필수 방향은 보존한다. 그 신규 연동·업무 CLI·의미 기반 AI는 이 Step2에 추가하지 않았다. 다음 사용자 지시 없이 후속 구현이나 옛 브라우저 QA를 재개하지 않는다.
- 소스·portable 테스트·정제 보고만 비공개 소스 체크포인트 대상이다. ignored `evidence/`의 원시 로그·후보 manifest·임시 DB/JWT/키, 개인 원본·프로필·전체 대화·캐시는 로컬에 보존하고 업로드하지 않는다. 상대 링크의 제외 파일이 원격에 존재한다고 주장하지 않는다.
