import json
import os
import subprocess

import pytest


@pytest.fixture
def check_private_file():
    def check(path):
        if os.name != 'nt':
            assert path.stat().st_mode & 0o777 == 0o600
            return
        # Independent OS readback; do not trust the writer's own descriptor.
        result = subprocess.run(
            ['powershell.exe', '-NoProfile', '-NonInteractive', '-Command', '''
$ErrorActionPreference='Stop'
$acl=Get-Acl -LiteralPath $env:OPTIMESH_TEST_PRIVATE_PATH
$sid=[System.Security.Principal.WindowsIdentity]::GetCurrent().User.Value
$rules=@($acl.GetAccessRules($true,$true,[System.Security.Principal.SecurityIdentifier]) | ForEach-Object {
    @{sid=$_.IdentityReference.Value; rights=[int]$_.FileSystemRights; type=[int]$_.AccessControlType; inherited=$_.IsInherited}
})
@{user=$sid; owner=$acl.GetOwner([System.Security.Principal.SecurityIdentifier]).Value; protected=$acl.AreAccessRulesProtected; rules=$rules} | ConvertTo-Json -Depth 4 -Compress
'''],
            env={**{key: value for key, value in os.environ.items() if key.upper() != 'PSMODULEPATH'},
                 'OPTIMESH_TEST_PRIVATE_PATH': str(path)},
            capture_output=True, text=True, timeout=30,
        )
        assert result.returncode == 0, result.stderr
        acl = json.loads(result.stdout)
        assert acl['owner'] == acl['user']
        assert acl['protected'] is True
        assert acl['rules'] == [{'sid': acl['user'], 'rights': 2032127,
                                 'type': 0, 'inherited': False}]  # FullControl, Allow
    return check
