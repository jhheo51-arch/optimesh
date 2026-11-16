# Step2 부모 검증 — 로컬 HTTP·회귀 (2026-11-16)

**현재: 수정 후보2 Step2 LOCAL PASS, 후보1 FAIL 보존.** [독립 원본 보고](QA_REPORT.md)와 [제한 수정 전달](PAGINATION_FIX_REPORT.md)을 보존했다. 부모가 변경3파일·증거21파일 해시와 최종 실행 RC를 직접 확인했다. 기존 후보73파일 중 GitHub 소스 하나만 바뀌고 새 pagination 테스트가 추가됨을 확인해 **74파일 후보2**를 고정했다. 트리 SHA256은 `84abb778082789c9711d80a571c238856321d709e97af041aba198ff15cb0007`이다. [독립 재검증](QA_RECHECK.md) LOCAL PASS를 받고 부모가 실제 원문 RC·count·같은 assertion·대상 해시를 확인하여 이번 Step2만 로컬 수락했다. 비공개 소스 동기화는 별도 index/원격 검증 단계이며 전체 제품 수락·배포가 아니다.

## 후보2 부모 실행·정적 리뷰

- 제작 최종 원문: Step2 **172 passed(원본52+신규pagination120)**, 기존275 passed, SQL14와 실제 HTTP55→100→55 모두 RC0. 반복된120/172를 중복 합산하지 않았다.
- 부모가 같은 별도 HTTP harness를 fresh `parent-http-candidate2/`에 실행: **9 cases 통과, RC0**, 소유 서버2개 종료, 후보74파일 전후 불변. 구조화 요약은 scratch의 `candidate2-parent-results.json`이다.
- 후보2 delta의 신선한 독립 정적 리뷰 `deleg_4b59224a`: **passed=true, security_concerns=[], logic_errors=[]**. 고정 origin/path/filter, Link next/known_last/cap, 기존 HTTP 오류·response hooks, 합성 credential fixture와 GH-02 쓰기 차단 불변을 확인했다. 파일 수정·테스트·네트워크 작업은 없는 별도 정적 리뷰이며 기능 QA를 대신하지 않는다. 구조화 결과는 scratch의 `candidate2-independent-static-review.json`이다.
- 재검증 대상은 `evidence/parent-candidate2.json`; 독립 QA는 기존51개 assertion과 파일 바이트를 그대로 유지해 **51/51**, 추가보안 **10/10**, 기존275/Step2 172/SQL14/부모 HTTP9 모두 RC0를 기록했다. 부모가 원문·child JSON·count·후보74해시·원본 assertion 동일성을 직접 대조했다. 구조화 대조는 scratch의 `candidate2-qa-parent-verification.json`이다. QA 실행 전후1280파일 불변은 독립 원문 기록으로 확인했다. 이후 부모 마감에서 이 가변 상태 요약 `PARENT_REVIEW.md`만 최종 PASS로 갱신했으므로, 부모의 후속 현재 해시 대조에서는 이 한 경로를 명시적 상태 갱신 예외로 분리한다. 원본 QA_REPORT/QA_RECHECK·실패/교정·후보/원시 증거는 변경하지 않는다. 최종 범위·한계는 [ACCEPTANCE](ACCEPTANCE.md)를 따른다.

마감 문서의 추가 경계: `AGENTS.md` 최종 상태 갱신 시도는 보호 파일 승인 대기 시간초과로 실행되지 않았고 재시도하지 않았다. 앞서 허용되어 이미 존재하던 Prompt2 수신·범위 안내는 보존한다. 현재 완료 상태는 README/STATE/이 수락 문서와 독립 재검증을 따른다.

## 아래는 최초 후보1 부모 검사·실패 이력

## 고정 후보와 제작 증거 확인

- 시작 HEAD: `7f0532d046056c8ef6a8a25ba582c9acf34c6132`.
- 실제 backend 소스·테스트·설정·계약·migration·기존 OpenAPI fixture **73파일**을 부모가 고정했다. `backend/app/api.py` 삭제도 별도 확인한다.
- 경로+SHA-256 정렬 트리: `7826c70fccfeedbfea071a4f4414f3289e375b20c19827733b7e4c9515a0e810`.
- 제작 명세의 변경22(삭제 포함)·부모 입력2·명세 작성 전 증거38개를 부모가 실제 파일/해시로 확인했다. 원문 최종 로그의 RC도 확인했다: 신규 pytest52, 기존 pytest275, SQL14, 실제 HTTP 모두 RC0. 반복 실행을 새 고유 테스트 수로 합산하지 않았다.
- 제작 전 보호 명세 **818파일 모두 현재 일치**를 부모가 직접 재계산했다. 부모 HTTP·프런트 검사 전후 후보73파일도 일치한다. 위 보호 일치는 후속 부모 상태 문서 갱신 전의 관측이다.

## 별도 실제 프로세스·HTTP 검증

