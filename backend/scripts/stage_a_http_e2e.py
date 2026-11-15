"""Real loopback uvicorn + HTTP client; private data is temporary and not printed."""
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import time
import httpx

ROOT=Path(__file__).resolve().parents[1]
os.chdir(ROOT)
with tempfile.TemporaryDirectory(prefix='optimesh-stage-a-http-') as tmp:
    directory=Path(tmp)
    subprocess.run([sys.executable,'-m','app.cli','--local-dir',tmp,'init'],check=True,capture_output=True)
    identities=json.loads((directory/'identities.json').read_text())
    wid=identities[0]['workspace_id']; other=identities[1]['workspace_id']
    token=(directory/'admin.jwt').read_text(); bad=(directory/'other.jwt').read_text()
    with socket.socket() as sock:
        sock.bind(('127.0.0.1',0));port=sock.getsockname()[1]
    log=(directory/'server.log').open('w')
    proc=None
    def launch():
        p=subprocess.Popen([sys.executable,'-m','app.cli','--local-dir',tmp,'serve','--port',str(port)],stdout=log,stderr=log)
        for _ in range(100):
            if p.poll() is not None: raise AssertionError('uvicorn exited before readiness')
            try:
                if httpx.get(f'http://127.0.0.1:{port}/openapi.json',timeout=.3).status_code==200:return p
            except httpx.HTTPError: pass
            time.sleep(.05)
        p.terminate();p.wait(timeout=5);raise AssertionError('uvicorn readiness timeout')
    def stop(p):
        p.terminate();p.wait(timeout=10)
    def request(path,body,auth=token,expected=200):
        headers={'Authorization':'Bearer '+auth} if auth else {}
        r=httpx.post(f'http://127.0.0.1:{port}/api/v1/'+path,json=body,headers=headers,timeout=15)
        assert r.status_code==expected,(path,r.status_code,r.text)
        return r.json()
    def score(expected):
        assert request('scan',{'workspace_id':wid})['health_score']==expected
    try:
        proc=launch();score(55)
        request('scan',{'workspace_id':wid},auth='',expected=401)
        request('scan',{'workspace_id':wid},auth=bad,expected=404)
        p=request('plan',{'workspace_id':wid,'user_prompt':'fix all'});assert p['status']=='PENDING';score(55)
        ids=['pr-1'];path='plan/'+p['plan_id']
        request(path+'/approve',{'approved_item_ids':ids,'actor_role':'PM'},expected=403)
        result=request(path+'/approve',{'approved_item_ids':ids,'actor_role':'ADMIN'});assert len(result['audit'])==1;score(60)
        stop(proc);proc=launch()
        result=request(path+'/approve',{'approved_item_ids':ids,'actor_role':'ADMIN'});assert len(result['audit'])==1;score(60)
        result=request(path+'/rollback',{'actor_role':'ADMIN'});assert result['status']=='ROLLED_BACK';assert len(result['audit'])==2;score(55)
        print('PASS real uvicorn subset: scan55 -> PENDING/no write -> approve60 -> process restart -> no duplicate -> rollback55; 2 audits')
        p=request('plan',{'workspace_id':wid,'user_prompt':'fix all'});path='plan/'+p['plan_id']
        result=request(path+'/approve',{'approved_item_ids':[i['id'] for i in p['plan']],'actor_role':'ADMIN'});assert result['status']=='EXECUTED';score(100)
        result=request(path+'/rollback',{'actor_role':'ADMIN'});assert result['status']=='ROLLED_BACK';score(55);assert len(result['audit'])==10
        print('PASS real uvicorn full: 55 -> 100 -> 55; 10 audits; anonymous/cross-tenant/role mismatch denied')
        print('HTTP E2E PASS; temporary durable SQLite; no Supabase/live SaaS calls')
    finally:
        if proc and proc.poll() is None: stop(proc)
        log.close()
