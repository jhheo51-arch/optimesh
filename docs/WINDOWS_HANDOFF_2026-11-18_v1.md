# Windows 작업 인계와 검증 기록

확인일: 2026-11-18 KST.

## 문제 정의

Hermes WSL 연결의 세션 저장 오류와 별개로, GitHub에 저장된 OptiMesh를 Windows에서 이어서 개발할 수 있도록 준비한다. 이번 작업은 프롬프트 5 구현이나 배포를 포함하지 않는다.

## 문제 해결

- 위치: `C:\STA Track\Codex\optimesh`
- 원격: `https://github.com/jhheo51-arch/optimesh.git`, 비공개 저장소, `main`.
- 내려받은 기준: `3bd17982f99ea958046dc36e20355762d4ae5e9f`.
- 프롬프트 4는 `step4/ACCEPTANCE.md`의 한정된 로컬 수락 범위에서 완료다. 프롬프트 5를 받아 기존 계약과 방향에 대조한 뒤 이어간다.
- Python 3.14 가상환경을 `backend/.venv`에 생성하고 `requirements.lock`으로 설치했다. Node v24.19.0, npm 11.17.0에서 frontend/backend의 잠금 파일대로 설치했다. 전역 패키지와 잠금 파일은 바꾸지 않았다.
- 프런트 테스트 2개 파일의 임시 폴더만 `node:os`의 `tmpdir()`로 바꿨다. 이전 Hermes의 고정 경로와 존재하지 않는 `.cache`를 참조하던 문제를 제거했다. 제품 소스와 테스트 판정식은 바꾸지 않았다.
- Hermes의 세션 DB, WAL, 대화 JSONL, 키를 프로젝트에 복사하지 않았다. 이 프로젝트의 개발과 검사는 Windows에서 수행한다.

## 결과 검토

| 실제 실행 | 결과 |
|---|---|
| backend 전체 pytest | 451 passed, 1 failed, 13 warnings |
| 프롬프트 4 governance pytest | 5 passed, 13 warnings (전체 452개에 포함) |
| 프런트 최초 검사 | 31 passed, 임시 경로 실패 4개 |
| 임시 경로 수정 후 프런트 검사 | 35 passed, 0 failed |
| TypeScript 형식 검사 | 종료 코드 0 |
| Next.js production build | 종료 코드 0 |
| 격리 PGlite SQL | 14 checks 통과, 실제 Supabase 미적용 |
| app.cli --help | 종료 코드 0, init/serve만 제공 |

백엔드 실패는 `tests/test_stage_b_adapters.py::test_setup_utility_exclusive_files_and_encrypted_provision`이다. `key.stat().st_mode & 0o777 == 0o600` 비교가 Windows에서 맞지 않는다. Windows 접근 권한(ACL)의 안전성을 확인한 것이 아니므로 검사를 제거하거나 성공으로 바꾸지 않았다. 기존 LangSmith deprecation 경고 13개도 남아 있다.

### Windows 실행 방법

이전 Linux용 helper 대신 아래 경로를 쓴다. 아래 실행 예시는 준비된 명령이며 이번 작업에서 웹 서버나 브라우저 화면을 실행 검증한 기록은 아니다. 예시는 로컬 Mock 전용이며 실제 SaaS 키를 넣지 않는다.

터미널 A:

```powershell
Set-Location 'C:\STA Track\Codex\optimesh\backend'
# 기존 경로이면 다른 날짜와 버전의 새 이름을 사용한다.
.\.venv\Scripts\python.exe -m app.cli --local-dir .data/demo-2026-11-18-v1 init
.\.venv\Scripts\python.exe -m app.cli --local-dir .data/demo-2026-11-18-v1 serve --port 8100
```

터미널 B:

```powershell
Set-Location 'C:\STA Track\Codex\optimesh\frontend'
$env:OPTIMESH_APP_ORIGIN='http://127.0.0.1:3100'
$env:OPTIMESH_BACKEND_URL='http://127.0.0.1:8100'
$env:OPTIMESH_LOCAL_DEMO='1'
$env:OPTIMESH_ALLOW_LOCAL_PRODUCTION_BUILD='1'
$env:OPTIMESH_LOCAL_DATA_DIR='C:\STA Track\Codex\optimesh\backend\.data\demo-2026-11-18-v1'
npm.cmd start -- --port 3100
```

