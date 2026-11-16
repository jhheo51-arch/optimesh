# 프롬프트2 적용 전 점검·인계 준비

- 점검일: **2026-11-16 (KST)**
- 점검 대상 소스/방향 문서 HEAD: **`97d79acf1acf4f72839d188050988c4491326f99`**.
- 판정: **프롬프트2 접수·기존 구현 대조 준비 완료**. 프롬프트2 원문은 아직 수신하지 않았으므로 그 요구사항의 충족이나 실제 적용 완료를 뜻하지 않는다.
- 범위: 사용자가 승인한 방향 확인, 기존 코드/계약과 세션의 읽기 점검, 제한된 로컬 회귀 실행, 준비 문서·진입점의 비공개 GitHub 동기화.
- 제외: 신규 기능/어댑터/업무 CLI 구현, 독립 Stage B 결합 QA 재개·수리, 외부 SaaS 쓰기, Supabase 원격 DDL, 계정 생성, 배포·릴리스.

## 1. 고정한 제품 방향

> **프로젝트의 담당자·업무·문서 연결이 운영 정책에 맞게 유지되는지 점검하고, 사람이 승인한 변경만 실행한다.**

1. **본제품(1): Jira Cloud + Confluence Cloud**의 프로젝트 운영 정책 점검과 제한된 승인 실행.
2. **응용(+1): Salesforce CRM**에서 같은 코어를 적용하고 업무 분석·SQL/SOQL·필요한 네이티브 개발 역량 입증. 본제품을 CRM 전용 제품으로 대체하지 않음.
3. **최종 제출 전 NAVER WORKS 연동 필수.** 실제 테스트 테넌트와 권한·지원 범위를 확인해야 하며 Mock을 실연동으로 표현하지 않음.
4. **Web + 얇은 운영 CLI.** Web과 CLI가 하나의 FastAPI/계획/인가/승인/감사 코어를 사용. 별도 직접 쓰기 경로·범용 셸 실행 에이전트를 만들지 않음.
5. 원래 MeshMesh 벤치마킹 루프 **Diagnose → Plan → Approve(HITL) → Execute & Verify → Rollback** 유지.
6. 현대오토에버 목표는 **신입공채**. 별도 경력 공고의 3년 조건을 가져와 적용하지 않음.

제품 결정 권위는 [PROJECT_DIRECTION.md](PROJECT_DIRECTION.md), CLI의 세부 원칙은 [CLI_DESIGN.md](CLI_DESIGN.md)다. 이번 사용자 지시로 이 방향에 동의한 것이 확인됐지만, 프롬프트2에 없는 기능을 전부 한꺼번에 구현하라는 의미로 확대하지 않는다.

## 2. 실제 현재 구현과 계획 구분

| 구분 | 상태 | 프롬프트2 대조 시 주의 |
|---|---|---|
| 원래 DB·TypedDict·LangGraph·건강도 | 구현됨, 이번 집중 회귀 통과 | 기존 파일을 무조건 새로 만들지 않음 |
| FastAPI 4POST·인증·영속 실행·rollback | 후속 구현 있음 | 실제 코드·OpenAPI·인가/영수증 계약과 요구사항 대조 |
| Next.js 승인 콘솔 | 구현 있음, 이번 unit/type/build 통과 | 독립 브라우저 최종 수락과는 별개 |
| GitHub/Notion/Supabase 제한 어댑터 | 기존 코드 보존 | 실제 외부 계정 검증·서비스 전체 지원으로 확대 해석 금지 |
| Jira/Confluence/Salesforce/NAVER WORKS 어댑터 | **신규 목표, 미구현** | 연결·권한·정규화·룰·허용 작업·복구를 단계별 설계 |
| 기존 CLI `python -m app.cli` | **init/serve만 구현** | 업무용 CLI가 구현됐다고 보고하지 않음 |
| `optimesh scan/plan` | **사용자 승인 방향, 미구현** | 공통 API에 대한 얇은 클라이언트부터 |
| CLI approve/rollback | **후속 계획** | 원본 Diff 재확인·선택 승인·인가부터 검증. 없는 조회 API를 가정하지 않음 |

## 3. 이번에 실제 실행한 로컬 검증

모든 명령은 기존 의존성을 사용했다. 설치·업그레이드 없이 backend와 frontend 그룹을 분리 실행했고, frontend typecheck와 build는 순서대로 수행했다. 실제 외부 SaaS/Supabase 계정은 사용하지 않았다.

| 검사 | 명령(해당 디렉터리에서) | 실제 결과 |
|---|---|---|
| 원래 프롬프트1 Python 집중 회귀 | `.venv/bin/python -m pytest -p no:cacheprovider -q tests/test_score_state.py tests/test_graph.py tests/test_schema.py` (backend) | **43 passed, 13 warnings, RC0** |
| 원래 SQL 런타임 | `node verify_sql.mjs` (backend) | **14 checks, RC0**, 격리 PGlite |
| 승인 중단·부분/전체 실행 데모 | `.venv/bin/python demo.py` (backend) | **55→60 / 55→100, 반복 resume 추가 쓰기 없음, RC0** |
| 현재 CLI 실재 확인 | `.venv/bin/python -m app.cli --help` (backend) | **init/serve 표시, RC0** |
| 프런트 unit/component/server | `npm test` (frontend) | **10 tests / 10 pass / 0 fail / 0 skipped, RC0** |
| TypeScript | `npm run typecheck -- --incremental false` (frontend) | **RC0** |
| Next.js 빌드 | `npm run build` (frontend) | **RC0**, compile·타입·페이지 생성 완료 |

