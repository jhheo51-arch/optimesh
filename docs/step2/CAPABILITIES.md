# Step 2 capability / acceptance 구분

이 문서의 PASS는 생산자가 실행한 로컬 검증 범위이다. 전체 제품 acceptance 또는 실제 SaaS 계정 수용 판정이 아니다. 최종 실행: 신규 52 + 기존 275 pytest, SQL14, 실제 loopback HTTP (각 RC 0). 원문은 [REPORT.md](REPORT.md)의 evidence 경로를 따른다.

| 기능 | 구현 상태 | 실제 검증 | Live 상태 / 제한 |
| --- | --- | --- | --- |
| BaseSaaSAdapter | 실제 ABC, 다섯 abstract 이름; concrete GitHub/Mock | abstract instantiate 거절, registry class, lifecycle 호출 | 내부 Python 인터페이스; 별도 공개 실행 API 추가 없음 |
| MockSandboxAdapter | durable Store의 원래 5개 자원 | facade/API 55→100→55, HTTP 55→60→restart→55, repeat 무중복 | 외부 SaaS와 무관. local SQLite는 production Supabase가 아님 |
| GH-01 수집 | 고정 official REST, aware inactivity >= max(30, server stale_days), pagination | exact30일/recent/merged/foreign/malformed, 페이지·중복 오류, 기존 pagination/권한/rate/timeout 회귀 | 실제 owner/repo/토큰 미검증 |
| GH-01 승인 실행 | 선택 PR만 state=closed, live 재확인, durable gate/intent/read-back/audit | 실제 FastAPI/registry + official HTTP transport double의 선택 실행 및 복원, stale/role/lease/timeout/UNKNOWN 회귀 | live PATCH 없음. notifications/webhook/activity 등 완전 역전은 아님 |
| GH-01 복원 | 원본 stored snapshot/receipt, expected post-image 비교, state=open | 충돌 시 중단, audit 실패/미확인 결과 재전송 금지 회귀 | GitHub의 reopen 허용 여부/모든 부수 효과 미검증 |
| GH-02 수집 | 서버 opt-in, fixed GET repository/branches/PRs/compare | API/registry 활성 경로, default/protected/openPR/unmerged/uncertain/malformed/partial/permission/timeout/moving tips/동일 SHA 검증 | 실제 계정 미검증. 순차 조회의 시점 진단 |
| GH-02 remediation | **사용자 지시에 따라 지원하지 않음** | planner 제외, forged 선택/저장/preview/write/restore 거절, GH-02 tests HTTP mutation 0 | ADMIN/allow_writes도 실행 불가. 삭제/재생성/close 흉내 없음 |
| 네 POST / app.api.routes | package migration 및 기존 export 유지 | 기존 OpenAPI components/path 동일, app.api.Store 주입, 실제 HTTP | 새 public provider/state/필드 없음 |
| 인증/권한/영속성 | 기존 strict role/owner/scope/lease/UNKNOWN 정책 유지 | 기존 275 회귀 및 HTTP anonymous/foreign/mismatch 거절 | Supabase JWT의 asymmetric fixtures는 live JWKS 수용 증거가 아님 |
| Notion/Supabase adapters, LLM | 기존 구현 보존 | 기존 backend 회귀에 포함 | Step 2 신규 통합/확장/실계정 검증을 주장하지 않음 |

## GH-02 결과 읽기

서버 GitHub connection의 `branch_diagnostics` 생략 또는 false는 기존 PR 전용 동작이다. true만 branch 진단을 활성화한다. 문자열/숫자/null은 설정 단계에서 거절된다. HTTP body/query로 설정할 수 없다. 기존 ciphertext는 자동 변경하지 않으며 provision utility는 기존 workspace를 덮어쓰지 않는다.

scan Issue는 기존 필드에 다음과 같이 표현한다. 실제 branch 이름은 percent-encoded ID에 있고 PR 본문/제목은 필요 없다.

```json
{
  "id": "github:branch:feature%2Fdone",
  "target_resource": "github:branch:feature%2Fdone",
  "action_type": "DIAGNOSTIC_ONLY",
  "before": {"rule":"GH-02","classification":"safe_candidate","reason":"tip_reachable_in_default","tip_sha":"<40-hex>","default_tip_sha":"<40-hex>"},
  "after": {"rule":"GH-02","classification":"safe_candidate","reason":"tip_reachable_in_default","tip_sha":"<40-hex>","default_tip_sha":"<40-hex>"},
  "resource_ref": {"workspace_id":"<workspace-uuid>","saas_type":"github","id":"github:branch:feature%2Fdone"},
  "kind":"GH-02 orphan branch diagnostic",
  "severity":"Low"
}
```

