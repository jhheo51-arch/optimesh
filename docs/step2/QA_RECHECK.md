# Step2 candidate2 독립 재검증

**Step2 LOCAL PASS.** candidate2의 필수 로컬 게이트를 모두 실제 실행하여 통과했다. 원래 독립51개를 assertion 변경 없이 전부 재실행했고 S2-QA-01 재현은 이제 page2의 draft open PR을 확인한다. 추가 독립 probe는 해당 branch가 `associated_open_pr`로 제외됨을 확인했다. 새 차단 결함은 발견하지 못했다.

이 판정은 **Step2 backend 한정**이다. candidate1의 LOCAL FAIL, 초기 fixture 오류·교정 이력·원시 실패는 그대로 보존한다. Stage B 포커스 문제와 전체 제품 수용은 **PARTIAL/PAUSED**이고, 실제 GitHub/Supabase/JWKS/TLS/live LLM/배포 수용은 **UNVERIFIED**다. 후속 단계나 브라우저 QA를 시작하지 않았다.

## 정확한 대상·증거 위치

독립 QA owner: `ef0df773-a93b-4d20-8b8b-ca993589da3b`.

유일한 실행 권위는 `docs/step2/evidence/parent-candidate2.json`의 **실제74개 원본 파일**이다. 옛73개 manifest는 변경 이력 비교에만 사용했고 실행 대상 fallback으로 사용하지 않았다.

| 항목 | 실제 값 |
| --- | --- |
| candidate2 manifest SHA256 | `71ff56b4ec97810054c4d464c1b21580f2a9582072a395c24041672be4fd26fd` |
| sorted path + NUL + sha256 + LF tree SHA256 | `84abb778082789c9711d80a571c238856321d709e97af041aba198ff15cb0007` |
| 실행 전후 | **74/74 bytes·SHA256 일치**, tree 일치 |
| 삭제 경로 | `backend/app/api.py` 부재 유지 |
| 이전 후보 대비 production 변경 | `backend/app/adapters/github_adapter.py`만 변경 |
| 추가 source | `backend/tests/test_step2_pagination.py` |

새 증거 공통 경로 **E**는 [evidence/independent-recheck-1/](evidence/independent-recheck-1/)이다. 쓰기 전에 `git check-ignore -v` RC0으로 `.gitignore:30:/docs/**/evidence/` 적용을 확인했다. 실제 ignore 출력은 `ignore-preflight.json`에 있다.

`manifest-before.json`, `manifest-after.json`은 모든 경로·예상/실제 바이트 수·해시·삭제 경로를 보존한다. `target-delta.json`, 실제 소스로 재생성한 `reviewed-source.diff`가 변경 범위를 기록한다. 원본 contracts/001/002와 기존 backend 테스트8개 파일, 합계11개는 baseline `7f0532d046056c8ef6a8a25ba582c9acf34c6132`의 read-only git 내용과 동일했다(`baseline-originals.json`).

기존 QA_REPORT.md·candidate1·생산자 수리 증거·원래 scratch independent-qa 전체와 과거 QA 보고/증거를 포함한 **1280개 파일/경로 집합 불변**을 실행 전후 검증했다(`preserved-before.json`, `preserved-after.json`, `preservation-check.json`). 옛 FAIL을 덮어쓰지 않았다.

## 실제 실행 결과와 중복 없는 수치