브라우저에서 `http://127.0.0.1:3100`을 연다. Mock Sandbox를 켜고 Quick Scan으로 초기 55점과 이슈 5개를 확인한다. 이후 흐름은 루트 README를 따른다. 토큰은 파일에서 서버가 읽으며 화면이나 로그에 붙여 넣지 않는다. 코드 변경 후에는 `npm.cmd run build`를 다시 실행한다. CSP와 충돌하는 과거 dev 실행 예시보다 루트 README의 production build/start를 우선한다.

### Hermes 오류의 관찰 사실

사용자는 WSL 연결에서 경고가 나왔다고 확인했다. Windows Hermes desktop 로그에는 WSL 프로필 세션 조회의 DB 손상 503이 기록되어 있다. WSL에서 여러 폴더 조회가 `Input/output error`로 실패했고 Hermes CLI는 설치 잠금 파일을 열다가 `Read-only file system`으로 실패했다. `/proc/mounts`에서 루트가 `/dev/sdd`, ext4이며 `emergency_ro` 상태임을 확인했다. `findmnt`와 `df` 실행 자체도 입출력 오류로 실패했다.

이는 파일시스템 문제를 함께 점검해야 한다는 근거다. 디스크 손상, 가상 디스크 문제 등 최초 원인은 확정하지 못했다. Windows C 드라이브의 남은 공간은 확인 시 약 7.3 GB였으며, 공간 부족이 사고 원인이었다고 단정하지 않는다.

경고는 검색 인덱스만의 오류가 아니라 세션 DB 구조 손상 감지 후 쓰기와 재열기를 차단한 상태다. 공식 지침은 모든 쓰기 프로세스를 중지하고 오프라인에서 복구하는 것이다. `--inspect-only`는 검사이며 수리가 아니다. 복구 출력도 기존 활성 DB를 자동 교체하지 않는다.

- [공식 DB 복구 문서](https://github.com/NousResearch/hermes-agent/blob/main/website/docs/developer-guide/state-db-recovery.md)
- [공식 저장소의 복구 안내](https://github.com/NousResearch/hermes-agent/issues/132792)

이번 작업에서는 Hermes 중지, WSL 종료, DB 검사/복구, DB 교체, WAL 삭제, 재마운트, 파일시스템 수리, 가상 디스크 백업을 실행하지 않았다. 읽기 전용 오류가 난 뒤 Hermes를 반복 실행하지 않았다.

### 사용 제한

- 이번 준비는 Hermes/WSL을 고쳤거나 DB 손상의 재발을 막았다는 판정이 아니다. 현재 OptiMesh 작업에서 그 손상 환경과 DB를 사용하지 않도록 분리했다.
- 프롬프트 4의 과거 로컬 수락과 이번 Windows 환경의 전체 검사 실패 1개를 구분한다. 실제 SaaS, LLM, 배포, 운영 인증, Windows 비밀파일 ACL과 새 브라우저 흐름은 미검증이다.
- DB, 키, 의존성 폴더와 과거 원시 증거는 GitHub에 없고 이번 Git 복제에도 없다. Git은 소스 보존 수단이며 실행 중인 DB의 일관된 백업을 대신하지 않는다.

### 앞으로 추진

1. 프롬프트 5를 받으면 기존 구현, 고정 계약, 제품 방향과 대조해 한정된 작업을 시작한다. 변경과 검증을 로컬 커밋으로 보존하며 푸시는 사용자 지시 후 진행한다.
2. Windows에서 실제 키 저장 기능을 사용할 단계에는 ACL 설정과 검증을 먼저 다룬다. Unix 파일 권한 검사를 지워 통과시키지 않는다.
3. Hermes 복구는 다른 WSL 작업과 실행 중인 프로세스를 확인한 뒤 전체 쓰기를 멈추는 것부터 진행한다. 현재 읽기 전용 파일시스템을 강제로 읽기/쓰기로 전환하지 않는다.
4. 충분한 별도 저장 공간에 WSL 가상 디스크와 세션 원본을 보존한 뒤 파일시스템을 오프라인 점검한다. DB와 WAL/SHM은 한 묶음이며 실행 중에 따로 복사하거나 삭제하지 않는다.
5. 저장 환경을 정상화한 뒤 공식 `sessions recover --source <보존된 state.db> --inspect-only`로 검사한다. 필요하면 다른 출력 파일로 복구하고 구조, 세션/메시지 보존, JSONL과 pending spool을 검증한다. 검증된 복구본이나 스냅샷으로 전환하기 전까지 원본을 보존한다.

Hermes 복구 완료 기준은 파일시스템 정상, 보존본 확보, 복구 DB 검증, 재시작 후 읽기/쓰기 검증이다. 재발 원인 확인 없이 단순 재시작만으로 완료 처리하지 않는다.
