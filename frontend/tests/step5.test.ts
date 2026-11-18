import {test} from 'node:test';
import assert from 'node:assert/strict';
import {calculateRoi} from '../src/lib/roi';
import {BrowserSandbox} from '../src/lib/demo';
import {Scan,Plan} from '../src/lib/contracts';
import {sealSession,unsealSession} from '../src/lib/session-cookie';
import {handle,sessions} from '../src/lib/server';

test('ROI uses explicit illustrative inputs; invalid, missing and impossible assumptions stay unavailable',()=>{
 const input={tools:5,engineers:10,hoursPerToolEngineerMonth:2,reductionPercent:50,hoursPerManMonth:160,hourlyCost:50000};
 assert.deepEqual(calculateRoi(input),{hours:600,manMonths:3.75,cost:30000000});
 for(const patch of [{hourlyCost:0},{reductionPercent:101},{hoursPerManMonth:0},{tools:1.5},{hoursPerToolEngineerMonth:NaN},{hoursPerToolEngineerMonth:Infinity},{hoursPerToolEngineerMonth:1000}])assert.equal(calculateRoi({...input,...patch}),null);
 assert.equal(calculateRoi({...input,tools:10})?.cost,60000000);
});

test('public browser demo is isolated, performs no fetch, validates selection/role and restores 55',async()=>{
 const oldFetch=globalThis.fetch;globalThis.fetch=async()=>{throw new Error('Demo must not access a network');};
 try{
 const demo=new BrowserSandbox(),other=new BrowserSandbox(),data={workspace_id:demo.workspace};
 assert.notEqual(demo.workspace,other.workspace);
 assert.equal(Scan.parse(await demo.request('/api/business/scan',data)).health_score,55);
 const plan=Plan.parse(await demo.request('/api/business/plan',{...data,user_prompt:'전체 문제 해결'}));
 await assert.rejects(demo.request('/api/business/approve',{plan_id:plan.plan_id,approved_item_ids:['foreign']}));
 await demo.request('/api/session',{role:'PM'},'PATCH');
 await assert.rejects(demo.request('/api/business/approve',{plan_id:plan.plan_id,approved_item_ids:['table-1']}));
 await demo.request('/api/session',{role:'ADMIN'},'PATCH');
 const executed=Plan.parse(await demo.request('/api/business/approve',{plan_id:plan.plan_id,approved_item_ids:plan.plan.map(i=>i.id)}));assert.equal(executed.audit.length,5);
 assert.equal(Scan.parse(await demo.request('/api/business/scan',data)).health_score,100);
 assert.equal(Scan.parse(await other.request('/api/business/scan',{workspace_id:other.workspace})).health_score,55);
 const restored=Plan.parse(await demo.request('/api/business/rollback',{plan_id:plan.plan_id}));assert.equal(restored.audit.length,10);
 assert.equal(Scan.parse(await demo.request('/api/business/scan',data)).health_score,55);
 }finally{globalThis.fetch=oldFetch;}
});

test('encrypted production session survives instance memory loss; tampering, origin/key changes and expiry fail closed',()=>{
 process.env.OPTIMESH_APP_ORIGIN='https://console.example.test';process.env.OPTIMESH_SESSION_KEY='b'.repeat(64);
 const token='PRIVATE_TOKEN_SENTINEL',session={user:'22222222-2222-4222-8222-222222222222',role:'DEV' as const,mode:'supabase' as const,workspaces:[],expires:Date.now()+500000,token};
 const id=sealSession(session);assert.ok(!id.includes(token));sessions.clear();assert.equal(unsealSession(id)?.token,token);
 assert.equal(unsealSession(id.slice(0,15)+(id[15]==='X'?'Y':'X')+id.slice(16)),undefined);
 process.env.OPTIMESH_APP_ORIGIN='https://other.example.test';assert.equal(unsealSession(id),undefined);
 process.env.OPTIMESH_APP_ORIGIN='https://console.example.test';process.env.OPTIMESH_SESSION_KEY='c'.repeat(64);assert.equal(unsealSession(id),undefined);
 process.env.OPTIMESH_SESSION_KEY='b'.repeat(64);assert.equal(unsealSession(sealSession({...session,expires:0})),undefined);
 delete process.env.OPTIMESH_SESSION_KEY;assert.throws(()=>sealSession(session));
});

test('registered connections are server supplied and owner filtered; browser cannot submit credentials or mock_mode',async()=>{
 process.env.OPTIMESH_APP_ORIGIN='https://console.example.test';process.env.OPTIMESH_LOCAL_DEMO='0';process.env.OPTIMESH_SESSION_KEY='b'.repeat(64);
 const user='22222222-2222-4222-8222-222222222222',wid='11111111-1111-4111-8111-111111111111';
 process.env.OPTIMESH_REGISTERED_CONNECTIONS=JSON.stringify([{owner_id:user,workspace_id:wid,provider:'github',label:'등록된 저장소'},{owner_id:wid,workspace_id:user,provider:'supabase',label:'OTHER_OWNER_SENTINEL'}]);
 const id=sealSession({user,role:'ADMIN',mode:'supabase',workspaces:[],expires:Date.now()+60000,token:'TEST_TOKEN'});
 const response=await handle(new Request('https://console.example.test/api/session',{headers:{host:'console.example.test',cookie:'optimesh_session='+id}}),'session');const value=await response.json();assert.equal(value.connections.length,1);assert.equal(value.connections[0].workspace_id,wid);assert.ok(!JSON.stringify(value).includes('OTHER_OWNER_SENTINEL'));
 for(const body of [{workspace_id:wid,mock_mode:false},{workspace_id:wid,token:'MUST_NOT_ACCEPT'}]){
 const denied=await handle(new Request('https://console.example.test/api/business/scan',{method:'POST',headers:{host:'console.example.test',origin:'https://console.example.test','x-optimesh':'1','content-type':'application/json',cookie:'optimesh_session='+id},body:JSON.stringify(body)}),'scan');assert.equal(denied.status,422);
 }
 const originalFetch=globalThis.fetch;let upstreamCalls=0;process.env.OPTIMESH_BACKEND_URL='https://backend.example.test';
 globalThis.fetch=async(url,init)=>{upstreamCalls++;assert.equal(String(url),'https://backend.example.test/api/v1/scan');assert.equal((init?.headers as Record<string,string>).Authorization,'Bearer TEST_TOKEN');assert.deepEqual(JSON.parse(String(init?.body)),{workspace_id:wid});return Response.json({workspace_id:wid,health_score:100,raw_health_score:100,collected_at:'2026-11-18',issues:[]});};
 try{const scan=await handle(new Request('https://console.example.test/api/business/scan',{method:'POST',headers:{host:'console.example.test',origin:'https://console.example.test','x-optimesh':'1','content-type':'application/json',cookie:'optimesh_session='+id},body:JSON.stringify({workspace_id:wid})}),'scan');assert.equal(scan.status,200);assert.equal((await scan.json()).workspace_id,wid);assert.equal(upstreamCalls,1);}finally{globalThis.fetch=originalFetch;}
 delete process.env.OPTIMESH_REGISTERED_CONNECTIONS;delete process.env.OPTIMESH_SESSION_KEY;
});
