"""Bounded FIX1 producer replay; installed tools; new ignored run; never writes QA originals."""
import os,sys,json,time,subprocess,signal,socket,urllib.request,sqlite3,shutil,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];FRONT=ROOT/'frontend';PY=ROOT/'backend/.venv/bin/python'
OUT=Path((FRONT/'.cache/fix1-run.txt').read_text().strip()).resolve()
if OUT.parent!=ROOT/'docs/step3/producer/evidence' or not OUT.name.startswith('run-fix1-'):raise RuntimeError('Invalid FIX1 run')
subprocess.run(['git','check-ignore','--quiet',str(OUT/'probe')],cwd=ROOT,check=True)
PHASE,LABEL=sys.argv[1:3]
if not LABEL.replace('-','').isalnum():raise RuntimeError('Invalid label')
PRIVATE=OUT/'private'/LABEL;PRIVATE.mkdir(mode=0o700,exist_ok=False)
for name in ['tmp','home','cache','font-cache']:(PRIVATE/name).mkdir(mode=0o700)
FD=os.open(PRIVATE/'tmp',os.O_RDONLY);TMP=f'/proc/{os.getpid()}/fd/{FD}'
ENV={k:os.environ[k] for k in ['PATH','LANG','LC_ALL','TZ'] if k in os.environ}
ENV.update(HOME=str(PRIVATE/'home'),TMPDIR=TMP,XDG_CACHE_HOME=str(PRIVATE/'cache'),XDG_CONFIG_HOME=str(PRIVATE/'home'),npm_config_cache=str(PRIVATE/'cache/npm'),NEXT_TELEMETRY_DISABLED='1',PYTHONDONTWRITEBYTECODE='1',LANGSMITH_TRACING='false',LANGCHAIN_TRACING_V2='false',NO_PROXY='127.0.0.1,localhost',QA_OUT=str(PRIVATE),PLAYWRIGHT_BROWSERS_PATH=str(FRONT/'.cache/ms-playwright'),LD_LIBRARY_PATH=str(FRONT/'.cache/browser-runtime/root/usr/lib/x86_64-linux-gnu'),FONTCONFIG_FILE=str(PRIVATE/'fonts.conf'))
font=(FRONT/'.cache/browser-runtime/fonts.conf').read_text();(PRIVATE/'fonts.conf').write_text(font.replace(str(FRONT/'.cache/browser-runtime/fonts-cache'),str(PRIVATE/'font-cache')))
INDEX=[];SERVERS=[];HANDLES=[];PORTS={};status=1
index_path=OUT/(LABEL+'-execution.json')
def index():index_path.write_text(json.dumps(INDEX,indent=2))
def run(name,args,cwd=FRONT,env=None,timeout=240,require=True):
 argv=[str(x) for x in args];start=time.monotonic()
 with (OUT/(LABEL+'-'+name+'.stdout.log')).open('xb') as o,(OUT/(LABEL+'-'+name+'.stderr.log')).open('xb') as e:
  p=subprocess.Popen(argv,cwd=cwd,env=env or ENV,stdout=o,stderr=e,start_new_session=True)
  timed=False
  try:rc=p.wait(timeout=timeout)
  except subprocess.TimeoutExpired:timed=True;os.killpg(p.pid,signal.SIGKILL);rc=p.wait()
 row={'name':name,'argv':argv,'cwd':str(cwd),'rc':rc,'timeout':timed,'seconds':time.monotonic()-start,'stdout':LABEL+'-'+name+'.stdout.log','stderr':LABEL+'-'+name+'.stderr.log','provenance':'FIX1 producer verification, not independent acceptance'};INDEX.append(row);index();print(name+' RC='+str(rc),flush=True)
 if require and rc:raise RuntimeError(name+' failed')
 return rc
def start(name,args,env,cwd=FRONT):
 argv=[str(x) for x in args];o=(OUT/(LABEL+'-'+name+'.stdout.log')).open('xb');e=(OUT/(LABEL+'-'+name+'.stderr.log')).open('xb');HANDLES.extend([o,e]);p=subprocess.Popen(argv,cwd=cwd,env=env,stdout=o,stderr=e,start_new_session=True);SERVERS.append((name,p,argv,str(cwd)));return p
def ready(url,p):
 for _ in range(150):
  if p.poll() is not None:raise RuntimeError('Owned server exited before ready')
  try:
   with urllib.request.urlopen(url,timeout=.5) as r:
    if r.status==200:return
  except Exception:time.sleep(.2)
 raise RuntimeError('Readiness timeout')
def port():
 with socket.socket() as s:s.bind(('127.0.0.1',0));return s.getsockname()[1]
def post(base,path,body,fixture):
 req=urllib.request.Request(base+path,method='POST',data=json.dumps(body).encode(),headers={'Content-Type':'application/json','Authorization':'Bearer '+(fixture/'admin.jwt').read_text().strip()})
 with urllib.request.urlopen(req,timeout=15) as r:assert r.status==200;return json.loads(r.read())
