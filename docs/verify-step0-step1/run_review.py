"""Read-only source verification, original Step 1 only; new evidence, no repairs."""
from pathlib import Path
import subprocess,os,json,hashlib,re,datetime
R=Path(__file__).resolve().parents[2]
E=Path(__file__).parent/datetime.datetime.now().strftime('run-%Y%m%d-%H%M%S')
E.mkdir(parents=True,exist_ok=False)
env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'}
commands=[('step1-pytest',['.venv/bin/python','-m','pytest','-p','no:cacheprovider','-q','tests/test_score_state.py','tests/test_graph.py','tests/test_schema.py']),('step1-demo',['.venv/bin/python','demo.py']),('step1-sql',['node','verify_sql.mjs'])]
results=[]
for label,cmd in commands:
    with (E/(label+'.stdout')).open('xb') as out,(E/(label+'.stderr')).open('xb') as err:
        try:rc=subprocess.run(cmd,cwd=R/'backend',env=env,stdout=out,stderr=err,timeout=180,stdin=subprocess.DEVNULL).returncode
        except subprocess.TimeoutExpired:rc=124
    results.append({'label':label,'cwd':str(R/'backend'),'command':cmd,'returncode':rc,'stdout':label+'.stdout','stderr':label+'.stderr'})
    print(label,'RC',rc,flush=True)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
lineage=[]
for line in (R/'docs/evidence/step1/artifacts.txt').read_text().splitlines():
    m=re.match(r'^([0-9a-f]{64})  (.+)$',line)
    if m:
        p=R/m[2];lineage.append({'path':m[2],'step1_sha256':m[1],'current_sha256':sha(p) if p.is_file() else None,'matches':p.is_file() and sha(p)==m[1]})
contract=json.loads((R/'CONTRACTS.json').read_text())
assert contract['stack']['interrupt_before']==['executor']
assert [(x['method'],x['path']) for x in contract['endpoints']]==[('POST','/api/v1/scan'),('POST','/api/v1/plan'),('POST','/api/v1/plan/{plan_id}/approve'),('POST','/api/v1/plan/{plan_id}/rollback')]
assert contract['tables']['execution_plans']['enums']['status']==['PENDING','APPROVED','REJECTED','EXECUTED','ROLLED_BACK']
assert all((R/d).is_dir() for d in ['backend','frontend','supabase/migrations'])
report={'at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'scope':'prompt 0 contracts + prompt 1 DB/TypedDict/LangGraph/health only; NOT Stage B acceptance','execution':results,'original_manifest_comparison':lineage,'note':'Hash differences are recorded, not automatically failures; follow-on source changes require separate interpretation. Original evidence is never overwritten.','root':str(R)}
(E/'results.json').write_text(json.dumps(report,indent=2)+'\n')
print('EVIDENCE',E)
for label,_ in commands:print((E/(label+'.stdout')).read_text()[-4500:])
print('STEP1_HASH_DRIFT',json.dumps([x['path'] for x in lineage if not x['matches']]))
raise SystemExit(0 if all(x['returncode']==0 for x in results) else 1)
