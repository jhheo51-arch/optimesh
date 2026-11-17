# Step4 baseline5 — 로컬 재실행

기존 Python3.11+ 환경의 `backend/.venv`와 pinned pytest/FastAPI/LangGraph/암호화 의존성이 준비돼 있어야 한다. 이번 작업은 기존 환경만 사용했고 설치/업그레이드 명령을 실행하지 않았다. SQL14를 별도로 실행하려면 기존 backend/node_modules의 PGlite와 node가 필요하다. 실제 provider 계정/키/SaaS token은 필요 없다.

`backend/tests/test_governance_scenarios.py`는 기존 `create_app`, 서명 local identity, registry의 실제 MockSandboxAdapter, 임시 durable SQLite를 사용한다. 각 test마다 새 `tmp_path`/DB/owner/workspace/signing secret을 만든다. 테스트 파일은 점수/receipt/응답을 mock하지 않는다. 인증은 생략되지 않으며 local identity를 코드가 생성해서 API Bearer header로만 전달한다. JWT/secret을 인자로 넣거나 출력하지 않는다.

## Portable focused/full 명령

아래는 저장소의 backend 디렉터리에서 실행한다. `manual-UNIQUE_LABEL`은 매번 새 이름으로 바꾼다. 기존 basetemp를 재사용하거나 사용자 DB를 지정하지 않는다. `set -e`는 실패한 명령 뒤를 성공처럼 계속 실행하지 않게 하며, 각 component 결과는 따로 확인한다.

```bash
cd /home/jhheo51/projects/optimesh/backend
set -eu
GOVERNANCE_RUN="$PWD/../docs/step4/producer/evidence/manual-UNIQUE_LABEL"
mkdir -p ../docs/step4/producer/evidence
mkdir -m 700 "$GOVERNANCE_RUN"
mkdir -m 700 "$GOVERNANCE_RUN/home" "$GOVERNANCE_RUN/tmp" "$GOVERNANCE_RUN/cache" "$GOVERNANCE_RUN/config" "$GOVERNANCE_RUN/data" "$GOVERNANCE_RUN/runtime"
governance_local() {
  env -i PATH="$PATH" LANG=C.UTF-8 TZ=Asia/Seoul \
    HOME="$GOVERNANCE_RUN/home" TMPDIR="$GOVERNANCE_RUN/tmp" TMP="$GOVERNANCE_RUN/tmp" TEMP="$GOVERNANCE_RUN/tmp" \
    XDG_CACHE_HOME="$GOVERNANCE_RUN/cache" XDG_CONFIG_HOME="$GOVERNANCE_RUN/config" XDG_DATA_HOME="$GOVERNANCE_RUN/data" XDG_RUNTIME_DIR="$GOVERNANCE_RUN/runtime" \
    NPM_CONFIG_CACHE="$GOVERNANCE_RUN/cache/npm" PYTHONDONTWRITEBYTECODE=1 PYTHONNOUSERSITE=1 PYTHONPATH="$PWD" "$@"
}
governance_local .venv/bin/python -m pytest tests/test_governance_scenarios.py -v --tb=short -p no:cacheprovider --basetemp="$GOVERNANCE_RUN/tmp/focused"
governance_local .venv/bin/python -m pytest tests -q --tb=short -p no:cacheprovider --basetemp="$GOVERNANCE_RUN/tmp/full"
```

두 번째 full 실행은 첫 번째 focused5개를 포함한다. 실행 수를 합쳐 고유 테스트 수로 표시하지 않는다. 기존 tests447 + 새5이면452이며 actual pytest 결과로 판단한다. 생성 파일은 `/docs/**/evidence/` 아래에 남겨 ignored/local-only로 보관한다. dotenv/provider/proxy/tracing 설정을 상속하지 않는 clean child 환경이다. 부모 프로세스나 서비스의 환경/profile을 변경하지 않는다.

선택적 원본 SQL14는 동일 backend cwd와 위 환경 함수에서 별도로 실행한다.

```bash
governance_local node verify_sql.mjs
```

이는 isolated PGlite의 SQL runtime 검사이며 실제 Supabase migration/계정/DB에 접속하지 않는다. 별도 listening HTTP 서버나 프런트엔드 브라우저를 시작하는 명령은 이 테스트 실행에 필요하지 않다.

## 정확히5개 시나리오

| test ID (요청 파일 내) | 검증 |
| --- | --- |
| `test_case1_full_diagnose_pending_approve_verify` | 실제 scan55/정확히5, PENDING resource/audit 불변, 전체 승인/검증100/issues0 |
| `test_case2_exact_three_provider_selection` | 3 providers의3개만 변경, 나머지2개 raw metadata 불변, exact receipts/audit, score80 |
| `test_case3_pending_review_feedback_creates_distinct_scoped_plan` | 옛 PENDING 불변 + 명시적 `fix ids: pr-2, table-2`의 다른 PENDING plan 생성; 자동 실행 없음 |
| `test_case4_rollback_restores_resources_and_preserves_audit` | 실제 실행100 후 정확한 resource 복원55, ROLLBACK 감사 추가/기존 감사 보존, 중복 rollback의 추가 영속 효과 없음 |
| `test_case5_pm_owner_cannot_approve_high_rls` | 유효한 owner PM, 일치 body role PM, canonical HIGH/Critical RLS의 정확한403/scope_forbidden 및 전체 저장 row 무변경; body ADMIN 승격도 거절 |

이 명령은 API-only이다. Case2를 실제 checkbox 클릭, Case3를 native Reject/textarea 수정 증거로 부르지 않는다. Reject는 화면 검토 거절이며 기존 backend plan PENDING 유지가 현 계약이다. Case3는 현재 rule planner가 지원하는 명시적 ID 명령만 사용한다. 임의 자유문장 해석이나 live AI 검증이 아니다. 두 native browser companion과 root portfolio README는 부모 작업이다.

## 이번 생산자 실행 기록

[REPORT.md](REPORT.md)의 실제 결과와 경계를 따른다. 로컬 전용 원문 위치는 `docs/step4/producer/evidence/ba-20261117-01/`이다. 이 ignored 디렉터리는 소스 체크포인트/원격 Git에 함께 존재한다고 보장하지 않는다. 일반 재실행에는 위 portable pytest 명령을 사용한다.

현재 로컬 원문을 확인할 때는 각 `<label>.json`의 argv/cwd/UTC/실제 child RC와 `<label>.stdout`, `<label>.stderr`를 함께 본다. 첫 focused는 label02이며 그대로 GREEN이다. label05/06은 별도 child의 의도적 잘못된 정책/복원 상태 주입으로 baseline assertion이 실패함을 확인한 **negative control(RC1 기대)**이다. 이를 일반 smoke 명령에 넣거나 baseline PASS 수/자연발생 제품 FAIL로 합산하지 않는다.

현재 ignored run.py는 완료된 실행의 고정 명령/환경을 설명하는 로컬 원본이며, 같은 label의 stdout/stderr/json 덮어쓰기를 거절한다. 일반 재실행은 위 portable 명령을 사용한다. 원문 형식의 추가 증거가 필요하면 별도 새 run 디렉터리에 runner 사본을 두고 그 사본의 고정 component label을 실행해야 한다. 공개 portable 테스트는 이 recorder/plugin에 의존하지 않는다. runtime/private DB/JWT/key/cache를 문서나 채팅에 출력하거나 업로드하지 않는다.