이 JSON은 설명용 placeholder이며 실제 API 응답/증거가 아니다. `before==after`이고 건강 점수 차감 대상이 아니다. `safe_candidate`는 default/protection/PR/ancestry 확인 조건이 그 조회에서 충족되었다는 진단명이며 실행 허가가 아니다. 다른 결과는 `excluded` 또는 `unconfirmed`이고 reason에 원인을 남긴다. 전체 collection 오류는 sanitized error response/503으로 끝난다.

## 외부 설정 경계 — 비밀이 아닌 이름만 열거

현재 라이브 설정은 제공/사용되지 않았다. 운영자는 별도 승인된 live 단계에서 다음을 준비해야 한다. 여기서 값을 채팅으로 요청하지 않는다.

- GitHub: trusted `owner`, `repo`, 서버가 관리하는 `stale_days`, boolean `allow_writes`, optional boolean `branch_diagnostics`, `planner_mode=rule`. 앱 전용 토큰은 서버 private config 파일에서만 읽는다. `gh auth`/다른 agent credentials를 사용하지 않는다.
- GitHub 권한: PR metadata read, GH-02 branch/compare용 Contents read, 추후 명시적 승인된 PR close/reopen용 Pull requests write. 실제 접근/조직 정책은 아직 미검증이다.
- 암호화: `OPTIMESH_CONNECTION_KEY_FILE`; key 파일/비밀 connection JSON은 서버만 보유. 저장 시 workspaces.encrypted_token에는 Fernet ciphertext와 workspace/owner binding을 넣는다. 이 Step 2에서 기존 데이터를 덮어쓰는 migration/rotation 경로를 추가하지 않았다.
- Production identity/database: `OPTIMESH_AUTH_MODE=supabase`, `OPTIMESH_DATABASE_URL`, `OPTIMESH_JWT_ISSUER`, `OPTIMESH_JWT_AUDIENCE`, `OPTIMESH_JWKS_URL`, 서버 관리 `app_metadata.optimesh_role` 및 소유 workspace. 실제 Supabase/JWKS/TLS/multisession은 이번 범위 미검증이다.
- 변경 scope 정책: 기본 PM=notion, DEV=github/supabase, ADMIN=전체; 모든 역할 owner 범위. 서버 전용 `OPTIMESH_ROLE_SCOPES`로만 변경하며 요청 body가 정책을 만들 수 없다. scan/plan도 verified PM/DEV/ADMIN 없이는 거절한다. body actor_role은 검증 identity와 일치해야 한다.
- Step 2 mock quick-start: SaaS token 불필요. 기존 local init이 생성한 private auth key와 한 시간 유효 local signed JWT가 필요하고 실제 loopback peer만 허용한다. 익명 production fallback은 없다.

## 확인한 공식 문서

공식 REST 메서드/경로/permission/header/pagination/compare 의미를 확인했고 테스트 double은 해당 경로/요청을 검증한다. 공식 문서 접근과 실제 계정 호출은 구분한다.

- [PR list/get/update](https://docs.github.com/en/rest/pulls/pulls) — PR 목록/상태 update, read/write permissions.
- [Branches list/get](https://docs.github.com/en/rest/branches/branches) — protected 필드, branch protections/rulesets, per_page/page.
- [Compare two commits](https://docs.github.com/en/rest/commits/commits#compare-two-commits) — BASE...HEAD 및 compare metadata.

`Accept: application/vnd.github+json`, `X-GitHub-Api-Version: 2026-03-10`을 사용한다. HTTP origin은 `https://api.github.com`으로 고정하고 응답 안의 URL/link를 따라가지 않는다. 각 요청 timeout 8초, redirect/retry 없음. 목록은 100개/페이지·최대 10페이지, GH-02 전체 branch 수는 최대 100개다. 여러 GET 간 원격 동시 변경을 잠그지는 못한다. 미확인 결과를 자동 재시도/복원하지 않으며 remote exactly-once를 주장하지 않는다.
