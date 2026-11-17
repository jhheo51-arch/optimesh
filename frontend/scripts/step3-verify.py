"""Step3 only: installed dependencies/browser, ignored private fixtures, bounded owned processes."""
import os,sys,json,time,subprocess,signal,urllib.request,sqlite3,shutil,hashlib,socket
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];FRONT=ROOT/'frontend'
RUN=Path((FRONT/'.cache/step3-run.txt').read_text().strip()).resolve()
if RUN.parent!=ROOT/'docs/step3/producer/evidence':raise RuntimeError('Invalid owned evidence path')
subprocess.run(['git','check-ignore','--quiet',str(RUN/'probe')],cwd=ROOT,check=True)
PHASE=sys.argv[1];LABEL=sys.argv[2]
if not LABEL.replace('-','').isalnum():raise RuntimeError('Invalid label')
PRIVATE=RUN/'private'/LABEL;PRIVATE.mkdir(mode=0o700,exist_ok=False)
for name in ['tmp','home','cache']:(PRIVATE/name).mkdir(mode=0o700)
# Linux AF_UNIX paths are limited; keep browser sockets in a short ignored owned cache.
SHORT=FRONT/'.cache'/('t'+hashlib.sha256((RUN.name+LABEL).encode()).hexdigest()[:4]);SHORT.mkdir(mode=0o700,exist_ok=False)
runtime=FRONT/'.cache/browser-runtime';ENV={**os.environ,'HOME':str(PRIVATE/'home'),'TMPDIR':str(SHORT),'XDG_CACHE_HOME':str(PRIVATE/'cache'),'npm_config_cache':str(FRONT/'.cache/npm'),'NEXT_TELEMETRY_DISABLED':'1','PYTHONDONTWRITEBYTECODE':'1','PLAYWRIGHT_BROWSERS_PATH':str(FRONT/'.cache/ms-playwright'),'LD_LIBRARY_PATH':str(runtime/'root/usr/lib/x86_64-linux-gnu'),'FONTCONFIG_FILE':str(runtime/'fonts.conf')}
results={};children=[];logs=[]
def run(name,args,cwd=FRONT,env=ENV,timeout=240):
 with (RUN/(LABEL+'-'+name+'.stdout.log')).open('x') as out,(RUN/(LABEL+'-'+name+'.stderr.log')).open('x') as err:
  p=subprocess.Popen(args,cwd=cwd,env=env,stdout=out,stderr=err,start_new_session=True)
  try:rc=p.wait(timeout=timeout)
  except subprocess.TimeoutExpired:os.killpg(p.pid,signal.SIGKILL);p.wait();rc=124
 results[name]=rc;print(name+' RC='+str(rc),flush=True)
 if rc:raise RuntimeError(name+' failed')
def start(name,args,env,cwd=FRONT):
 out=(RUN/(LABEL+'-'+name+'.stdout.log')).open('x');err=(RUN/(LABEL+'-'+name+'.stderr.log')).open('x');logs.extend([out,err]);p=subprocess.Popen(args,cwd=cwd,env=env,stdout=out,stderr=err,start_new_session=True);children.append((name,p));return p
def ready(url,p):
 for _ in range(120):
  if p.poll() is not None:raise RuntimeError('Owned server exited')
  try:
   with urllib.request.urlopen(url,timeout=1) as r:
    if r.status==200:return
  except Exception:time.sleep(.25)
 raise RuntimeError('Readiness timeout')
