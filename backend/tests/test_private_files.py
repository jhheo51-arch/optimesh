import os
import subprocess
import sys

import pytest

from app import private_files


def test_private_file_ignores_broad_parent_and_never_overwrites(tmp_path, check_private_file):
    if os.name == 'nt':
        subprocess.run(['icacls.exe', str(tmp_path), '/grant', '*S-1-1-0:(OI)(CI)F'],
                       capture_output=True, check=True, timeout=30)
    else:
        tmp_path.chmod(0o777)
    path = tmp_path / '비밀 키.bin'
    private_files.write_private_bytes(path, b'test-only-secret\x00\n')
    check_private_file(path)
    assert path.read_bytes() == b'test-only-secret\x00\n'
    with pytest.raises(FileExistsError):
        private_files.write_private_bytes(path, b'replacement')
    assert path.read_bytes() == b'test-only-secret\x00\n'
    check_private_file(path)


def test_local_init_protects_all_credentials_and_refuses_overwrite(tmp_path, monkeypatch, check_private_file):
    from app.cli import main
    monkeypatch.setattr(sys, 'argv', ['cli', '--local-dir', str(tmp_path), 'init'])
    main()
    paths = [tmp_path / name for name in ('auth.key', 'admin.jwt', 'other.jwt', 'identities.json')]
    before = {path: path.read_bytes() for path in paths}
    for path in paths:
        check_private_file(path)
    with pytest.raises(SystemExit) as error:
        main()
    assert error.value.code == 2
    assert before == {path: path.read_bytes() for path in paths}


def test_keygen_permission_failure_is_not_reported_as_success(tmp_path, monkeypatch, capsys):
    from app.connection_setup import main
    path = tmp_path / 'server.key'
    def denied(*args, **kwargs):
        raise PermissionError('private-test-sentinel')
    if os.name == 'nt':
        monkeypatch.setattr(private_files, '_windows_private_fd', denied)
    else:
        monkeypatch.setattr(private_files.os, 'open', denied)
    monkeypatch.setattr(sys, 'argv', ['setup', 'keygen', '--out', str(path)])
    assert main() == 1
    assert not path.exists()
    output = capsys.readouterr().out
    assert 'Setup failed' in output and 'private-test-sentinel' not in output