def values(fixture,wid):
 db=sqlite3.connect('file:'+str(fixture/'sandbox.sqlite')+'?mode=ro',uri=True);data={i:json.loads(m)['value'] for i,m in db.execute('select id,metadata from optimesh_resources where workspace_id=?',(wid,))};db.close();return data
def boot(name,fixture,mirror,partial=False):
 bp,fp=port(),port();bbase='http://127.0.0.1:'+str(bp);abase='http://127.0.0.1:'+str(fp);PORTS[name]={'backend':bp,'next':fp}
 env={**ENV,'PYTHONPATH':str(OUT/'helpers')+os.pathsep+str(ROOT/'backend'),'QA_FIXTURE':str(fixture),'QA_APP':abase,'QA_BACKEND':bbase,'OPTIMESH_APP_ORIGIN':abase,'OPTIMESH_BACKEND_URL':bbase,'OPTIMESH_LOCAL_DEMO':'1','OPTIMESH_ALLOW_LOCAL_PRODUCTION_BUILD':'1','OPTIMESH_LOCAL_DATA_DIR':str(fixture)}
 args=[PY,'-B','-m','uvicorn','fix1_partial_server:app','--host','127.0.0.1','--port',str(bp),'--no-access-log','--no-proxy-headers'] if partial else [PY,'-B','-m','app.cli','--local-dir',fixture,'serve','--port',str(bp)]
 b=start(name+'-backend',args,env,ROOT/'backend');ready(bbase+'/openapi.json',b)
 n=start(name+'-next',['node',FRONT/'node_modules/next/dist/bin/next','start','--hostname','127.0.0.1','--port',str(fp)],env,mirror);ready(abase+'/api/session',n)
 with urllib.request.urlopen(bbase+'/openapi.json') as r:wire=json.load(r)
 assert len([p for p,v in wire['paths'].items() if 'post' in v])==4
 (OUT/(LABEL+'-'+name+'-openapi.json')).write_text(json.dumps(wire,indent=2));return env,bbase,abase
