"""Explicit local provisioning and loopback server; tokens are private files, not logs."""
import argparse
import json
from pathlib import Path
import secrets
from uuid import uuid4
from .auth import Settings, issue_local_token
from .durable import Store
from .private_files import write_private_bytes

def private_write(path,body):
    write_private_bytes(path,body.encode('utf-8'))

def local_settings(directory):
    root=Path(directory).resolve()
    return Settings(auth_mode='local',database=str(root/'sandbox.sqlite'),local_secret=(root/'auth.key').read_text().strip())

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--local-dir',help='Explicit local-only mode directory; never used implicitly')
    commands=parser.add_subparsers(dest='command',required=True)
    commands.add_parser('init')
    serve=commands.add_parser('serve');serve.add_argument('--port',type=int,default=8000)
    serve.add_argument('--crm-demo', action='store_true', help='Enable shared synthetic CRM demo in local mode')
    serve.add_argument('--crm-live', action='store_true', help='Enable read-only Atlassian Cloud review on loopback')
    args=parser.parse_args()
    if args.command=='init':
        if not args.local_dir: parser.error('init requires --local-dir')
        root=Path(args.local_dir).resolve();root.mkdir(parents=True,exist_ok=True,mode=0o700)
        if (root/'auth.key').exists() or (root/'sandbox.sqlite').exists(): parser.error('local directory already initialized; refusing overwrite')
        private_write(root/'auth.key',secrets.token_urlsafe(48))
        settings=local_settings(root);store=Store(settings.database)
        entries=[]
        for label,role in [('admin','ADMIN'),('other','PM')]:
            user,wid=str(uuid4()),str(uuid4());store.create_workspace(user,wid)
            private_write(root/(label+'.jwt'),issue_local_token(settings,user,role))
            entries.append({'label':label,'user_id':user,'workspace_id':wid,'role':role,'token_file':str(root/(label+'.jwt'))})
        private_write(root/'identities.json',json.dumps(entries,indent=2))
        print(json.dumps({'mode':'local','identities_file':str(root/'identities.json'),'bind':'127.0.0.1'}))
    else:
        from .api import create_app
        import uvicorn
        settings=local_settings(args.local_dir) if args.local_dir else Settings.from_env()
        app = create_app(settings)
        if args.crm_live:
            if not args.local_dir:
                parser.error('--crm-live requires --local-dir')
            from .crm_live import mount_live_review
            mount_live_review(app, args.port)
            from .kafka_rehearsal import mount_kafka_rehearsal
            mount_kafka_rehearsal(app, Path(args.local_dir), args.port)
        if args.crm_demo:
            if not args.local_dir:
                parser.error('--crm-demo requires --local-dir')
            from .crm_demo import mount_crm_demo
            mount_crm_demo(app, Path(args.local_dir), args.port)
        uvicorn.run(app,host='127.0.0.1',port=args.port,proxy_headers=False,access_log=False)

if __name__=='__main__': main()
