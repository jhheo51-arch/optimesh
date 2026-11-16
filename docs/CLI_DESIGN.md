# OptiMesh CLI: 개념·적용 판단·제안 설계

- 결정일: 2026-11-16 (KST)
- 제품 방향의 권위: [PROJECT_DIRECTION.md](PROJECT_DIRECTION.md).
- 상태: **Web + 얇은 CLI는 2026-11-16 사용자 승인 방향이다. 아래 명령 UX는 설계이며 `optimesh scan/plan/approve/rollback`은 아직 구현·설치된 명령이 아니다.**
- 최신 사전 점검은 [PROMPT2_READINESS.md](PROMPT2_READINESS.md). 기존 help·회귀·빌드는 실제 실행했으나 프롬프트2 수신 전 신규 구현·라이브 변경·배포를 재개하지 않는다.

## 1. CLI가 무엇인가

CLI(Command-Line Interface)는 명령·인자·옵션으로 프로그램을 조작하는 인터페이스다. 터미널은 텍스트 프로그램을 실행하는 창/환경이고, CLI 도구는 그 안에서 호출하는 프로그램이다. 명령을 연결하고 결과를 다른 도구의 입력으로 전달할 수 있다.[14]

```text
명령어         하위 명령       옵션/인자
optimesh       scan            --workspace "<workspace-uuid>" --json
```

- 명령어: 어떤 프로그램을 실행할지 선택.
- 하위 명령: 진단·계획처럼 할 일을 선택.
- 위치 인자: 명령의 대상(예: plan UUID).
- 옵션/플래그: 대상 workspace, 출력 형식 등 동작 조건.
- 도움말: 사용 가능한 명령·필수 인자·예제를 안내. Python 표준 `argparse`는 인자·하위 명령 파싱과 help/오류 출력을 지원한다.[13]
- 출력: 사람이 읽는 표/요약과 기계가 읽는 JSON을 구분하는 설계가 가능하다. GitHub CLI의 일부 명령도 JSON 출력과 후처리를 제공한다.[15]

CLI를 채택한다고 GUI·웹·API·데이터베이스가 없어지는 것은 아니다. AI 모델 유무와도 별개다. 명령어 중심의 고정 CLI와 자연어를 받는 에이전트 인터페이스를 혼동하지 않는다. OptiMesh에 자연어 입력을 제공하더라도 허용된 구조화 계획과 승인 절차로 제한하며, 입력을 임의 셸/SQL 실행으로 바꾸지 않는다.

## 2. 이 프로젝트에서 구분할 CLI 두 종류

| 종류 | 역할 | OptiMesh와의 관계 |
|---|---|---|
| **OptiMesh 운영 CLI** | 사용자가 진단·계획·승인 결과를 터미널에서 다루는 제품 인터페이스 | 공통 FastAPI/승인 코어를 호출하는 얇은 클라이언트로 제안 |
| **개발 도구 CLI** | 개발·버전관리·플랫폼 배포 등의 작업 도구 | 제품을 만드는 수단이지 OptiMesh의 제품 기능과 같지 않음 |

Salesforce CLI의 `sf project deploy start`는 로컬 프로젝트의 메타데이터를 org에 배포하는 공식 개발 명령이다.[16] 이것을 사용한 것과 OptiMesh가 CRM 운영 정책을 진단·승인 실행하는 기능을 구현한 것은 다른 증거다. 실제 org 배포는 별도 대상·권한·승인 없이 실행하지 않는다.

## 3. 실제 현재 상태: 초기화·서버 기동 CLI만 있다

현재 소스: `backend/app/cli.py`, `backend/pyproject.toml`.

```bash
# backend/에서 실행한 실제 비변경 조회 명령
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m app.cli --help
```

2026-11-16 실행 결과: RC0, help에 `{init,serve}` 및 `--local-dir` 표시.

- `init`: 명시적인 로컬 디렉터리에 개발용 DB/identity 파일을 초기화. 새 파일을 만들므로 단순 조회가 아니다.
- `serve`: loopback 서버 기동. CLI로 서버를 실행하는 것과 CLI에서 업무 진단을 수행하는 것은 다르다.
- 배포용 `optimesh` console entry point와 `scan/plan/approve/rollback` 클라이언트는 아직 없다.
- 현재 help 확인에서 `init`, `serve`, SaaS API, 데이터 변경은 실행하지 않았다.

