# Step2 pagination repair 1 — 생산자 전달

2026-11-16. 승인된 S2-QA-01 pagination 수리만 수행했다. 생산자 로컬 검증은 통과했으며 **candidate-2 독립 QA 판정은 아직 없다**. candidate-1 LOCAL FAIL 및 원본 증거는 그대로 보존한다. 전체 제품 PARTIAL/PAUSED, 과거 Stage B, 다음 단계 판정을 바꾸지 않는다.

## 출발점과 보존

- 원본 `evidence/parent-candidate.json`: 73 files, tree SHA256 `7826c70fccfeedbfea071a4f4414f3289e375b20c19827733b7e4c9515a0e810`, manifest SHA256 `240994bebf432488e329050cb67880418c1ef6b2b4f74ecfc50950af47535ff3`.
- dispatch 후 원본 QA 보고서의 게이트 종료, verdict의 LOCAL FAIL, 독립 재현 및 `independent.stdout` 95–108행을 읽었다. QA의 GH-01 fixture 교정은 별개 harness 설정 문제이며 생산 코드로 우회하지 않았다. QA 파일/원본 assertion을 편집하거나 독립 QA를 재실행하지 않았다.
- 독립 재현 원본: `/home/jhheo51/.hermes/cache/scratch/optimesh-step2-20261116/independent-qa/test_acceptance.py::test_gh02_short_page_explicit_next_not_complete`.
- 이 수리에서 새 raw evidence는 모두 `docs/step2/evidence/fix1-*`이다. s01–s33, manifest/manifest-final/protected-before/parent-candidate, 기존 REPORT/CAPABILITIES/SETUP/QA_REPORT와 독립 QA 원문을 덮어쓰지 않았다.

systematic-debugging 및 test-driven-development 절차를 적용했다. 기존 소스와 재현을 읽고 원인을 추적한 뒤 portable assertion RED를 먼저 관찰했다. 다른 agent/project/runtime를 만들거나 설정하지 않았다.

## 원인과 좁은 변경

원본 `_pages`는 JSON 배열의 길이가 100 미만이면 즉시 complete로 반환했다. 공통 `OfficialHTTP.request`는 JSON만 반환하므로 호출자는 Link를 확인하지 못했다. 첫 open-PR page가 비어도 명시적인 `rel=next`가 있을 수 있다는 독립 double의 증거를 잃었고, page2의 draft open PR을 보지 못한 채 GH-02 safe_candidate를 만들었다. draft를 정상 수집했을 때는 기존 open-PR 제외 로직이 이미 동작한다. GH-01에도 같은 body-length 종료 가정이 있었다.