부모가 제작 코드와 별개로 작성한 표준 라이브러리 harness를 실제 실행했다. 격리 환경, 새 local-dir/DB, 기존 로컬 초기화·서명 identity, loopback·port0 서버를 사용했다. 외부 SaaS/모델/DB 환경변수는 제거했다. **프로그램 RC0, 9개 흐름 통과**:

1. 외부 SaaS API 토큰 없이 초기화: GitHub2/Supabase2/Notion1, 점수55.
2. 익명401·다른 소유자404 및 sandbox 불변.
3. 계획 PENDING 무변경; 위조 역할·존재하지 않는 선택 거부.
4. PR 하나 부분 승인:60, 나머지 원본 자원 정확히 보존.
5. 같은 부분 승인 재호출: 자원·감사 추가 쓰기 없음.
6. 부분 롤백: 원본55 정확히 복구; 반복 롤백 멱등.
7. 소유 서버 종료 후 같은 로컬 DB/identity로 실제 재시작.
8. 전체 선택 승인:100; 중복 승인 무추가쓰기.
9. 전체 롤백: 자원 원본 전체 일치·동일5개 이슈·55·감사 확인.

서버2개 모두 harness가 생성한 소유 프로세스만 종료했다(`owned_process_terminated=true`; 종료 신호에 따른 자식 RC -15는 검사 실패가 아니다). JWT·서명키·개인 DB는 출력/업로드하지 않는다. 실행 원문·구조화 결과·harness는 로컬 전용 `/home/jhheo51/.hermes/cache/scratch/optimesh-step2-20261116/parent-http-run1/`, 같은 scratch의 `step2_http_acceptance.py`, `parent-results.json`에 보존한다.

## 프런트 호환 회귀

기존 프런트 소스를 수정하지 않고 `npm test` **10 tests / pass10 / fail0**, `npm run typecheck -- --incremental false` **RC0**를 확인했다. 기존 브라우저 결합 QA를 재개하거나 과거 포커스 복귀 관측을 수리/해제한 것이 아니다. 이번 부모 검사에서 빌드나 브라우저 테스트를 다시 실행했다고 주장하지 않는다.

## 독립 게이트와 경계

- 별도 QA owner의 원문을 부모가 확인했다. 기존275·제작 Step2 52·SQL14·부모 HTTP helper 재실행은 RC0다. 초기 신규 독립51개는49 pass/2 fail이며, 한 실패는 GH-01 PR-only assertion에 GH-02 진단 행이 섞인 fixture 문제다. 한 설정만 바꾼 복사본에서 같은 경계3개가 모두 통과했으며 원본·diff·실패 로그를 보존했다. case ID 중복 제거 후 **고유51개 중50 PASS / 1 FAIL**임을 부모가 JSON으로 직접 집계했다. `test_gh02_short_page_explicit_next_not_complete`는 실제 결함이다: 짧은 첫 PR 페이지에 명시적 다음 링크가 있어도 조회를 끝내, 다음 페이지 draft PR을 놓치고 안전 후보로 오분류했다. 부모는 원문 stdout95–108 및 실제 GET trace에서 page2 미조회와 assertion 실패를 확인했다. 브랜치 쓰기는 여전히 차단된다. 최종 QA 판정·각 무결성 기록을 확인하고 과거 증거910파일의 해시 일치도 직접 확인했다. 부모 대조 결과는 같은 scratch의 `candidate1-qa-parent-verification.json`이다. 수정 범위는 `PAGINATION_FIX_BRIEF.md`에 제한했고, QA 원본 보고·후보1·실패 로그를 덮어쓰지 않는다.
- 별도 신선한 리뷰 컨텍스트 `deleg_35ade72b`가 변경 소스19경로의 실제 diff와 필요한 주변 소스를 독립 정적 검토했다. **passed=true, security_concerns=[], logic_errors=[]**. added-line 스캐너의 credential 리터럴2건은 MockTransport 합성 fixture로 판정했다. 리뷰어는 Python 소스18개 AST 파싱과 신규파일13개 diff/source 일치를 확인했다. 파일 수정·프로젝트 테스트·네트워크 작업은 하지 않았으며, 기능 QA나 제품 출시 승인은 아니다. 구조화 결과는 같은 scratch의 `independent-static-review.json`, 리뷰 입력은 `source-review.diff`와 `static-scan.json`에 로컬 보존했다. 비밀값은 재출력하지 않았다.
- **GH-02 읽기 진단만, 브랜치 삭제·복원 금지**는 사용자 확정 범위다. 라이브 GitHub·Supabase/JWKS/TLS·LLM·운영 배포는 미검증이다.
- 전체 제품·옛 Stage B 결합 브라우저 QA는 **PARTIAL/PAUSED**. 로컬 Step2 검증·비공개 GitHub 동기화는 출시 또는 실제 외부 계정 수용을 뜻하지 않는다.