| 실행 / 출처 | 실제 수집·결과 | child RC | 원시 증거(E 내부) |
| --- | --- | --- | --- |
| 수정 없는 원래 독립 사례 | **51 collected / 51 distinct IDs / 51 passed**,13 warnings,3.87s | 0 | `independent51.stdout`, `.stderr`, `.json` |
| 변경 pagination 추가 독립 probe | **10 collected / 10 distinct IDs / 10 passed**,13 warnings,0.52s | 0 | `delta-guards.stdout`, `.stderr`, `.json` |
| 기존 backend 생산자 suite replay | **275 collected / 275 distinct IDs / 275 passed**,13 warnings,31.22s | 0 | `producer-existing275.stdout`, `.stderr`, `.json` |
| 전체 생산자 Step2 suite replay | **172 collected / 172 distinct IDs / 172 passed**,13 warnings,1.60s | 0 | `producer-step2.stdout`, `.stderr`, `.json` |
| 원본 SQL14 replay | **14 checks**,isolated PGlite runtime | 0 | `sql14.stdout`, `.stderr`, `.json` |
| 부모 작성 실제 HTTP helper replay | **9 workflows / 9 passed**,응답22건 | 0 | `parent-http.stdout`, `.stderr`, `.json`, `parent-http/results.json`, `parent-http/http-events.jsonl` |
| 최상위 recorder | 위6개 child 모두0, timeout 없음 | 0 | `recorder.stdout`, `.stderr`, `.json`, `execution-index.json` |

`case-results.json`은 실제 verbose 출력에서 추출한 node ID별 결과다. 원래51개는 과거 canonical case ID 집합과 **동일**하며 Link-next 재현도 포함된다. `reconciled-counts.json`은 수집 수·고유 node 수·PASS 수·반환코드를 대조한다. 필터로 실패 사례를 제외하거나 assertion을 바꾸지 않았다.

생산자 Step2의172개는 원래52개 + pagination120개이며 **120을 다시 더하지 않았다**. 기존275와 전체Step2의 node ID 집합은 서로 겹치지 않음을 확인했다. 원래 독립51개, 새 독립10개, 생산자 replay, 부모 HTTP9 workflows, SQL14를 하나의 새 unique-test 총계로 섞지 않는다. 이전 후보 또는 생산자의 중간 RED/GREEN 반복 실행도 이번 수에 더하지 않았다.

각 pytest invocation의13 warnings는 기존 LangSmith 의존성의 `asyncio.iscoroutinefunction` deprecation이며 stdout에 그대로 보존했다. 숨기거나 신규 제품 실패로 계산하지 않았다. 최상위/각 suite stderr는 실제0바이트였다. 이번 recheck에서 setup 교정이나 재시도는 없었다.

## 원래 독립51개와 FAIL 이력 보존

원본은 기존 scratch의 `test_acceptance_setup1.py`다. SHA256은 **`d8e1a5119263b34391c2bb18a00dfa14ad15560a26a8950f5b49f7c223c255cf`**이고 새 E 안의 복사본과 **바이트 단위 동일**하다. runner만 copy 위치/PYTHONPATH/owned basetemp를 새 경로로 지정했다. 코드·assertion·hardcoded repository root는 변경하지 않았다. `independent-source-provenance.json`이 원본 위치·해시·옛 교정 diff 위치를 기록한다.

candidate1의 원래 fixture는 GH-01 경계 검사에 GH-02 행이 섞였던 별개의 설정 오류였다. 그 초기 실패, 정확한 한 줄 설정 교정 diff, 원본 QA_REPORT.md 및 `LOCAL FAIL` verdict는 그대로다. 이번에는 이미 교정·보존된 동일51개를 전부 한 번 실행했으며 새 기능 setup 재작성은 하지 않았다.

## S2-QA-01 실제 해소 및 branch 쓰기 금지

원래 `test_gh02_short_page_explicit_next_not_complete`의 원문 trace는 이제 다음을 포함한다.

- `GET /repos/qa-team/qa-repo/pulls`, state=open/page1: empty body와 명시적인 next.
- **같은 고정 경로의 GET, state=open/page2**: 해당 branch의 draft open PR을 읽음.
- 더 이상 그 branch를 safe_candidate로 인증하지 않아 원래 assertion PASS.