## 4. 채택 판단: 웹을 버리지 않고 두 번째 입구로 추가

**사용자 승인 방향: Web + 얇은 CLI + 동일 API/통제 코어. CLI-only 전환이나 별도 에이전트 재개발은 하지 않는다.**

```text
Next.js Web ─┐
             ├→ FastAPI → 정책 진단/구조화 계획 → LangGraph 승인 중단
OptiMesh CLI ┘                         ↓
                              서버 인가·snapshot·선택 실행
                                      ↓
                 Jira / Confluence / Salesforce / NAVER WORKS
                       (각 어댑터는 별도 단계의 계획/미구현)
                                      ↓
                              재조회·감사·조건부 복원
```

- 웹: PM/업무 담당자의 근거 확인, Diff 비교, 항목별 승인에 집중.
- CLI: 개발자/운영자의 반복 진단, 재현 가능한 호출, JSON 결과와 자동화에 집중.
- 두 인터페이스는 같은 plan/actor/권한/감사 흐름을 사용. CLI에서 provider SDK를 직접 호출해 서버 통제를 우회하지 않는다.
- 제품의 본체는 CLI나 채팅창이 아니라 **근거 있는 정책 진단 + 승인된 제한적 실행**이다.

기대 이점은 인터페이스 재사용·재현·자동화이며 현재 측정된 성과가 아니다. CLI 인증·배포·오류 처리와 추가 테스트 비용도 생긴다. 웹 대규모 개편, TUI 대시보드, 셸 에이전트, MCP 서버까지 한꺼번에 만들지 않는다.

## 5. 제안 명령과 현재 4POST 계약

다음은 **향후 UX 예시**다. 현재 실행 가능한 명령으로 복사하지 않는다. `<...>`는 실제 발급 ID로 교체할 자리표시자다.

```text
optimesh scan --workspace "<workspace-uuid>" --json
optimesh plan --workspace "<workspace-uuid>" --prompt "정책 위반의 허용 수정안을 제안해줘" --json
optimesh approve "<plan-uuid>" --item "<approved-item-id>"
optimesh rollback "<plan-uuid>"
```

| 제안 명령 | 매핑할 현재 계약 | v1 권장 범위 |
|---|---|---|
| scan | POST /api/v1/scan | 외부 서비스에 대한 읽기 진단 |
| plan | POST /api/v1/plan | 계획 저장·Diff 출력, executor 전에 중단. 외부 쓰기 금지 |
| approve | POST /api/v1/plan/{plan_id}/approve | 후속 단계. 신뢰할 수 있는 원본 Diff 재확인·선택·인가부터 검증 |
| rollback | POST /api/v1/plan/{plan_id}/rollback | 후속 단계. 실제 실행 영수증·충돌·복구 가능 범위 확인 |

`plan`은 내부 계획 DB에 저장될 수 있으므로 ‘아무 상태도 바꾸지 않는 조회’라고 부르지 않는다. 여기서 읽기 중심은 **외부 SaaS에 승인 없는 변경을 하지 않는다**는 뜻이다.

`approve`의 `approved_item_ids`와 `actor_role` 필드는 기존 wire 계약을 보존한다. 클라이언트가 역할을 보내더라도 최종 권한은 서버의 검증된 identity/소유권이 결정하며 임의 `--role ADMIN`으로 승격시키지 않는다. UI와 CLI의 역할 해석을 따로 만들지 않는다.

현재 고정 계약에는 임의의 `GET /plans/...`나 `status/watch` API가 없다. 승인 직전 원본 plan을 다시 표시하는 읽기 경로가 부족하면 **호환 계약 확장안을 먼저 검토**하거나 최초 CLI의 쓰기를 보류한다. 로컬 JSON 파일을 서버 원본의 권위로 취급하거나 새 `POST /plan`으로 다른 plan을 만든 뒤 같은 승인이라고 부르지 않는다.