- Python의 기존 dependency warning 13건과 빌드의 `module.register()` deprecation 경고를 관측했다. 경고를 수정하거나 의존성을 올리지 않았다.
- 새 build는 로컬 생성 산출물이다. 원래 독립 QA의 과거 build/provenance/결과를 이번 실행 증거로 바꾸지 않는다.
- SQL 검사는 로컬 PGlite의 identity stand-in을 사용한 검사다. 실제 Supabase Auth/JWKS/TLS/운영 DB 다중 세션 검증이 아니다.
- 프런트 unit에는 전송 대역/loopback HTTP 검증이 포함된다. 브라우저 UX 수락을 대체하지 않는다.
- 다른 종류의 테스트·데모·SQL check를 하나의 중복 없는 테스트 총수로 합치지 않는다.
- 원시 stdout/stderr·각 RC·집계 JSON은 로컬 전용 증거로 보존하고 Git에는 요약만 올린다.

## 4. 계약과 소스 불변 확인

- `CONTRACTS.json`의 4POST와 `backend/app/api.py`의 실제 POST 선언을 AST로 대조: **일치**.
  - `POST /api/v1/scan`
  - `POST /api/v1/plan`
  - `POST /api/v1/plan/{plan_id}/approve`
  - `POST /api/v1/plan/{plan_id}/rollback`
- `interrupt_before=["executor"]`, 원래 건강도 산식, PM/DEV/ADMIN 역할과 기존 provider 목록 확인.
- `CONTRACTS.json`과 `001_init_optimesh.sql`은 최초 소스 체크포인트 `7c02da9`의 Git blob과 **동일**.
- 점검 직전 추적 파일 **127개**의 SHA-256을 기록했고, 테스트 직후 **127개 모두 불변**을 확인한 후 준비 문서를 작성했다.
- 이 준비 커밋은 명시적으로 선택한 Markdown만 대상으로 한다. 코드·의존성 lock·migration 변경은 포함하지 않는다.

신규 provider를 추가하려면 현 제약 `github,supabase,notion,mock`을 포함해 DB/registry/설정/역할별 scope/planner/UI/테스트 변경 계획을 함께 검토해야 한다. 방향 승인만으로 기존 계약이나 원본 migration을 조용히 고치지 않는다.

## 5. Paseo 대상과 현재 상태

읽기 전용으로 daemon `127.0.0.1:6768`, 프로젝트 `prj_96ed1d6510c3048f`, 워크스페이스 `wks_e619415517da936f`, 프로젝트 디렉터리의 일치를 확인했다.

| 기존 담당 세션 | ID | 현재 조회 결과 |
|---|---|---|
| backend/원래 코어 | `7a1ba1e7-c1f3-4c86-b8ac-bc84a7137f88` | **closed, archived=false, pending permissions=0** |
| frontend | `8937f1ba-9d70-4893-b110-49068ebbb377` | **closed, archived=false, pending permissions=0** |
| 독립 QA | `ef0df773-a93b-4d20-8b8b-ca993589da3b` | **closed, archived=false, pending permissions=0** |

2026-11-15 중단 기록의 idle은 당시 상태다. 현재는 위 실제 조회값으로 구분한다. 이번에 세션을 새로 만들거나 재개·전송·승인·보관 처리하지 않았다. 프롬프트2 범위를 받은 뒤 기존 세션의 재개 가능성을 확인하고 필요할 때만 작업을 배정한다.

## 6. 아직 닫히지 않은 gate

- **Stage B 결합 독립 QA: PARTIAL / PAUSED, 최종 수락 없음.**
- 기존 승인 Dialog를 Escape로 닫은 뒤 승인 버튼 포커스 복귀 관측은 **미수리/보류**.
- 그 뒤 rollback 행의 미실행은 선행 조건 차단이었다. 별도 rollback 결함으로 추가 계산하지 않음.
- 이번 검증은 기존 로컬 회귀/빌드 점검일 뿐, 보류 브라우저 QA의 재개나 전체 제품 수락이 아님.
- 실제 Supabase/JWKS/TLS, 신규 서비스 테스트 테넌트·권한·API, 외부 LLM 및 배포는 이번에 접속/실행 검증하지 않음. 필요한 단계에서 별도 확인.
- 이 항목들은 **프롬프트2를 보내는 것을 막는 사유는 아니지만**, 변경된 기능의 최종 수락·운영 배포 전에 별도 gate로 남는다.

## 7. 프롬프트2를 받으면 적용할 절차

1. 원문 요구사항마다 **이미 구현됨 / 보완 필요 / 신규 / 기존 계약·제품 방향과 충돌**로 분류.
2. 파일·API·상태 enum·역할·DB·Web/CLI 경계와 수용기준을 명시. 이미 구현된 기능을 중복 생성하지 않음.
3. 충돌하는 계약 변경이나 원격 환경 변경은 먼저 범위·호환성·대상을 확정. 원본 migration/과거 증거는 보존.
4. 필요한 구현 담당과 독립 검증 담당의 소유 경로를 분리. 기존 세션 활용 여부는 실제 상태로 판단.
5. 변경 후에는 해당 후보를 새로 검증. 이번 사전 점검 결과를 미래 변경의 PASS로 재사용하지 않음.
6. 결과·제한사항을 문서와 GitHub에 반영. 로컬 통과·실계정 검증·배포를 분리해 보고.

**준비 결론:** 방향·읽을 문서·기존 구현·계약·테스트 기준·보류 사항이 정리됐다. 다음 필요한 입력은 **프롬프트2 원문**이다.