이 trace는 `independent51.stdout`의 동일 이름 case에 있다. 추가 독립 `test_original_next_page_draft_is_actually_read_and_excluded`는 visited pages가 정확히 `[1,2]`이고 최종 `classification=excluded`, `reason=associated_open_pr`임을 별도 assertion으로 확인했다(`delta-guards.stdout`). 실제 registry/API에서 같은 page2 draft를 반영하는 생산자 새 회귀도 전체172개 안에서 재실행하여 통과했다.

원래51개 중 `test_gh02_direct_branch_calls_reject_admin_write_enabled`의 write/restore/execute_plan/create_snapshot/restore_snapshot5개는 ADMIN·allow_writes=true로 다시 통과했다. crafted branch 선택·내부 plan도 거부되고 branch DELETE/PATCH/POST **0**이다. branch 복원을 수용했다는 의미가 아니라, 사용자 지시대로 복원 자체가 제외돼 있음을 확인한 결과다. 정상 PR close/restore와 Mock의55→100→55는 별도 실행 경로에서 계속 통과한다.

## 변경분의 코드 품질·보안 검토

이전 candidate1의 정적 PASS에 의존하지 않고, 실제 candidate2 source/diff와 새120개 회귀의 assertion 및 추가 독립10개를 검토·실행했다. production 변경은 한 GitHub 파일의 pagination에 한정된다. 공통 OfficialHTTP/auth/durable/다른 adapter/contract/migration/프런트엔드를 변경하지 않았다.

- `github_adapter.py:46`–56: GH-01 list도 `_pages`를 사용한다. 기존 PR 정규화·중복 검증·aware threshold/merged/owner 제약과 실제 PR mutation/restore gate는 유지한다. 정상 PR100/101개·legacy full/short 동작은 회귀에서 통과한다.
- `:57`–70: list response의 Link를 response hook으로 관찰한다. 기존 OfficialHTTP의 HTTP status/timeout/redirect/redaction/크기 제한을 그대로 호출한다. 추가 hook은 finally에서 제거하고 기존 hook과 client close 동작을 보존하는 회귀가 통과했다.
- `:71`–102: Link를 **요청 URL로 사용하지 않는다**. HTTPS api.github.com, port, userinfo/fragment 부재, 원래 repository/resource path 및 exact filter/per_page를 확인한다. duplicate query/relation·미지/빈 relation·비진행/건너뛰기·잘못된 last를 sanitized `adapter_pagination_invalid`503으로 거부한다. Link 총16000자 제한과 page 숫자의 길이/형식 검사 뒤 변환으로 입력을 제한한다.
- `:103`–118: 확인한 next가 있으면 empty/short body에서도 고정 경로와 다음 정수 page를 생성한다. known last를 이후 short/no-Link 페이지에서 잊지 않고, 모순되거나 cap10 뒤 미완료면 부분 자료를 반환하지 않는다. Link 없는 legacy 응답은 기존 body-length fallback을 유지한다.

생산자 pagination120개는 open PR·branch·GH-01 목록, empty/short next, supported relation 형식, 외부/다른 path/filter/추가 query/중복/잘못된 관계, known-last 누락·모순, legacy/explicit terminal, cap, 후속401/403/429/500/302/timeout/transport 실패, hook 유지, 실제 API를 검사한다. 이120개는172개 안의 실제 node ID로 확인했으며 독립 작성 coverage로 분류하지 않았다.

새 독립 probe9개는 foreign origin/repository/resource path, filter 변경, userinfo, 비진행 page, 추가 access_token query, duplicate page, 과도한 page 문자열을 입력했다. 모두503으로 거부됐고 continuation 요청이 발생하지 않았다. 기록한 요청은 원래 api.github.com/저장소 경로의 GET뿐이며 Authorization은 원래 서버 토큰 계약과 같았다. 제공된 Link URL로 credential을 전달하지 않았다. 값 자체는 출력하지 않았다. 나머지 독립1개가 앞의 positive draft-page2 소비/제외 확인이다.

