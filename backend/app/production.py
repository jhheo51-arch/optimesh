"""Cloud process entrypoint: production auth only, no migrations or demo fallback."""
import os
from pathlib import Path
import tempfile

from .auth import Settings
from .private_files import write_private_bytes


def main():
    settings = Settings.from_env()
    if settings.auth_mode != 'supabase':
        raise ValueError('Cloud entrypoint requires verified production authentication')
    settings.validate()
    port = int(os.environ.get('PORT', '8000'))
    if not 1 <= port <= 65535:
        raise ValueError('Invalid PORT')
    workers = int(os.environ.get('WEB_CONCURRENCY', '1'))
    shutdown = int(os.environ.get('OPTIMESH_GRACEFUL_TIMEOUT', '30'))
    if workers < 1 or shutdown < 1:
        raise ValueError('Worker count and graceful timeout must be positive integers')
    from .cors import frontend_origin
    frontend_origin()  # Fail before opening a listener if CORS is misconfigured.
    # Cloud secret managers can provide the stable encryption key without baking
    # it into the image. A private temporary file keeps the existing vault contract.
    secret = os.environ.pop('OPTIMESH_CONNECTION_KEY', None)
    if secret and os.environ.get('OPTIMESH_CONNECTION_KEY_FILE'):
        raise ValueError('Configure only one connection key source')
    import uvicorn
    with tempfile.TemporaryDirectory(prefix='optimesh-private-') as directory:
        if secret:
            from cryptography.fernet import Fernet
            Fernet(secret.encode())  # Reject invalid keys before opening a listener.
            path = Path(directory) / 'connection.key'
            write_private_bytes(path, secret.encode())
            os.environ['OPTIMESH_CONNECTION_KEY_FILE'] = str(path)
        uvicorn.run('app.api:create_app', factory=True, host='0.0.0.0', port=port,
                    workers=workers, timeout_graceful_shutdown=shutdown,
                    proxy_headers=False, access_log=False, server_header=False)


if __name__ == '__main__':
    main()