[GitHub 공식 pagination 문서](https://docs.github.com/en/rest/using-the-rest-api/using-pagination-in-the-rest-api)는 다음 페이지를 Link의 next relation으로 표시하고, 다음 relation이 남아 있는 동안 계속 수집하는 방식을 설명한다. 이를 확인했다. 아래의 exact-path/filter 검증과 지원 형식 제한은 이 구현의 보수적 정책이며 공식 API 전체 형식의 지원을 주장하지 않는다.

변경된 전달 파일은 세 개뿐이다.

| 파일 | 변경 |
| --- | --- |
| `backend/app/adapters/github_adapter.py:46` | GH-01 list도 기존 `_pages`를 공유한다. PR rule/clock/선택 실행/restore 로직은 그대로다. |
| 같은 파일 `:57` | `_page`가 해당 list 응답의 Link만 response hook으로 관찰한다. 기존 OfficialHTTP의 timeout/status/redirect/redaction 코드를 그대로 호출하며 기존 hook을 보존하고 관찰 hook을 제거한다. 공통 base.py나 다른 adapter를 수정하지 않았다. |
| 같은 파일 `:71` | `_continuation`은 Link를 검사한다. URL을 HTTP 요청 대상으로 사용하지 않는다. origin/path/filter/per_page/page/relations 일관성을 확인하고 sanitized `adapter_pagination_invalid`(503)로 거절한다. |
| 같은 파일 `:103` | 짧거나 빈 body에도 명시적 next가 있으면 고정 경로의 다음 정수 page를 요청한다. 관측한 last를 후속 페이지에서 잊거나 모순시키지 않는다. no-Link의 기존 short/full-page 동작과 10페이지 cap은 유지한다. |
| `backend/tests/test_step2_pagination.py` | QA 경로나 fixture를 import하지 않는 portable official-HTTP transport-double 회귀 120 cases. 실제 registry/API 경로 1 case 포함. |
| `docs/step2/PAGINATION_FIX_REPORT.md` | 이 별도 보고서. 기존 보고서를 수정하지 않는다. |

production diff는 GitHub 파일 **+69 / -19행**이며 `evidence/fix1-source.diff`에서 candidate-1과 직접 비교할 수 있다. 새 스키마/상태/provider/config, auth/durable/core/contract/migration/다른 adapter/frontend 변경은 없다. root/shared status와 Git publication은 부모 소유로 유지한다.

## Pagination 정책과 보안 경계

- 실제 요청은 고정 `https://api.github.com`, 설정된 `/repos/<owner>/<repo>/pulls` 또는 `/branches`와 원래 필터로만 만든다. Link URL을 follow하지 않는다. `state`, `sort`, `direction`, `per_page=100`이 바뀌거나 query가 추가/중복되면 거절한다.
- Link target의 HTTPS origin, repository/resource path, credential/fragment 부재와 next=현재page+1, prev=현재page-1, first=1, last 일관성을 검사한다. 외부 origin·다른 저장소·userinfo·비진행/건너뛰기·중복/미지/빈 relation·잘못된 metadata는 complete로 처리하지 않는다.
- 표준 next/prev/first/last relation을 지원하고 quoted/unquoted·대소문자·같은 target의 여러 relation을 처리한다. 여러 Link 값도 수집한다. 이미 확인한 last가 뒤에서 바뀌거나, last 이전에 명시적 terminal이 오면 실패한다. 중간에 Link가 없어져도 알려진 마지막 page까지 수집한다.
- 명시적 metadata가 없는 응답은 종전대로 short page에서 끝내고 full page면 다음 page를 확인한다. 명시적 terminal relation이 있는 full page는 그 terminal을 따른다. cap에 next/미완료가 남으면 `adapter_pagination_limit`(503)이며 부분 결과를 반환하지 않는다.
- 기존 개별 HTTP 8초 timeout, redirect/retry 없음, body 크기 제한, 페이지당 최대100/전체 최대10페이지 및 GH-02 최대100개 branch 제한을 유지한다. Link 문자열은 총16000자와 제한된 relation 문법으로 검사한다. 후속 permission/rate/server/timeout/transport 오류도 기존 sanitized 오류로 전파한다.
- 외부 URL로 Authorization을 전송하지 않는다. 신규 120 cases의 fixture는 모든 GitHub 요청을 GET·고정 HTTPS origin·저장소 경로로 제한한다. redirect target도 따라가지 않음을 검사한다. 네트워크/branch mutation은 0이다. 이 검증은 HTTP double이며 실제 GitHub 응답 관측이 아니다.
- GH-02는 여전히 진단 전용이다. 실제 API의 page2 draft PR은 `associated_open_pr`로 제외되며 계획에 들어가지 않는다. 기존 branch write/restore/forged selection 차단과 PR mutation gate는 그대로다.

## 실제 RED → GREEN

cwd=`backend/`, 기존 `.venv/bin/python` 사용. 모든 label은 `docs/step2/evidence/` 아래다. 각 로그는 argv/cwd/UTC/실제 stdout와 stderr의 병합 stream/RETURN_CODE를 보존한다. 오타나 collection error를 기능 RED로 세지 않았다.

| 범위 | production 변경 전 RED | GREEN |
| --- | --- | --- |
| 원래 결함의 portable 빈/짧은 page 재현 | `fix1-01-reproducer-red.txt`: **2 failed**, RC1, safe_candidate vs excluded assertion | `fix1-02-reproducer-green.txt`: **2 passed**, RC0 |
| GH-01도 같은 목록 수집 경로 사용 | `fix1-03-shared-seam-red.txt`: **1 failed, 3 passed**, RC1; 뒤 PR 누락. branch 경로는 이미 통과 | `fix1-04-shared-seam-green.txt`: **4 passed**, RC0 |
| origin/resource/filter/진행/relation 검사 및 지원 Link 형식 | `fix1-05-link-validation-red.txt`: **66 failed, 4 passed**, RC1 | `fix1-06-link-validation-green.txt`: **70 passed**, RC0 |
| 이미 관측한 last의 누락/모순 | `fix1-07-last-chain-red.txt`: **9 failed, 70 passed**, RC1 | `fix1-08-last-chain-green.txt`: **79 passed**, RC0 |
| 빈 relation이 정상 next 옆에 있는 malformed header | `fix1-09-boundary-guards-red.txt`: **3 failed, 117 passed**, RC1 | `fix1-10-boundary-guards-green.txt`: **120 passed**, RC0 |

cap/error/no-Link/기존 hook/실제 API 사례는 마지막 묶음에 보존 가드로 추가했고 해당 기존 동작은 추가 시점부터 통과했다. 그 117개의 통과를 새 기능 RED라고 주장하지 않는다. 120 cases는 세 목록 경로와 metadata/error 조합을 parameterize한 pytest case 수다.

## 최종 실행과 정확한 수치

원본 52 Step2 테스트와 기존 275 backend 테스트 파일은 수정하지 않았다. 아래 네 명령을 각각 기존 recorder로 실행했고 개별 RC를 보존했다. shell `&&`로 앞선 실패를 숨기지 않았다.

| 검증 | 명령 (cwd backend) | 실제 결과 / raw log |
| --- | --- | --- |
| 전체 producer Step2 | `.venv/bin/python -m pytest tests/test_step2_contract.py tests/test_step2_mock.py tests/test_step2_api.py tests/test_step2_github.py tests/test_step2_branches.py tests/test_step2_pagination.py -q --tb=short -p no:cacheprovider` | **172 passed, 13 warnings, RC0**, `fix1-11-step2-all.txt` |
| 기존 backend | `.venv/bin/python -m pytest tests -q --tb=short -p no:cacheprovider '--ignore-glob=tests/test_step2_*.py'` | **275 passed, 13 warnings, RC0**, `fix1-12-existing275.txt` |
| 원본 SQL14 | `node verify_sql.mjs` | **14 checks, RC0**, `fix1-13-sql14.txt`, isolated PGlite runtime |
| 실제 loopback HTTP | `.venv/bin/python scripts/stage_a_http_e2e.py` | **RC0**, `fix1-14-http.txt`, 실제 uvicorn/HTTP/temp durable SQLite |
| 무결성·허용 범위 | `.venv/bin/python ../docs/step2/evidence/fix1-integrity.py` | **RC0**, `fix1-15-integrity.txt` |

Step2 172는 **기존52 + 신규120**이며 standalone120은 같은120을 재실행한 결과다. 120과172를 합쳐 신규292라고 세지 않는다. 275는 Step2 파일을 제외한 별도 집합이다. pytest invocation마다 기존 langsmith asyncio deprecation 경고13개가 발생했다. 이를 제거하기 위한 dependency 변경은 하지 않았다.

HTTP 실제 결과: `55 → PENDING/no write → selected pr-1 approve60 → process restart → repeated approve/no duplicate audit → rollback55` (2 audits), full `55 → 100 → 55` (10 audits). anonymous/cross-tenant/body role mismatch 거절도 확인했다. mock SaaS token은 필요 없으며 explicit local signed identity를 사용했다. HTTP script는 자신의 서버를 finally에서 terminate/wait하고 임시 디렉터리를 정리했다. recorder의 owned process group timeout은 모든 실행에서 false이며 다른 owner/daemon 프로세스를 종료하지 않았다.

검사 결과: 수리 직전 고정한167개 중 예상 밖 변경0, 독립 QA의 역사 보호 목록910개 mismatch0. candidate-1 73개 중 변경된 기존 파일은 허용된 GitHub 소스 하나뿐이다. candidate-1 manifest, QA verdict/보고서/원본 실패와 fixture 교정 증거가 그대로다. 신규 evidence 경로가 ignored임도 확인했다. 파일 집합은 겹칠 수 있으므로 보호 수를 합쳐 unique 수라고 광고하지 않는다.

변경 SHA와 candidate-1 lineage: `evidence/fix1-manifest.json`. 실제 실행 집계: `evidence/fix1-results.json`. 원래 `manifest-final.json`이나 부모 candidate manifest를 갱신하지 않았다. 부모가 이 소스를 candidate-2로 고정한 뒤 독립 QA가 재검증해야 한다.

## 남은 제한

실제 GitHub account/target/권한/Link 응답/close/reopen은 **UNVERIFIED**이다. Supabase/JWKS/TLS/production multisession도 이번 로컬 수리로 수용하지 않는다. 공식 문서 조회 외 실제 계정 API·credential·원격 쓰기·DDL·branch 쓰기·설치·배포·commit/push를 하지 않았다.

이 수리는 exact configured path/filter를 검증한다. GitHub가 `/repositories/<numeric-id>/...` 같은 canonical alias, 필터 생략, 추가 Link attribute 또는 지원하지 않는 pagination 형식을 보내면 503으로 거절한다. 이런 live 응답 호환성을 검증하지 않았으며, 모르는 별칭을 신뢰해 complete로 표시하지 않는다. Link가 아예 없는 서버에는 기존 body-length fallback을 유지한다. 서로 다른 GET 사이의 원격 변경을 원자적으로 잠그지는 못하며 관측한 last의 변화는 보수적으로 거절한다.

GH-02 branch 실행/복원은 지원하지 않는다. 기존 PR close/reopen도 알림/webhook/activity 등 모든 부수 효과의 역전을 보장하지 않는다. 원격 UNKNOWN을 자동 replay/rollback으로 경합시키지 않는 기존 정책은 그대로다. 다른 roadmap/프런트/semantic LLM/CLI 작업은 하지 않았다. 이 전달로 candidate-1 FAIL 또는 전체 제품 PARTIAL/PAUSED를 덮지 않는다.
