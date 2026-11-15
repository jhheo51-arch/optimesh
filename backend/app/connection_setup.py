"""Server/operator-only encrypted provisioning. No HTTP setup endpoint or overwrite."""
import argparse
import json
import os
from pathlib import Path
from cryptography.fernet import Fernet
from .adapters.config import ConnectionVault,provision_connection
from .durable import Store,DomainError

def main():
    p=argparse.ArgumentParser(description='Trusted operator utility; never pass tokens as arguments')
    sub=p.add_subparsers(dest='command',required=True)
    key=sub.add_parser('keygen');key.add_argument('--out',required=True)
    provision=sub.add_parser('provision');provision.add_argument('--workspace-id',required=True);provision.add_argument('--owner-id',required=True);provision.add_argument('--config-file',required=True)
    provision.add_argument('--local-database',help='Explicit dev/test SQLite path; production DSN is environment-only')
    args=p.parse_args()
    try:
        if args.command=='keygen':
            fd=os.open(args.out,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
            with os.fdopen(fd,'wb') as f:f.write(Fernet.generate_key()+b'\n')
            print('Server key file created with mode 0600; key value not printed')
            return 0
        database=args.local_database or os.environ.get('OPTIMESH_DATABASE_URL')
        if not database or (args.local_database and '://' in database):raise DomainError('database_setup_required',503)
        vault=ConnectionVault.from_env()
        if vault is None:raise DomainError('connection_key_required',503)
        raw=Path(args.config_file).read_bytes()
        if len(raw)>65536:raise DomainError('connection_config_invalid',503)
        cfg=json.loads(raw)
        provision_connection(Store(database),vault,args.workspace_id,args.owner_id,cfg)
        print('Encrypted connection provisioned in a NEW workspace; no SaaS request made; no token printed')
        return 0
    except FileExistsError:
        print('Setup refused: target already exists; no overwrite');return 1
    except Exception:
        # No traceback/config/DSN/credential reflection from an operator mistake.
        print('Setup failed: validate trusted configuration, key, ownership and database; no credentials printed');return 1

if __name__=='__main__':raise SystemExit(main())