try:
 if PHASE=='checks':
  run('unit',['npm','test']);run('typecheck',['npm','run','typecheck']);run('build',['npm','run','build'],timeout=300)
  (RUN/(LABEL+'-build-provenance.json')).write_text(json.dumps({'build_id':(FRONT/'.next/BUILD_ID').read_text().strip(),'source_hashes':{str(p.relative_to(FRONT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in (FRONT/'src').rglob('*') if p.is_file()}},indent=2))
 elif PHASE=='browser':
  def free_port():
   with socket.socket() as sock:sock.bind(('127.0.0.1',0));return sock.getsockname()[1]
  backend_port,app_port,expiry_port=free_port(),free_port(),free_port()
  backend_origin='http://127.0.0.1:'+str(backend_port)
  app_origin='http://127.0.0.1:'+str(app_port)
  expiry_origin='http://127.0.0.1:'+str(expiry_port)
  (RUN/(LABEL+'-ports.json')).write_text(json.dumps({'backend':backend_port,'next':app_port,'expiry':expiry_port},indent=2))
  run('launch',['node','scripts/browser-probe.mjs'],timeout=30)
  fixture=PRIVATE/'fixture';run('fixture-init',[str(ROOT/'backend/.venv/bin/python'),'-m','app.cli','--local-dir',str(fixture),'init'],cwd=ROOT/'backend')
  backend=start('backend',[str(ROOT/'backend/.venv/bin/python'),'-m','app.cli','--local-dir',str(fixture),'serve','--port',str(backend_port)],ENV,ROOT/'backend');ready(backend_origin+'/openapi.json',backend)
  with urllib.request.urlopen(backend_origin+'/openapi.json',timeout=3) as response:(RUN/(LABEL+'-runtime-openapi.json')).write_bytes(response.read())
  env={**ENV,'OPTIMESH_APP_ORIGIN':app_origin,'OPTIMESH_BACKEND_URL':backend_origin,'OPTIMESH_LOCAL_DEMO':'1','OPTIMESH_ALLOW_LOCAL_PRODUCTION_BUILD':'1','OPTIMESH_LOCAL_DATA_DIR':str(fixture),'STEP3_EVIDENCE':str(RUN),'STEP3_LABEL':LABEL}
  app=start('next',['node','node_modules/next/dist/bin/next','start','--hostname','127.0.0.1','--port',str(app_port)],env);ready(env['OPTIMESH_APP_ORIGIN']+'/api/session',app)
  run('browser',['node','scripts/step3-browser.mjs'],env=env,timeout=240)
  browser=json.loads((RUN/(LABEL+'-browser.json')).read_text())
  db=sqlite3.connect('file:'+str(fixture/'sandbox.sqlite')+'?mode=ro',uri=True)
  rejected=browser['rejected_plan'];assert db.execute('select status from execution_plans where id=?',(rejected,)).fetchone()[0]=='PENDING';assert db.execute('select count(*) from audit_logs where plan_id=?',(rejected,)).fetchone()[0]==0
  initial=browser['initial_values'];actual={rid:json.loads(meta)['value'] for rid,meta in db.execute('select id,metadata from optimesh_resources where workspace_id=?',(browser['workspace'],))};assert initial==actual
  (RUN/(LABEL+'-db-verification.json')).write_text(json.dumps({'rejected_plan_server_status':'PENDING','rejected_plan_audits':0,'all_initial_values_exactly_restored':True,'resources':len(actual)},indent=2));db.close()
  # Dedicated expiring trusted fixture, same test owner/key; no environment TTL backdoor in app.
  expiry=PRIVATE/'expiry';expiry.mkdir(mode=0o700)
  for name in ['auth.key','identities.json']:shutil.copyfile(fixture/name,expiry/name);os.chmod(expiry/name,0o600)
  mint="import json,sys;from pathlib import Path;from app.cli import local_settings;from app.auth import issue_local_token;p=Path(sys.argv[1]);e=json.loads((p/'identities.json').read_text())[0];(p/'admin.jwt').write_text(issue_local_token(local_settings(p),e['user_id'],'ADMIN',expires_in=8));(p/'admin.jwt').chmod(0o600)"
  run('expiry-fixture',[str(ROOT/'backend/.venv/bin/python'),'-c',mint,str(expiry)],cwd=ROOT/'backend')
  expenv={**env,'OPTIMESH_APP_ORIGIN':expiry_origin,'OPTIMESH_LOCAL_DATA_DIR':str(expiry)}
  exp=start('next-expiry',['node','node_modules/next/dist/bin/next','start','--hostname','127.0.0.1','--port',str(expiry_port)],expenv);ready(expenv['OPTIMESH_APP_ORIGIN']+'/api/session',exp)
  run('expiry-browser',['node','scripts/step3-expiry.mjs'],env=expenv,timeout=30)
 else:raise RuntimeError('Use checks or browser phase')
 results['overall']=0
except Exception as e:results['overall']=1;print(type(e).__name__+': '+str(e),flush=True)
finally:
 cleanup=[]
 for name,p in children:
  if p.poll() is None:
   os.killpg(p.pid,signal.SIGTERM)
   try:p.wait(timeout=8)
   except subprocess.TimeoutExpired:os.killpg(p.pid,signal.SIGKILL);p.wait(timeout=3)
  cleanup.append({'name':name,'rc':p.returncode,'owned_cleanup':'SIGTERM; kill only if bounded timeout'})
 for f in logs:f.close()
 if SHORT.parent==FRONT/'.cache' and SHORT.name.startswith('t'):shutil.rmtree(SHORT)
 (RUN/(LABEL+'-child-rc.json')).write_text(json.dumps({'children':results,'server_cleanup':cleanup},indent=2))
sys.exit(results['overall'])
