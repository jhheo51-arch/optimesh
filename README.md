# OptiMesh (옵티메시)

프로젝트 운영 담당자가 Jira 업무에서 빠진 담당자를 찾고, 어떤 정책을 근거로 조치해야 하는지 확인하는 워크벤치입니다. **Apache Kafka의 Jira 업무와 Confluence 기여 지침을 익명으로 읽습니다.** 담당자 변경안의 작성, 승인, 복구는 로컬 OptiMesh 서버에 저장합니다.

## 노션 기획과 최종 구현 대조

2026-12-07 기준입니다. 노션 상단의 0~6단계와 후반부의 Jira/Confluence 제품 방향을 함께 대조했습니다. 하위 MeshMesh 문서는 벤치마킹 자료입니다. [OptiMesh 기획](https://app.notion.com/p/419629822d0b80b7a0b7dbe7b751891b) / [제품 방향 결정](docs/PROJECT_DIRECTION.md)

| 기획 항목 | 구현과 확인 범위 |
|---|---|
| 0~1. DB와 API 계약, 승인 직전 중단 | FastAPI, LangGraph, DB 스키마와 실행 전 승인 단계를 구현했습니다. 로컬 DB 및 격리 SQL 엔진으로 검사했습니다. |
| 2~4. 진단과 변경 전후 비교, 선택 승인과 복구 | 모의 GitHub, Supabase, Notion 자원에서 전체 승인, 부분 승인, 거절 후 재계획, 복구, 권한 부족을 검증했습니다. GitHub 브랜치는 후보 진단까지만 허용합니다. |
| 5~6. 랜딩, ROI, 실제 연결 설정과 배포 | 랜딩, 가정 기반 비용 계산, 서버에 등록한 연결 선택, Docker 및 호스팅 설정과 가이드가 있습니다. 화면 내 토큰 등록과 OAuth는 구현 범위에서 제외했습니다. 프런트 빌드는 검증했고 컨테이너 실행과 클라우드 배포는 미검증입니다. |
| 후속 1. Jira 업무와 Confluence 정책 대조 | 실제 Apache 공개 업무, 상태, 담당자 값과 같은 프로젝트의 정책 원문을 GET으로 조회합니다. 별도 Atlassian Cloud 계정용 조회 경로는 모의 응답으로 검사했고 고객 계정 연결은 미검증입니다. |
| 후속 2. 승인된 Jira 담당자 변경 한 가지 | 공개 업무로 변경안을 만들고 OptiMesh의 모의 담당자를 지정합니다. 개별 및 묶음 승인, 복구, 겹치는 요청 거절과 이력 보존을 확인했습니다. 외부 Jira에 담당자를 쓰거나 되돌리는 연동은 미구현입니다. |
| 후속 3과 확장 | GitHub 어댑터 코드는 있으나 실계정 변경, Jira 업무와 PR의 연결은 미검증입니다. Salesforce 응용, NAVER WORKS 연동, 업무용 CLI는 미구현입니다. CLI의 현재 명령은 로컬 환경 초기화와 서버 실행입니다. |

## 실제 자료와 모의 변경의 사용 범위

- **실제 외부 조회.** 최종 검사에서 Kafka의 진행 중 미배정 업무 15건과 기여 지침 41판을 읽었습니다. 15건은 조회 당시 후보 수입니다. 지침은 작업할 계획이 있는 기여자에게 담당자 지정을 요청하므로, 업무 상태만으로 정책 위반을 단정할 수 없습니다. [Jira 원문 예시](https://issues.apache.org/jira/browse/KAFKA-16070) / [Confluence 기여 지침](https://cwiki.apache.org/confluence/pages/viewpage.action?pageId=59689925)
- **로컬 변경과 저장.** Kafka 변경안은 조회 당시의 업무와 근거를 보관합니다. 화면의 ‘모의 운영자 A’와 승인 및 복구 시각은 로컬 SQLite 기록입니다. 가상 CRM 사례의 6개 업무와 정책은 시험 자료이며, 파일 모드는 브라우저에, 공유 모드는 서버에 저장합니다.
- **효과 검증.** 담당자 확인에 걸리는 시간, 제안 수락률, 잘못된 진단 비율은 실무자 대상으로 측정하지 않았습니다. ROI 화면의 절감액은 사용자가 입력한 가정으로 계산합니다.

## 최신 종합 검증 결과 (2026-12-07 저장소 기록)

| 다시 실행한 검사 | 결과 |
|---|---|
| 백엔드 전체 테스트 | 465개 통과, 경고 13개 |
| 프런트엔드 테스트, 타입 검사, 배포용 빌드 | 테스트 39개 통과. 타입 검사와 빌드 성공 |
| 격리 PostgreSQL 호환 엔진(PGlite) | SQL 검사 14개 통과 |
| Edge와 Chrome, 가상 CRM 업무 | 다른 업무의 독립 승인과 복구, 같은 업무의 오래된 요청 거절, 묶음 전체 거절, 다시 열었을 때 이력 보존을 확인 |
| Edge와 Chrome, 실제 Kafka 자료를 쓴 로컬 변경안 | 두 화면에서 A+B와 B+C를 검토했습니다. 묶음 승인과 복구 각각 먼저 처리한 요청만 반영됐고, 거절된 요청은 C의 담당자와 전체 이력을 바꾸지 않았습니다. |

**수치 기준:** 465개는 2026-12-07 저장소 최종 기록의 최신 Backend 전체 결과입니다. 461개는 2026-11-18 Step6, 452개는 2026-11-17 Step4 당시의 별도 단계별 스냅샷이며 서로 더하거나 같은 시점의 결과로 비교하지 않습니다. 이번 README 정리에서는 테스트를 다시 실행하지 않았습니다.\n\nCRM 브라우저 검사 첫 실행에서 이전 복구 버튼을 너무 일찍 눌러 독립 복구 사례가 실패했습니다. 두 번째 화면에 최신 승인 이력이 도착한 뒤 버튼을 누르도록 검사 절차를 수정하고 재실행했습니다. 단계별 문서에는 각 실행 시점의 결과와 제한을 보존합니다.

**다음 검증 조건.** 실제 Jira 쓰기를 검토할 때는 쓰기 권한이 있는 별도 시험 프로젝트를 먼저 확보하고, 승인한 담당자 한 건만 변경한 뒤 Jira를 다시 읽어 확인해야 합니다. 복구 전에 제3자의 변경을 감지하는지와 복구 후 원래 값까지 확인해야 실계정 쓰기 검증으로 기록할 수 있습니다.

## 가상 CRM 캠페인 담당자 점검

[진단 화면](frontend/public/crm-review/index.html)을 로컬 브라우저로 열거나 웹 홈에서 **CRM 캠페인 담당자 점검**을 선택한 뒤 **읽기 전용 진단 실행**을 누릅니다. 가상 Jira 업무 6건을 가상 Confluence 정책과 대조해 업무별 상태, 담당자, 판정 이유와 정책 원문을 표시합니다. 미배정과 조회 불가를 구분합니다. 누락된 업무에서 새 담당자를 고르고 승인 검토에 포함한 뒤 변경 전후를 확인합니다. 승인한 가상 업무만 반영하며 결과에서 업무별로 미지정 상태를 복구할 수 있습니다. 담당자와 승인 및 복구 시각은 브라우저의 IndexedDB에 함께 저장됩니다. 같은 프로필과 주소에서 새로고침하거나 다시 열면 기록이 복원됩니다. 브라우저의 사이트 데이터를 삭제하면 기록도 삭제됩니다. 실제 SaaS 연결과 수정은 수행하지 않습니다.

### 같은 PC의 여러 브라우저에서 공유하기

백엔드 가상환경을 설치한 뒤 저장소의 `backend` 폴더에서 실행합니다. 첫 명령은 처음 한 번만 실행합니다.

```powershell
./.venv/Scripts/python.exe -m app.cli --local-dir .data/crm-shared init
./.venv/Scripts/python.exe -m app.cli --local-dir .data/crm-shared serve --port 8117 --crm-demo
```

Edge와 Chrome에서 [서버 공유 화면](http://127.0.0.1:8117/demo/crm/)을 엽니다. 두 브라우저는 같은 가상 업무와 승인 및 복구 시각을 조회합니다. 기록은 서버의 `backend/.data/crm-shared/crm-review.sqlite`에 저장됩니다. 열린 화면은 약 1.5초마다 변경을 확인합니다. 서로 다른 업무를 검토할 때는 한쪽이 먼저 승인해도 다른 화면의 선택과 승인창이 유지됩니다. 같은 업무가 바뀌면 서버가 오래된 승인과 복구를 거절합니다. 묶음 승인에서 한 업무라도 바뀌면 전체 요청을 취소합니다. 충돌 안내에서 최신 담당자를 확인한 뒤 다시 검토할 수 있습니다. 기존 파일 화면의 브라우저별 이력은 별도로 유지됩니다.

두 브라우저 검사를 다시 실행하려면 Edge와 Chrome이 설치된 PC에서 백엔드 가상환경과 프런트 의존성을 준비하고, `frontend` 폴더에서 `node scripts/verify-crm-concurrency.cjs`를 실행합니다. 전용 시험 서버(8179번 포트)와 새 가상 DB를 사용합니다.

## API 키 없이 공개 Jira와 정책 확인하기

[Apache Kafka 공개 업무 점검](http://127.0.0.1:8118/live/crm/?source=kafka)은 아래의 로컬 서버 실행 명령만으로 사용할 수 있습니다. 공개 조회에는 Atlassian 계정 환경변수가 필요하지 않습니다. Jira의 KAFKA 프로젝트에서 In Progress이면서 담당자가 없는 업무를 읽고, Apache Kafka Confluence의 Contributing Code Changes 문서에서 현재 게시된 담당자 안내 문단을 대조합니다. 업무 카드마다 Jira 원문과 정책 문장 및 링크를 제공합니다. 업무 상태만으로 실제 작업 착수 여부를 확정할 수 없어 담당자 확인 대상으로 표시합니다. 원문 문장이 바뀌거나 전체 목록을 읽지 못하면 조회 오류를 표시합니다.

### 공개 Kafka 업무로 담당자 변경 연습하기

공개 업무 카드에서 **OptiMesh 모의 담당자 변경안 만들기**를 누르면 서버가 미배정 상태와 정책을 다시 읽고 변경안을 저장합니다. 변경 전후를 읽은 뒤 **변경안 승인**, **미지정으로 복구**를 순서대로 사용할 수 있습니다. 변경안 주소를 다시 열면 작성 당시 출처, 현재 모의 담당자와 각 단계의 시각을 확인할 수 있습니다. 담당자는 연습용 계정인 모의 운영자 A이며 기록은 로컬 서버의 `kafka-rehearsals.sqlite`에 저장됩니다.

[Kafka 변경안 묶음 승인](http://127.0.0.1:8118/live/kafka/batch)에서 승인 대기인 서로 다른 업무 두 건을 선택해 변경 전후를 검토합니다. 두 건 모두 대기 상태일 때만 한 번에 승인합니다. 한 건이라도 먼저 처리되면 나머지 건도 반영하지 않으며 각 변경안 링크에서 이력을 확인할 수 있습니다. 함께 승인한 두 건은 묶음 결과 화면에서 함께 복구할 수 있습니다. 한 건이라도 먼저 복구되면 묶음 요청 전체가 거절됩니다. [복구할 업무 두 건 선택](http://127.0.0.1:8118/live/kafka/recovery)에서 이전 승인 묶음과 관계없이 두 업무를 선택할 수도 있습니다. 다른 화면에서 공통 업무를 먼저 복구하면 선택한 두 건 모두 추가 반영되지 않습니다.

## 실제 Jira Cloud 업무와 Confluence Cloud 정책 조회

로컬 서버의 [읽기 전용 진단 화면](http://127.0.0.1:8118/live/crm/)에서 정책 원문을 읽고, 프로젝트 전체의 진행 중 업무에 적용되는 담당자 지정 조항을 직접 선택합니다. 결과에는 계정이 볼 수 있는 미배정 업무의 제목, 설명 텍스트, 현재 상태, Jira 원문 링크와 선택한 Confluence 문단, 문서 버전, 원문 링크가 표시됩니다. 정책에 예외가 있으면 해당 업무에 적용되는지 담당자가 검토합니다. 첨부파일과 매크로는 읽지 않습니다.

Atlassian Cloud 한 사이트의 Jira 프로젝트 키와 Confluence 페이지 숫자 ID가 필요합니다. 해당 프로젝트와 문서를 읽을 수 있는 계정을 사용하세요. PowerShell 7에서 아래 값을 입력한 뒤 `backend` 폴더에서 실행합니다. 토큰은 입력 시 표시되지 않습니다. 범위가 지정된 토큰은 Jira와 Confluence의 조회 범위 및 사이트의 Cloud ID도 필요합니다.

```powershell
$env:ATLASSIAN_SITE = Read-Host '사이트 주소 (https://회사.atlassian.net)'
$env:JIRA_PROJECT_KEY = Read-Host 'Jira 프로젝트 키'
$env:CONFLUENCE_PAGE_ID = Read-Host 'Confluence 정책 페이지 숫자 ID'
$env:ATLASSIAN_EMAIL = Read-Host 'Atlassian 계정 이메일'
$env:ATLASSIAN_API_TOKEN = Read-Host '읽기용 API 토큰' -MaskInput
# 범위가 지정된 토큰을 사용할 때만 설정
# $env:ATLASSIAN_CLOUD_ID = Read-Host '사이트 Cloud ID'
./.venv/Scripts/python.exe -m app.cli --local-dir .data/crm-shared serve --port 8118 --crm-live
```

먼저 같은 폴더의 기존 로컬 환경을 초기화해야 합니다(위의 init 명령). 이미 초기화한 환경은 그대로 사용합니다. 서버는 조회 요청만 보내며 업무와 정책 본문을 DB에 기록하지 않습니다. 조회 도중 권한이나 통신 오류가 나면 오류를 표시합니다.

## 프롬프트 5의 현재 범위

루트 `/`에 다크 모드 랜딩과 가정 입력 ROI를 추가하고 기존 워크벤치를 `/dashboard`로 옮겼습니다. `/dashboard?demo=1`은 가입이나 토큰 없이 쓰는 브라우저 모의 데모이며 실제 서버와 SaaS의 검증 기록을 생성하지 않습니다. 실제 연결은 사용자 선택에 따라 **서버에 암호화 등록된 연결만** 로그인 후 선택합니다. 브라우저의 PAT/Service Key 입력과 OAuth, 새 연결 API는 제공하지 않습니다.

`backend/Dockerfile`, 고정 의존성을 참조하는 `backend/requirements.txt`, `frontend/vercel.json`, 서비스별 환경변수와 [배포 안내](DEPLOYMENT.md)를 추가했습니다. 운영 BFF 세션은 최대 10분의 암호화 쿠키를 사용하며 Vercel 인스턴스 메모리에 의존하지 않습니다. 실제 계정 연결, 컨테이너 실행과 클라우드 배포는 로컬 구현만으로 수락하지 않습니다. 최신 근거와 사용 제한은 [Step5 기록](docs/step5/ACCEPTANCE.md)을 따릅니다.

## 프롬프트 6의 현재 범위

기존 Docker/Uvicorn/BFF/Vercel 설정을 재사용하고 `render.yaml`, `backend/railway.json`, 선택적 정확한 HTTPS Origin CORS와 운영 worker/종료 대기 설정을 추가했습니다. `NEXT_PUBLIC_API_URL` 대신 서버 전용 `OPTIMESH_BACKEND_URL`을 유지합니다. 최초 구축은 [DEVOPS.md](DEVOPS.md), 구조와 연결 등록은 [DEPLOYMENT.md](DEPLOYMENT.md), 범위와 로컬 검증은 [Step6 기록](docs/step6/ACCEPTANCE.md)을 따릅니다. 실제 계정과 비밀 입력, 최초 호스팅 수락은 아직 수행하지 않았습니다.

**Step6 역사 스냅샷 (2026-11-18):** 프롬프트 6 변경 당시 Backend 전체 461개와 격리 SQL 14개 검사가 통과했습니다. 기존 의존성 경고 13개는 남아 있습니다. Docker 실행과 클라우드 구축은 미검증입니다.

## 문제 정의

정리할 PR, 접근 통제가 빠진 테이블, 담당자가 없는 문서를 발견해도 바로 수정하면 안 됩니다. 제안이 잘못됐거나 승인 범위를 벗어나면 자동화가 오히려 운영 위험을 만듭니다.

OptiMesh는 다음 질문을 실행 전에 확인합니다.

- 어떤 자원의 어떤 값이 바뀌는가?
- 현재 사용자가 그 변경을 승인할 권한이 있는가?
- 전체 제안 중 실제로 승인한 항목만 실행되는가?
- 실행 결과를 다시 읽어 확인했는가? 실패하거나 불확실한 결과를 성공으로 표시하지 않는가?
- 원본 스냅샷과 충돌 검사를 바탕으로 복구할 수 있는가? 누가 승인하고 실행했는가?

이 포트폴리오의 검증 대상은 이 통제 흐름입니다. 업무 시간 절감률, 고객 수요, 매출 효과는 아직 측정하지 않았습니다.

## 데모에서 확인할 수 있는 것

| 기능 | 현재 구현 |
|---|---|
| 진단 | 모의 GitHub PR 2개, Supabase RLS 테이블 2개, Notion 소유자 누락 페이지 1개 |
| 검토 | 3단 대시보드, SaaS·위험도 배지, Before/After JSON Diff |
| 승인 | 미선택 상태로 시작, 개별 체크박스·부분 승인, 명시적 확인창 |
| 실행 | 서버의 사용자·소유권·역할·선택 항목 재검증, 스냅샷 저장 후 실행·재조회 |
| 거절·피드백 | 화면 내 검토 거절로 기존 계획은 PENDING 유지. 수정 명령으로 새 계획 생성 |
| 복구 | 검증된 변경을 원본과 비교해 명시적으로 복구. 충돌·결과 미확정은 자동 재시도하지 않음 |
| 감사 | 실제 서버 기록의 ID·시각·사용자·역할·결과. 현재 컨텍스트에서 받은 기록을 읽기 전용 표시 |

기존 서버 Mock은 외부 SaaS API 토큰 없이 시작하지만 내부 사용자 인증을 생략하지 않습니다. 서버가 생성한 서명 identity와 loopback 전용 설정이 필요합니다. 프롬프트 5의 공개 브라우저 모의 데모는 이 서버 Mock과 별도이며 실제 인증 또는 DB 검증을 수행하지 않습니다.

## Workspace Health Score

```text
raw_score = 100 - (Critical × 15 + Medium × 5 + Low × 1)
display_score = min(100, max(0, raw_score))
```

원점수는 그대로 보존하고 화면 점수만 0~100으로 제한합니다.

| 초기 이슈 | 심각도 | 건수 | 감점 |
|---|---|---:|---:|
| 방치된 모의 PR | Medium | 2 | 10 |
| RLS 미설정 모의 테이블 | Critical | 2 | 30 |
| 소유자 미지정 모의 페이지 | Medium | 1 | 5 |

초기 점수는 `100 - 45 = 55`입니다. ADMIN으로 5개를 승인하면 재진단은 100, 롤백하면 55와 원래 자원 값으로 돌아옵니다. 점수는 서버의 실제 진단 응답에서 계산하며 UI 타이머로 바꾸지 않습니다. 이는 정의한 메타데이터 정책 점수이지 조직 전체의 보안 수준을 인증하는 지표는 아닙니다.

## HITL 거버넌스 아키텍처

```mermaid
flowchart TD
    UI[Next.js 대시보드: 진단·Diff·선택 승인] --> BFF[서버 BFF: 세션·Origin·CSRF 검증]
    BFF --> API[FastAPI: 인증된 identity·소유권·역할 확인]
    API --> PLAN[LangGraph: context_retriever → action_planner]
    PLAN --> WAIT[PENDING: executor 직전 중단]
    WAIT --> HUMAN[사람이 선택한 item IDs와 승인 확인]
    HUMAN --> CLAIM[서버 claim·권한·원본 Diff 재검증]
    CLAIM --> SNAP[DB 스냅샷 저장·commit]
    SNAP --> EXEC[executor / tool_executor]
    EXEC --> VERIFY[자원 재조회·영수증·서버 감사]
    VERIFY --> DB[(영속 계획·스냅샷·선택·감사)]
    DB --> RB[명시적 Rollback: 원본·현재 값 비교]
    RB --> VERIFY
```

- LangGraph는 `StateGraph + MemorySaver`, `interrupt_before=["executor"]`로 실행 전 중단합니다. MemorySaver 자체는 비영속입니다. API는 DB에 저장한 원래 계획과 영수증을 기준으로 재구성합니다.
- 승인 전에 원본 스냅샷을 저장하고, 실행 후 실제 값을 읽어 확인합니다. HTTP 200만으로 성공을 판단하지 않습니다.
- 실행 claim·lease/fencing·선택 영수증으로 중복 실행을 방어합니다. 원격 서비스까지 포함한 exactly-once를 보장하지는 않습니다.
- 롤백은 감사 기록을 지우는 기능이 아닙니다. 비교 가능한 자원 상태를 복구하고 ROLLBACK 기록을 추가합니다. '100% 원복' 검증도 비교한 Mock 자원 상태에 한정됩니다.

### 역할과 승인 범위

| 역할 | 허용 자원 | HIGH DB RLS 승인 |
|---|---|---|
| PM | Notion | 403 거부 |
| DEV | GitHub, Supabase | 허용 범위·원본 검증 후 가능 |
| ADMIN | 전체 지원 자원 | 허용 범위·원본 검증 후 가능 |

헤더 역할 전환은 명시적 로컬 Mock에서만 서버 검증 후 가능합니다. Production은 검증된 서버 identity의 역할로 고정됩니다. UI를 조작하거나 요청 body에 다른 역할을 넣어 권한을 올릴 수 없습니다. GitHub GH-02는 사용자 결정에 따라 **후보 진단만 하며 브랜치 삭제·복원은 차단**합니다.

### 계약 API

```text
POST /api/v1/scan
POST /api/v1/plan
POST /api/v1/plan/{plan_id}/approve
POST /api/v1/plan/{plan_id}/rollback
```

Reject를 저장하는 다섯 번째 업무 API는 없습니다. 화면에서 Reject해도 서버 계획은 PENDING으로 남으며 자원이나 감사를 변경하지 않습니다. 수정 피드백은 현재 지원하는 명령으로 다시 입력하고 새 계획 ID를 받아 검토합니다. 임의 자연어 피드백을 의미적으로 해석하는 기능은 아직 검증하지 않았습니다.

## 기술 구성

- Backend: Python 3.11+ 대상, FastAPI, LangGraph, pytest
- Frontend: Next.js App Router, TypeScript, Tailwind CSS, Shadcn/UI
- Local Sandbox: 영속 SQLite 자원·계획·감사
- PostgreSQL: Supabase용 migration·RLS 계약, 격리 PGlite SQL 검사. 실제 Supabase 연결·적용은 별도 단계

현재 로컬 검증 환경은 Python 3.14.4 / Node.js 22.22.1입니다. Python 3.11에서 별도 실행한 결과로 바꿔 말하지 않습니다.

## Quick Start

키 없는 공개 모의 데모만 보려면 `frontend`에서 설치 후 `npm run build`, `npm start -- --port 3100`을 실행하고 `http://127.0.0.1:3100/dashboard?demo=1`을 엽니다. 이 경로에는 Backend나 인증 환경변수가 필요하지 않습니다. 아래 절차는 기존 서버 Mock을 실제 API와 DB로 검증할 때 사용합니다. Windows 명령은 [개발 환경 인계](docs/WINDOWS_HANDOFF_2026-11-18_v1.md)를 참고하세요.

외부 SaaS 계정 없이 로컬에서 실행하는 방법입니다. 저장소 루트에서 시작합니다. 아래 설치 명령은 새 환경용이며, 이미 준비된 환경에서는 생략할 수 있습니다. 데모 모드를 공개 서버·reverse proxy에 노출하지 마세요.

### 1. 의존성 준비

```bash
# 저장소 루트
python3 -m venv backend/.venv
backend/.venv/bin/python -m pip install -r backend/requirements.lock
npm --prefix frontend ci --ignore-scripts --no-audit --no-fund
```

### 2. 터미널 A: 새 Mock DB 생성과 API 실행

```bash
# 저장소 루트
cd backend
.venv/bin/python -m app.cli --local-dir .data/portfolio-demo init
.venv/bin/python -m app.cli --local-dir .data/portfolio-demo serve --port 8100
```

`init`은 기존 초기화 디렉터리를 덮어쓰지 않습니다. 이미 있으면 기존 DB를 지우지 말고 새 디렉터리를 선택한 뒤 아래 프런트 경로에도 같은 디렉터리를 지정하세요. identity·키·JWT는 ignored `.data/`에 저장하며 출력하거나 브라우저에 붙여 넣지 않습니다. 최초 토큰이 만료되면 새 전용 fixture를 준비해야 합니다.

### 3. 터미널 B: 웹 실행

```bash
# 저장소 루트
PROJECT_ROOT="$(pwd)"
cd frontend
npm run build
OPTIMESH_APP_ORIGIN=http://127.0.0.1:3100 \
OPTIMESH_BACKEND_URL=http://127.0.0.1:8100 \
OPTIMESH_LOCAL_DEMO=1 \
OPTIMESH_ALLOW_LOCAL_PRODUCTION_BUILD=1 \
OPTIMESH_LOCAL_DATA_DIR="$PROJECT_ROOT/backend/.data/portfolio-demo" \
npm start -- --port 3100
```

현재 CSP는 개발 모드의 eval을 허용하지 않으므로 이 Quick Start는 `npm run dev` 대신 위 최적화 빌드를 사용합니다. CSP에 `unsafe-eval`을 추가하지 마세요. `OPTIMESH_ALLOW_LOCAL_PRODUCTION_BUILD=1`도 loopback 데모에만 사용합니다.

브라우저에서 `http://127.0.0.1:3100/dashboard`를 엽니다. `localhost`와 `127.0.0.1`을 섞지 마세요. 설정한 Origin·Host가 맞아야 합니다. 포트가 사용 중이면 두 서버의 실제 포트와 환경변수를 함께 바꾸세요.

1. **Mock Sandbox**를 켜고 **Quick Scan**으로 55점·이슈 5개를 확인합니다.
2. `전체 문제 해결`을 입력해 계획을 생성합니다. 아직 자원은 바뀌지 않습니다.
3. ADMIN으로 전체 또는 3개 항목만 선택하고 승인 확인창에서 실행합니다.
4. 실행 영수증·점수·메타데이터·감사를 확인합니다. **1-Click Rollback · 롤백 검토**에서 명시적으로 확인하면 원본으로 복구합니다.
5. 새 계획에서 Reject를 누르면 해당 검토는 실행할 수 없습니다. 명령 입력란에 `fix ids: pr-1,page-1`을 넣고 계획을 다시 생성해 범위를 수정할 수 있습니다.

## BA 기준선 5대 시나리오

자동화 테스트 경로는 `backend/tests/test_governance_scenarios.py`입니다. 각 사례는 새 SQLite·서명 identity를 사용하며 실제 FastAPI/Service/LangGraph/registry를 실행합니다. [최종 수락](docs/step4/ACCEPTANCE.md)과 [독립 검수](docs/step4/QA_REPORT.md)에 실행 출처·원문 경계를 기록했습니다.

| Case | 기준선 | 실제 결과 |
|---|---|---|
| 1 | 전체 스캔55 → 전체 승인 → 재스캔100 | PASS:5개 실행·verified 영수증5·감사5·실제100 |
| 2 | 5개 중 3개 부분 승인 | PASS:선택3개만 변경, 비선택2개 원본 유지, 실제80·감사3 |
| 3 | Reject → 수정 피드백 → 새 계획 | PASS:API의 별도 PENDING2 생성·옛 계획 불변 + 실제 화면 Reject/입력 보완 검증 |
| 4 | 실행 후 Rollback | PASS:원본 자원 정확히 복구55, ROLLBACK 감사5 추가·총10, 중복 효과 없음 |
| 5 | PM의 HIGH DB 승인 시도 | PASS:유효한 owner PM의 정확한403 Forbidden, 자원·계획·감사 불변 |

**Step4 역사 스냅샷 (2026-11-17):** focused 결과는 `5 passed, 13 warnings`, 전체 backend 회귀는 `452 passed, 13 warnings`, 격리 SQL은 `14 checks` 통과였습니다. 독립 검수도 같은 5개를 새 fixture에서 실행해 통과했습니다. 452에는 5개가 포함되므로 반복 실행을 고유 테스트 수에 더하지 않았습니다. 경고 13개는 기존 LangSmith deprecation입니다.

백엔드 API 테스트는 checkbox나 Reject 버튼을 실제 클릭했다는 증거가 아닙니다. Case2·3의 화면 조작은 별도 실제 브라우저 보완 검증과 구분합니다. 서버 `REJECTED` 저장이나 live AI 피드백 해석을 테스트했다고 주장하지 않습니다.

```bash
# 저장소 루트
cd backend
.venv/bin/python -m pytest -q -p no:cacheprovider tests/test_governance_scenarios.py
.venv/bin/python -m pytest -q -p no:cacheprovider tests
```

프런트 기본 검사는 `cd frontend && npm test`, `npm run typecheck`, `npm run build`입니다. 일부 과거 검증 helper·테스트는 호스트별 임시 경로나 로컬 증거를 참조하므로 다른 환경에서 그대로 재현되는 portable CI로 보장하지 않습니다. SQL 검사는 backend에서 `npm ci --ignore-scripts --no-audit --no-fund` 후 `node verify_sql.mjs`로 실행합니다. PGlite는 운영 Supabase가 아닙니다.

## 현재 수락과 한계

- [Step2 수락](docs/step2/ACCEPTANCE.md): 어댑터·4POST·Mock. GitHub REST 코드는 transport double 검증이며 실제 계정 close/reopen은 미검증입니다.
- [Step3 수락](docs/step3/ACCEPTANCE.md) / [독립 재검증](docs/step3/QA_RECHECK.md): 대시보드·권한·부분 승인·복구. 첫 후보의 실패와 수정 이력도 보존했습니다.
- [Step4 최종 수락](docs/step4/ACCEPTANCE.md) / [독립 검수](docs/step4/QA_REPORT.md):기준선5개와 준비된 의존성 환경의 production QuickStart·실제 UI2 흐름을 로컬 수락했습니다. 전체 제품과 과거 StageB는 PARTIAL/PAUSED이며 새 단계의 로컬 PASS가 과거 실패 증거를 지우지 않습니다.
- `/favicon.ico`가 없어 콘솔404가 발생합니다. 실제 업무·DB 검증은 통과했지만 부가 console assertion이 실패한 브라우저 실행2·3의 RC1은 보존했습니다. 독립 검수는 이를 비차단 자산 누락으로 분류했으며 browser wrapper 전체가 RC0이라고 주장하지 않습니다. 새 환경의 pip/npm 설치·외부 서비스 연결은 시험하지 않았습니다.
- 로컬 planner는 규칙 기반입니다. 선택적 모델 호출 경로가 있다는 이유로 자유 요청·정책 해석 AI가 완성됐다고 주장하지 않습니다.
- 메타데이터는 관찰한 자원만, 감사는 현재 컨텍스트에서 수신한 서버 기록만 표시합니다. 갱신은 수동 진단·응답 기반이며 true push, 전역 inventory/history, DB 관리자까지 막는 감사 불변성은 지원하지 않습니다.
- 실서비스 Auth/JWKS/TLS·운영 다중 세션·실제 SaaS 쓰기/LLM·원격 migration·배포는 별도 미검증입니다. 로컬 세션은 프로세스 메모리 기반이고 운영 세션은 Origin에 결합한 암호화 쿠키입니다. refresh와 중앙 강제 폐기 저장소는 없습니다.

## 제품 방향과 저장소

본제품은 **Jira Cloud + Confluence Cloud의 담당자·업무·문서 정책 운영(1)**, 응용은 **Salesforce CRM 직무 역량 검증(+1)**입니다. 최종 제출 전 NAVER WORKS 연동이 필수입니다. Salesforce 응용, NAVER WORKS 연동과 업무 CLI는 아직 구현하지 않았으며 현재 CLI 명령은 `init`, `serve`뿐입니다. 회사 맞춤 CRM 하나로 제품을 바꾸지 않습니다. 방향 결정은 [PROJECT_DIRECTION](docs/PROJECT_DIRECTION.md), 현재 단계·보류는 [STATE](STATE.md), 체크포인트 공개 범위는 [CHECKPOINT](docs/CHECKPOINT.md)를 따릅니다.

```text
backend/app/                 API·인증·LangGraph·저장소·어댑터
backend/tests/               계약·회귀·BA 기준선 테스트
frontend/src/                대시보드·BFF·Diff·승인 UI
supabase/migrations/         PostgreSQL 스키마·RLS 계약
docs/                       설계·단계별 정제 수락 보고
```

비공개 저장소에도 토큰·키·실제 DB·개인 원본·원시 대화·브라우저 프로필을 올리지 않습니다. 원시 테스트 로그·스크린샷·고정 후보·임시 fixture는 로컬 ignored 증거로 보존하므로 일부 보고서의 증거 링크는 원격 저장소에 없습니다. 과거 단계의 세부 기록은 해당 수락 문서에서 확인합니다.