try:
 if PHASE=='checks':
  bootstrap=OUT/'helpers/unit-bootstrap.mjs';bootstrap.write_bytes((ROOT/'docs/step3/evidence/independent-qa1/unit-bootstrap.mjs').read_bytes())
  tests=sorted((FRONT/'tests').glob('*.test.ts*'));run('unit',['node','--import','tsx','--import',bootstrap,'--test',*tests]);run('typecheck',['node','node_modules/typescript/bin/tsc','--noEmit','--incremental','false'])
  mirror=PRIVATE/'build-input';mirror.mkdir();inputs={}
  for p in FRONT.rglob('*'):
   rel=p.relative_to(FRONT)
   if not p.is_file() or any(x in {'node_modules','.next','.cache','__pycache__'} for x in rel.parts) or p.name=='tsconfig.tsbuildinfo' or p.name.startswith('.env') and p.name!='.env.example':continue
   q=mirror/rel;q.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,q);inputs[str(rel)]=hashlib.sha256(p.read_bytes()).hexdigest()
  (mirror/'node_modules').symlink_to(FRONT/'node_modules',target_is_directory=True)
  run('build',['node',FRONT/'node_modules/next/dist/bin/next','build','--webpack'],cwd=mirror,timeout=300)
  proof={'build_input':str(mirror),'build_id':(mirror/'.next/BUILD_ID').read_text().strip(),'inputs':inputs,'src':{str(p.relative_to(FRONT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in (FRONT/'src').rglob('*') if p.is_file()}}
  (OUT/(LABEL+'-build.json')).write_text(json.dumps(proof,indent=2));(FRONT/'.cache/fix1-build.txt').write_text(str(OUT/(LABEL+'-build.json')))
 elif PHASE=='browser':
  proof=json.loads(Path((FRONT/'.cache/fix1-build.txt').read_text()).read_text());mirror=Path(proof['build_input']);assert all(hashlib.sha256((FRONT/p).read_bytes()).hexdigest()==h for p,h in proof['src'].items())
  run('launch',['node','scripts/browser-probe.mjs'],timeout=30)
  fixture=PRIVATE/'normal';run('fixture-init',[PY,'-B','-m','app.cli','--local-dir',fixture,'init'],cwd=ROOT/'backend');env,bbase,abase=boot('normal',fixture,mirror)
  env.update(STEP3_EVIDENCE=str(OUT),STEP3_LABEL=LABEL+'-roles',OPTIMESH_APP_ORIGIN=abase)
  run('roles-browser',['node','scripts/step3-browser.mjs'],env=env)
  roles=json.loads((OUT/(LABEL+'-roles-browser.json')).read_text());assert values(fixture,roles['workspace'])==roles['initial_values']
  db=sqlite3.connect('file:'+str(fixture/'sandbox.sqlite')+'?mode=ro',uri=True);assert db.execute('select status from execution_plans where id=?',(roles['rejected_plan'],)).fetchone()[0]=='PENDING';assert db.execute('select count(*) from audit_logs where plan_id=?',(roles['rejected_plan'],)).fetchone()[0]==0;db.close()
  expiry=PRIVATE/'expiry';expiry.mkdir(mode=0o700)
  for name in ['auth.key','identities.json']:shutil.copyfile(fixture/name,expiry/name);(expiry/name).chmod(0o600)
  mint="import json,sys;from pathlib import Path;from app.cli import local_settings;from app.auth import issue_local_token;p=Path(sys.argv[1]);i=json.loads((p/'identities.json').read_text())[0];(p/'admin.jwt').write_text(issue_local_token(local_settings(p),i['user_id'],'ADMIN',expires_in=8));(p/'admin.jwt').chmod(0o600)"
  run('expiry-mint',[PY,'-B','-c',mint,expiry],cwd=ROOT/'backend');ep=port();PORTS['expiry']={'next':ep};expenv={**env,'OPTIMESH_APP_ORIGIN':'http://127.0.0.1:'+str(ep),'OPTIMESH_LOCAL_DATA_DIR':str(expiry)}
  p=start('expiry-next',['node',FRONT/'node_modules/next/dist/bin/next','start','--hostname','127.0.0.1','--port',str(ep)],expenv,mirror);ready(expenv['OPTIMESH_APP_ORIGIN']+'/api/session',p);run('expiry-browser',['node','scripts/step3-expiry.mjs'],env=expenv,timeout=35)
  partial=PRIVATE/'partial';run('partial-init',[PY,'-B','-m','app.cli','--local-dir',partial,'init'],cwd=ROOT/'backend');env,bbase,abase=boot('partial',partial,mirror,True)
  replay=OUT/(LABEL+'-replay-browser');replay.mkdir();env.update(QA_OUT=str(replay),FIX1_OUT=str(OUT),FIX1_LABEL=LABEL,FIX1_FIXTURE=str(partial),FIX1_PY=str(PY),FIX1_SEVERITY_HELPER=str(OUT/'helpers/severity_fixture.py'))
  run('original-r1-browser',['node',OUT/'helpers/browser-findings.mjs','r1'],env=env,timeout=90)
  r1=json.loads((replay/'r1-executed.json').read_text());restored=post(bbase,'/api/v1/plan/'+r1['plan_id']+'/rollback',{'actor_role':'ADMIN'},partial);assert restored['status']=='ROLLED_BACK'
  run('original-r3-browser',['node',OUT/'helpers/browser-findings.mjs','r3'],env=env,timeout=90)
  r3=json.loads((replay/'r3-executed.json').read_text());restored=post(bbase,'/api/v1/plan/'+r3['plan_id']+'/rollback',{'actor_role':'ADMIN'},partial);assert restored['status']=='ROLLED_BACK'
  run('fix1-browser',['node','scripts/step3-fix1-browser.mjs'],env=env,timeout=150)
  result=json.loads((OUT/(LABEL+'-fix1-browser.json')).read_text());assert values(partial,result['workspace'])==result['initial_values']
  db=sqlite3.connect('file:'+str(partial/'sandbox.sqlite')+'?mode=ro',uri=True);state=db.execute('select status from execution_plans where id=?',(result['partial_plan'],)).fetchone()[0];audits=db.execute('select count(*) from audit_logs where plan_id=?',(result['partial_plan'],)).fetchone()[0];db.close();assert state=='ROLLED_BACK' and audits==3
  (OUT/(LABEL+'-db.json')).write_text(json.dumps({'full_roles_exactly_restored':True,'Reject_server_PENDING_audits0':True,'partial_exactly_restored':True,'partial_status':state,'partial_audits':audits},indent=2))
 else:raise RuntimeError('Use checks/browser')
 status=0
except Exception as e:print(type(e).__name__+': '+str(e),flush=True)
finally:
 cleanup=[]
 for name,p,argv,cwd in SERVERS:
  if p.poll() is None:
   os.killpg(p.pid,signal.SIGTERM)
   try:p.wait(timeout=8)
   except subprocess.TimeoutExpired:os.killpg(p.pid,signal.SIGKILL);p.wait(timeout=3)
  row={'name':name,'argv':argv,'cwd':cwd,'rc':p.returncode,'running':p.poll() is None,'stdout':LABEL+'-'+name+'.stdout.log','stderr':LABEL+'-'+name+'.stderr.log','intentional_SIGTERM':True};cleanup.append(row);INDEX.append(row)
 for f in HANDLES:f.close()
 index();(OUT/(LABEL+'-status.json')).write_text(json.dumps({'rc':status,'servers':cleanup,'ports':PORTS,'owned_tmp_physical':str(PRIVATE/'tmp')},indent=2));os.close(FD)
sys.exit(status)