## 6. 안전성·사용성 수용기준

### 인증과 비밀정보

- SaaS credential은 서버에서 관리. CLI에 provider 관리자 토큰을 직접 전달해 우회 실행하지 않는다.
- CLI의 앱 인증은 안전한 저장/주입 경로를 별도 설계. 토큰을 일반 명령 인자·셸 이력·URL·JSON·오류 로그에 남기지 않는다.
- 로컬 데모 identity와 production identity를 구분. 기존 명시적 local mode를 암묵적 fallback으로 사용하지 않는다.
- base URL/대상 환경을 명시적으로 확인하고 TLS 검증을 무시하는 기본값을 만들지 않는다.

### 승인과 복원

- scan/plan만 실행했다고 외부 쓰기를 허용하지 않는다.
- 쓰기 단계는 대상 환경·정책 근거·원본 Diff·항목 ID·승인자를 명시적으로 확인. 승인 만료·중복·외부 변경·부분 실패는 서버가 통제.
- EOF·취소·비대화형 실행을 자동 ‘예’로 해석하지 않는다. CI에서 승인 없는 자동 수정은 기본 제공하지 않는다.
- confirmation을 생략하는 옵션과 실제 HITL 승인을 같은 것으로 보지 않는다.
- timeout은 미실행 증거가 아니다. 성공 여부 미확정 시 임의 재시도/복원하지 않는다.
- 재조회 검증·감사 실패를 완료로 출력하지 않는다. 복원은 원격 알림·Trigger·외부 부수효과 전체를 되돌리는 보장이 아니다.

### 출력과 테스트

- stdout은 결과, stderr는 오류/경고로 분리. `--json` 결과에는 비밀정보를 배제하고 버전·부분 실패·미확인 정보를 명시하는 출력 계약을 정의.
- 종료 코드는 성공/입력 오류/인증 거부/실패·미확정을 프로그램이 구분할 수 있도록 설계·테스트. 프로세스 RC0만으로 원격 업무 성공을 판정하지 않는다.
- 최소 테스트: help/인자 오류, 인증 실패, workspace 소유권 거부, scan/plan JSON, 무승인 외부 쓰기0, 마스킹, timeout/부분 실패, 웹·CLI 공통 plan/감사 의미.
- 최초 구현은 현재 `argparse`와 설치된 HTTP 클라이언트 재사용 가능성을 먼저 검토. Typer/Rich 등 새 패키지를 붙이는 것 자체를 목표로 하지 않는다.

## 7. 프롬프트2와의 관계

1. **지금**: 제품의 1+1·Web + CLI 방향을 사용자 승인 기준으로 보존. 기존 help와 로컬 회귀/빌드 점검 완료, 상세는 PROMPT2_READINESS.md. 신규 업무 CLI는 미구현.
2. **프롬프트2 수신 시**: 실제 요구사항을 기존 구현·보류 QA와 대조. 원래 프롬프트2에 없는 CLI와 4개 신규 어댑터를 자동으로 전부 범위에 넣지 않는다.
3. **공통 API/권한 경계가 안정된 후**: 작은 scan/plan CLI부터 구현·실행 검증. 웹 승인 흐름은 유지.
4. **그 다음**: 원본 plan 재확인 경로와 통제를 검증하고 CLI approve/rollback을 별도 gate로 추가.

CLI는 반영 가치가 있는 **공통 제품 인터페이스**다. 독립된 세 번째 사업이나 MeshMesh 벤치마킹을 대체하는 방향이 아니다.

Sources:
[13] https://docs.python.org/3/library/argparse.html — Python 공식 argparse: 인자·옵션·하위 명령·도움말
[14] https://developer.mozilla.org/en-US/docs/Learn_web_development/Getting_started/Environment_setup/Command_line — MDN 공식 Command line crash course
[15] https://cli.github.com/manual/gh_help_formatting — GitHub CLI 공식 JSON 출력/서식
[16] https://developer.salesforce.com/docs/platform/salesforce-cli-reference/guide/cli_reference_project_deploy_start.html — Salesforce CLI 공식 project deploy start
