"""Bounded component verification: never uses backend/.data; never modifies backend source."""
import os,sys,json,time,subprocess,tempfile,signal,urllib.request
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];FRONT=ROOT/'frontend'
EVIDENCE=ROOT/'docs/stage-b/frontend/evidence'/time.strftime('run-%Y%m%d-%H%M%S');EVIDENCE.mkdir(parents=True,exist_ok=False)
PRIVATE=Path(tempfile.mkdtemp(prefix='optimesh-stage-b-frontend-',dir='/home/jhheo51/.hermes/cache/scratch'))
ENV={**os.environ,'NEXT_TELEMETRY_DISABLED':'1','PYTHONDONTWRITEBYTECODE':'1','PLAYWRIGHT_BROWSERS_PATH':str(FRONT/'.cache/ms-playwright')}
runtime=FRONT/'.cache/browser-runtime'
if (runtime/'root').exists():
 ENV.update({'LD_LIBRARY_PATH':str(runtime/'root/usr/lib/x86_64-linux-gnu'),'FONTCONFIG_FILE':str(runtime/'fonts.conf')})
results={};children=[];logs=[]
def run(label,args,cwd=FRONT,timeout=300,env=None):
 with (EVIDENCE/(label+'.log')).open('x') as f:
  try: rc=subprocess.run(args,cwd=cwd,env=env or ENV,stdout=f,stderr=subprocess.STDOUT,timeout=timeout).returncode
  except subprocess.TimeoutExpired:rc=124
 results[label]=rc;print(label+' RC='+str(rc),flush=True)
 (EVIDENCE/'child-rc.json').write_text(json.dumps(results,indent=2))
 if rc:raise RuntimeError(label+' failed')
def start(label,args,cwd,env):
 f=(EVIDENCE/(label+'.log')).open('x');logs.append(f);p=subprocess.Popen(args,cwd=cwd,env=env,stdout=f,stderr=subprocess.STDOUT,start_new_session=True);children.append((label,p));return p
def ready(url,p):
 for _ in range(120):
  if p.poll() is not None:raise RuntimeError('server exited')
  try:
   with urllib.request.urlopen(url,timeout=1) as r:
    if r.status==200:return
  except Exception:time.sleep(.25)
 raise RuntimeError('readiness timeout')
try:
 if '--browser-only' not in sys.argv:
  run('unit',['npm','test']);run('typecheck',['npm','run','typecheck']);run('build',['npm','run','build'])
  (FRONT/'.cache/last-build.json').write_text(json.dumps({'evidence':str(EVIDENCE.relative_to(ROOT)),'build_id':(FRONT/'.next/BUILD_ID').read_text().strip()},indent=2))
 else:
  if not (FRONT/'.next/BUILD_ID').is_file():raise RuntimeError('existing production build required')
  (EVIDENCE/'build-reused.json').write_text(json.dumps({'source':json.loads((FRONT/'.cache/last-build.json').read_text()) if (FRONT/'.cache/last-build.json').exists() else 'previous build provenance unavailable; inspect earlier build evidence','reason':'browser continuation reuses existing production build; see report for dependency revision chronology','build_id':(FRONT/'.next/BUILD_ID').read_text().strip()},indent=2))
 if '--existing-browser' not in sys.argv:
  run('browser-install',['node','node_modules/playwright/cli.js','install','--no-shell','chromium'],timeout=240)
 else:
  (EVIDENCE/'browser-cache-reused.json').write_text(json.dumps({'reason':'complete full Chromium reused; no claim for interrupted headless-shell download','channel':'chromium'},indent=2))
 run('browser-launch-probe',['node','scripts/browser-probe.mjs'],timeout=30)
 run('fixture-init',[str(ROOT/'backend/.venv/bin/python'),'-m','app.cli','--local-dir',str(PRIVATE),'init'],cwd=ROOT/'backend')
 backend=start('backend',[str(ROOT/'backend/.venv/bin/python'),'-m','app.cli','--local-dir',str(PRIVATE),'serve','--port','18100'],ROOT/'backend',ENV);ready('http://127.0.0.1:18100/openapi.json',backend)
 with urllib.request.urlopen('http://127.0.0.1:18100/openapi.json') as r:(EVIDENCE/'runtime-openapi.json').write_bytes(r.read())
 appenv={**ENV,'OPTIMESH_APP_ORIGIN':'http://127.0.0.1:13100','OPTIMESH_BACKEND_URL':'http://127.0.0.1:18100','OPTIMESH_LOCAL_DEMO':'1','OPTIMESH_ALLOW_LOCAL_PRODUCTION_BUILD':'1','OPTIMESH_LOCAL_DATA_DIR':str(PRIVATE),'EVIDENCE_DIR':str(EVIDENCE)}
 app=start('next',['node','node_modules/next/dist/bin/next','start','--hostname','127.0.0.1','--port','13100'],FRONT,appenv);ready('http://127.0.0.1:13100/api/session',app)
 run('browser',['node','scripts/browser.mjs'],timeout=240,env=appenv)
 setupenv={**ENV,'OPTIMESH_APP_ORIGIN':'http://127.0.0.1:13101','OPTIMESH_LOCAL_DEMO':'0','OPTIMESH_BACKEND_URL':'','OPTIMESH_SUPABASE_URL':'','OPTIMESH_SUPABASE_PUBLISHABLE_KEY':'','EVIDENCE_DIR':str(EVIDENCE)}
 setup=start('next-unconfigured',['node','node_modules/next/dist/bin/next','start','--hostname','127.0.0.1','--port','13101'],FRONT,setupenv);ready('http://127.0.0.1:13101/api/session',setup)
 run('setup-browser',['node','scripts/setup-browser.mjs'],timeout=45,env=setupenv)
except Exception as e:
 print(type(e).__name__+': '+str(e),flush=True);results['overall']=1
else:results['overall']=0
finally:
 shutdown=[]
 for label,p in children:
  if p.poll() is None:
   os.killpg(p.pid,signal.SIGTERM)
   try:p.wait(timeout=8)
   except subprocess.TimeoutExpired:os.killpg(p.pid,signal.SIGKILL);p.wait(timeout=3)
  shutdown.append({'label':label,'returncode':p.returncode,'cleanup':'owned process group terminated after verification'})
 (EVIDENCE/'server-cleanup.json').write_text(json.dumps(shutdown,indent=2))
 for f in logs:f.close()
 # Keep private fixture for operator investigation; no token copied into evidence.
 (EVIDENCE/'child-rc.json').write_text(json.dumps(results,indent=2));print('Evidence: '+str(EVIDENCE),flush=True)
sys.exit(results['overall'])
