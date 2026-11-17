# Step3 로컬 설정 / 재검증

설치된 frontend node_modules, backend venv, Chromium 및 `frontend/.cache/browser-runtime`을 재사용한다. 이번 작업은 install/upgrade/download를 수행하지 않았다. 의존성·브라우저가 없는 환경에서 이 문서를 이유로 자동 설치하지 말고 부모에게 준비 상태를 알린다.

수동 실행은 frontend README의 서버 전용 Origin/backend/local fixture 설정을 유지한다. UI 시작은 **Mock Sandbox 켜기 → Quick Scan → 명령 → 계획 → 역할에 맞는 선택 → 승인 확인 → 검증 → 롤백 확인**이다. `전체 문제 해결` 또는 `fix ids: pr-1,table-1`을 현재 rules planner가 처리한다. 임의 자연어를 live AI로 해석하지 않는다.

Production에서는 Mock/역할 전환이 잠겨 있다. 실제 Auth 설정과 sign-in은 기존 Supabase 서버 경로를 사용한다. 브라우저에 JWT·키·identity 경로·backend URL을 넣지 않는다. 로컬 demo는 기존 explicit opt-in 및127.0.0.1 bind만 사용하고 proxy/public network에 노출하지 않는다.

## 제작 증거 실행기

루트 cwd에서 아래처럼 **새 ignored run**을 먼저 준비한다. 비밀·DB·raw 로그는 이 경로 및 frontend ignored cache 밖으로 내보내지 않는다.

```bash
python3 - <<'PY'
from pathlib import Path
import datetime,subprocess
run=Path('docs/step3/producer/evidence')/('run-'+datetime.datetime.now().strftime('%Y%m%d-%H%M%S'))
subprocess.run(['git','check-ignore','--quiet',str(run/'probe')],check=True)
run.mkdir(parents=True,exist_ok=False)
(run/'private').mkdir(mode=0o700)
Path('frontend/.cache/step3-run.txt').write_text(str(run.resolve()))
PY
python3 frontend/scripts/step3-verify.py checks fresh-checks
python3 frontend/scripts/step3-verify.py browser fresh-browser
```

각 label은 그 run에서 한 번만 사용한다. 실행기는 `x` 파일 생성과 private `exist_ok=False`로 덮어쓰기를 거부한다. tests/type/build 및 browser 단계는 서로 분리되며 앱 변경 뒤에는 checks로 새 빌드를 먼저 만든다. 앱이 바뀌지 않은 도구/브라우저 재시도에서 같은 빌드를 새 label로 재사용할 수 있으나 검사 수를 합산하지 않는다.

실행기는 loopback 빈 포트의 uvicorn/Next 및 별도 만료 Next를 시작하고 종료한다. backend 코드 쓰기를 막기 위해 `PYTHONDONTWRITEBYTECODE=1`을 설정한다. HOME/XDG cache/fixture DB는 새 ignored private 하위, Chromium socket TMPDIR은 길이 제한 때문에 짧은 `frontend/.cache/t<hash>` 하위이며 종료 시 소유 경로만 삭제한다. fonts/library/browser cache는 기존 frontend 로컬 경로다. 기존 보안 테스트 일부의 고정된 전용 Hermes scratch 경로는 원래 assertion을 보존하기 위해 변경하지 않았고, 이번 일괄 실행에서 해당 생성도 명시적으로 승인받았다. 호스트 정책상 막히면 실행기 단위의 정확한 in-scope 승인을 요청하며 sandbox 전체 권한을 바꾸지 않는다.

동일4POST backend에만 scan/plan/approve/rollback을 보낸다. role PATCH는 frontend session만 교체한다. 단기 만료 검사는 같은 전용 테스트 키/owner의8초 fixture JWT를 ignored private에 만들어 실제401을 관측한다. 앱에 test TTL bypass나 임의 토큰 입력 route를 추가하지 않았다.

stdout/stderr 및 각 child RC는 label별로 분리된다. 종료의 -15/143은 의도된 서버 SIGTERM이며 일반 검증 child RC와 구분한다. raw/private identity, 사용자 credential, cookies, DB, 브라우저 profile, .next 또는 evidence를 commit하지 않는다. 정제 보고3개와 frontend 소스만 부모가 검토·동결할 수 있다. 이 소유자는 commit/push나 배포하지 않는다.