**남는 안전한 호환성 한계:** exact configured path/filter와 제한된 Link 문법 정책이다. 실제 GitHub가 numeric canonical alias, 필터 생략 또는 추가 Link attribute를 보내면 거부할 수 있다. 해당 live 응답 호환성은 미검증이며 성공으로 주장하지 않는다. 모르는 형식을 complete로 승인하는 대신 명시적503을 반환하는 경계다. 서로 다른 GET 간 원격 상태 변화의 atomic locking/exactly-once 보장은 없다.

## Tested / not-tested

| 범위 | 판정 | 증거 |
| --- | --- | --- |
| candidate2 대상·원본 계약/테스트·이전 증거 보존 | PASS | manifests, baseline-originals, preservation-check |
| 동일 독립51개 전체·원래 재현 | PASS | independent51, case-results, copy provenance |
| 새 pagination 보안 경계·draft page2 | PASS | delta-guards |
| 기존275 및 전체Step2 172 | PASS / producer replay | producer-existing275, producer-step2 |
| 원본 SQL14 | PASS / isolated PostgreSQL-WASM replay | sql14 |
| 실제 subprocess HTTP9 workflows | PASS / **parent-harness replay** | parent-http/results, http-events, owned-cleanup |
| 실제 GitHub 계정·권한·Link 응답·원격 PR mutation | **UNVERIFIED** | 수행하지 않음 |
| Supabase/JWKS/TLS/production multisession/live LLM/배포 | **UNVERIFIED** | 수행하지 않음 |
| 옛 Stage B browser focus·전체 제품 | **PARTIAL/PAUSED** | 재개·수정·승인하지 않음 |

기계 판독 matrix는 E의 `tested-not-tested.json`, 최종 판정은 `verdict.json`이다.

## HTTP·cleanup·실행 통제

부모 helper SHA256 **`e6cb76ec7401458b4659bd1ebceb70a4bd6c4332d1ce27f84318e84d0116fe8d`**는 candidate1 QA 때와 동일하며 전후 확인했다. 그대로 새 `--out`에 실행했으므로 **parent-harness replay**다. 새로운 독립 작성9개로 세지 않는다.

fresh DB/서명 local identity/port0의 실제 uvicorn에서 초기2PR/2RLS/1owner55 → PENDING 무변경 → partial60→exact55, full100→exact55, 비선택 보존, approve/rollback 반복 무중복, 실제 재시작, 익명·다른 소유자·body role·미지 ID 거부를 확인했다.22개 HTTP 응답은200=18,401/404/403/409 각각1이다. init RC0, 두 owned server 종료 RC는 각각-15(의도적 SIGTERM)이며 종료 완료/잔여 owned 프로세스 없음은 `owned-cleanup.json`에 남겼다. 다른 daemon/server를 종료하지 않았다.

모든 suite는 직접 stdout/stderr를 capture하고 communicate/wait한 실제 child RC를 저장했다. `execution-index.json`은 commands/cwd/RC/raw paths, `recorder.json`은 최상위 실제0을 기록한다. 설정 HOME/TMPDIR/XDG cache와 pytest basetemp는 새 E/tmp 안이고 bytecode/cacheprovider를 비활성화했다. 환경은 PATH/locale/timezone만 상속하며 credential/proxy/tracing 설정은 제거했다. 기록은 독점 생성 x/xb로 작성했다.

새 scripts/DB/log/집계는 무시된 E 아래만 썼고, 새 공개 보고서는 **이 QA_RECHECK.md뿐**이다. 원래 밖의 scratch는 읽기/해시 비교만 했으며 원시 FAIL·fixture correction·보고를 수정하지 않았다. 제품/test-source 수정, 설치, runtime/profile 변경, real provider credential 탐색/재사용, 원격 호출/DDL/배포, commit/push 또는 다음 phase 시작은 없었다.

**결론:** candidate2는 이번 Step2 필수 로컬 게이트에서 PASS다. candidate1의 역사적 FAIL과 전체 제품 PARTIAL/PAUSED를 유지한 채 이 독립 재검증을 종료한다.
