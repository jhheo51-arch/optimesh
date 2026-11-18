# Windows 키 파일 보안 수정

## 문제 정의

Windows 개발 준비에서 백엔드 452개 중 1개가 실패했다. 기존 구현은 `os.open(..., 0o600)`으로 키를 생성했고 검사도 Unix 모드만 비교했다. Windows에서는 이 값으로 다른 사용자의 접근 권한을 제한할 수 없으므로 검사만 통과시키는 변경으로 해결할 수 없다.

## 문제 해결

`backend/app/private_files.py`에 신규 비밀파일 생성 함수를 두었다. Unix에서는 기존 `O_EXCL`과 `0600`을 유지한다. Windows에서는 현재 프로세스 사용자 SID를 읽고, 해당 사용자만 FullControl을 갖는 보호된 DACL을 `CreateFileW`에 전달한다. 부모 폴더의 권한 상속과 파일 핸들 상속은 끄며 기존 파일에는 실패한다. 파일 생성 후 권한을 바꾸는 방식이 아니라 생성 순간부터 제한한다.

키 바이트를 쓰기 전에 해당 파일시스템의 지속적인 ACL 지원 여부도 확인한다. 권한 설정이나 지원 여부 확인에 실패하면 비밀 값을 쓰지 않는다. 이 경우 빈 파일이 남을 수 있으며 이를 성공으로 표시하거나 자동으로 덮어쓰지 않는다.

서버 연결 암호화 키 생성과 로컬 데모의 `auth.key`, JWT, identity 파일 생성이 같은 함수를 사용한다. 추가 패키지 없이 Python 표준 라이브러리와 Windows API만 사용한다. API, DB 계약, 잠금 파일과 프런트 코드는 변경하지 않았다.

기존 실패 검사는 유지하되 운영체제의 실제 보안 기준을 검사한다. Unix는 원래의 `0600` 비교를 그대로 수행한다. Windows는 생성 함수와 별개인 PowerShell `Get-Acl`로 소유자, 보호된 DACL, 허용 대상 1개, FullControl, 상속 없음까지 확인한다. 검사 도구가 실패해도 테스트가 실패한다.

참고한 공식 API 설명:

- [파일 생성 시 보안 설명자를 전달하는 방법](https://learn.microsoft.com/en-us/windows/win32/fileio/file-security-and-access-rights)
- [CreateFileW의 CREATE_NEW와 보안 매개변수](https://learn.microsoft.com/en-us/windows/win32/api/fileapi/nf-fileapi-createfilew)
- [SDDL과 보호된 DACL](https://learn.microsoft.com/en-us/windows/win32/secauthz/security-descriptor-string-format)

## 결과 검토

실행 환경은 Windows, Python 3.14, 프로젝트 `backend/.venv`다. 추가 보안 사례는 다음과 같다.

1. 시험용 부모 폴더에 Everyone 권한을 명시적으로 부여한 뒤에도, 한글과 공백을 포함한 새 파일에는 현재 사용자 권한만 남는다. 같은 경로 재생성은 실패하고 기존 내용과 권한은 유지된다.
2. 로컬 초기화가 만드는 키, JWT와 identity 파일 4개 모두 사용자 전용 ACL을 갖는다. 재초기화는 거절되고 기존 바이트는 유지된다.
3. 파일 권한 설정 실패를 주입하면 keygen은 실패를 반환하고 키 파일을 생성하지 않으며 내부 오류와 비밀 값을 출력하지 않는다.

기존 실패 검사와 추가 3개를 집중 실행하여 4개 모두 통과했다. 이후 전체 회귀는 **455 passed, 13 warnings**, 종료 코드 0으로 끝났다(67.88초). 기존 452개와 신규 3개이며 집중 실행 횟수를 더하지 않는다. 실패하거나 건너뛴 검사는 없다. 기존 의존성 deprecation 경고 13개는 이번 수정 대상이 아니다.

초기 보안 조회 검사는 PowerShell 7의 모듈 경로가 Windows PowerShell에 상속되어 실패했다. 검사 자식 프로세스에서 해당 환경변수만 제외해 Windows PowerShell이 자체 모듈을 찾도록 수정한 뒤 동일한 ACL 판정을 통과했다. 파일 권한 판정 자체는 완화하지 않았다.

재현 명령:

```powershell
Set-Location 'C:\STA Track\Codex\optimesh\backend'
.\.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider tests
```

### 사용 제한

기존에 만들어진 키 파일을 소급 변경하지 않는다. 출력 경로는 신뢰할 수 있는 운영자 디렉터리여야 하며, 같은 사용자로 실행되는 악성 프로그램이나 관리자 권한의 소유권 탈취까지 방어한다는 의미는 아니다. 권한 검사는 실제 Windows ACL 조회이며 다른 사용자 계정으로 로그인해 본 실험은 아니다. Unix 실행 재검증과 ACL 미지원 실제 파일시스템 실험은 수행하지 않았다. Hermes WSL과 손상된 DB는 사용하거나 변경하지 않았다.

### 앞으로 추진

프롬프트 5를 받으면 변경 범위를 대조해 구현한다. 이전 환경에서 생성한 실키를 재사용해야 하는 경우에는 먼저 해당 파일의 실제 ACL을 검사한다. 이번 생성 함수의 적용만으로 기존 파일까지 안전하다고 판단하지 않는다. 운영 환경 수락에는 대상 계정과 저장장치에서 별도의 검증이 필요하다.
