import {test} from 'node:test';import assert from 'node:assert/strict';import {createServer} from 'node:http';import {mkdtemp,writeFile} from 'node:fs/promises';import {join} from 'node:path';import {createHmac} from 'node:crypto';import {handle,sessions} from '../src/lib/server';
import {tmpdir} from 'node:os';
import {getSession} from '../src/lib/server';
const origin='http://127.0.0.1:3100',wid='11111111-1111-4111-8111-111111111111',uid='22222222-2222-4222-8222-222222222222';
const req=(kind:string,b:unknown,extra:Record<string,string>={})=>new Request(origin+'/api/'+kind,{method:'POST',headers:{host:'127.0.0.1:3100',origin,'x-optimesh':'1','content-type':'application/json',...extra},body:JSON.stringify(b)});
test('local real HTTP BFF: session derives fixed identity; body cannot grant role; only four paths; token never returned',async()=>{
 process.env.OPTIMESH_APP_ORIGIN=origin;process.env.OPTIMESH_LOCAL_DEMO='1';
 const dir=await mkdtemp(join(tmpdir(),'optimesh-stage-b-frontend-unit-'));process.env.OPTIMESH_LOCAL_DATA_DIR=dir;
 const secret='unit-only-secret-'.repeat(4),header=Buffer.from(JSON.stringify({alg:'HS256',typ:'JWT'})).toString('base64url'),claims=Buffer.from(JSON.stringify({sub:uid,app_metadata:{optimesh_role:'ADMIN'},exp:Math.floor(Date.now()/1000)+600})).toString('base64url'),raw=header+'.'+claims,token=raw+'.'+createHmac('sha256',secret).update(raw).digest('base64url');
 await writeFile(join(dir,'auth.key'),secret,{mode:0o600});await writeFile(join(dir,'admin.jwt'),token,{mode:0o600});await writeFile(join(dir,'identities.json'),JSON.stringify([{label:'admin',user_id:uid,workspace_id:wid,role:'ADMIN',token_file:'/DO_NOT_READ'}]),{mode:0o600});
 const calls:{url:string;body:any;authorized:boolean}[]=[];
 const backend=createServer(async(r,res)=>{let text='';for await(const chunk of r)text+=chunk;calls.push({url:r.url||'',body:JSON.parse(text),authorized:r.headers.authorization==='Bearer '+token});res.setHeader('content-type','application/json');res.end(JSON.stringify({workspace_id:wid,health_score:55,raw_health_score:55,collected_at:'2026-11-15',issues:[],private_control:'MUST_STRIP'}));});await new Promise<void>(r=>backend.listen(0,'127.0.0.1',r));process.env.OPTIMESH_BACKEND_URL='http://127.0.0.1:'+(backend.address() as any).port;
 try{
  let response=await handle(req('session',{mode:'local',path:'/evil'}),'session');assert.equal(response.status,422);
  response=await handle(req('session',{mode:'local'}),'session');assert.equal(response.status,200);const payload=await response.text();assert.ok(!payload.includes(token));assert.ok(payload.includes(wid));const cookie=(response.headers.get('set-cookie')||'').split(';')[0];assert.match(response.headers.get('set-cookie')||'',/HttpOnly; SameSite=Strict/);
  response=await handle(req('scan',{workspace_id:wid},{cookie}),'scan');assert.equal(response.status,200);assert.equal((await response.json()).private_control,undefined);assert.equal(calls.length,1);assert.equal(calls[0].url,'/api/v1/scan');assert.ok(calls[0].authorized);
  for(const [kind,body] of [['approve',{plan_id:wid,approved_item_ids:['i'],actor_role:'ADMIN'}],['approve',{plan_id:wid,approved_item_ids:[]}],['rollback',{plan_id:'../../evil'}],['scan',{workspace_id:wid,url:'http://evil.test'}],['https://evil.test',{}]] as const){const result=await handle(req(kind,body,{cookie}),kind);assert.ok(result.status>=400);}
  assert.equal(calls.length,1);
  const noCSRF=req('scan',{workspace_id:wid},{cookie});noCSRF.headers.delete('x-optimesh');assert.equal((await handle(noCSRF,'scan')).status,403);
  response=await handle(req('scan',{workspace_id:wid},{cookie,origin:'https://evil.test'}),'scan');assert.equal(response.status,403);assert.equal(calls.length,1);
  process.env.OPTIMESH_BACKEND_URL='https://evil.test';response=await handle(req('scan',{workspace_id:wid},{cookie}),'scan');assert.equal(response.status,503);
 }finally{await new Promise<void>((resolve,reject)=>backend.close(e=>e?reject(e):resolve()));sessions.clear();}
});
test('production without config never creates a local fallback session',async()=>{
 process.env.OPTIMESH_APP_ORIGIN='https://console.example.test';process.env.OPTIMESH_LOCAL_DEMO='0';delete process.env.OPTIMESH_BACKEND_URL;delete process.env.OPTIMESH_SUPABASE_URL;delete process.env.OPTIMESH_SUPABASE_PUBLISHABLE_KEY;
 const response=await handle(new Request('https://console.example.test/api/session',{headers:{host:'console.example.test'}}),'session');assert.equal((await response.json()).configured,false);
 const login=await handle(new Request('https://console.example.test/api/session',{method:'POST',headers:{host:'console.example.test',origin:'https://console.example.test','x-optimesh':'1','content-type':'application/json'},body:JSON.stringify({mode:'local'})}),'session');assert.equal(login.status,422);assert.equal(sessions.size,0);
});

test('malformed successful upstream write is uncertain 503, never a safe validation error',async()=>{
 process.env.OPTIMESH_APP_ORIGIN=origin;process.env.OPTIMESH_LOCAL_DEMO='1';
 const backend=createServer(async(r,res)=>{for await(const _ of r){}res.setHeader('content-type','application/json');res.end(JSON.stringify({status:'EXECUTED',uncontracted:true}));});
 await new Promise<void>(r=>backend.listen(0,'127.0.0.1',r));process.env.OPTIMESH_BACKEND_URL='http://127.0.0.1:'+(backend.address() as any).port;
 sessions.set('malformed-test',{user:uid,role:'ADMIN',mode:'local',workspaces:[wid],expires:Date.now()+60000,token:'test-only'});
 try {const response=await handle(req('approve',{plan_id:wid,approved_item_ids:['pr-1']},{cookie:'optimesh_session=malformed-test'}),'approve');assert.equal(response.status,503);}finally{sessions.clear();await new Promise<void>((resolve,reject)=>backend.close(e=>e?reject(e):resolve()));}
});

test('Supabase protocol double: verified server metadata role, Secure opaque cookie, expiry forces sign-in',async()=>{
 process.env.OPTIMESH_SESSION_KEY='a'.repeat(64);
 process.env.OPTIMESH_APP_ORIGIN='https://console.example.test';process.env.OPTIMESH_LOCAL_DEMO='0';process.env.OPTIMESH_BACKEND_URL='https://backend.example.test';process.env.OPTIMESH_SUPABASE_URL='https://project.supabase.co';process.env.OPTIMESH_SUPABASE_PUBLISHABLE_KEY='test-public-key';
 const original=globalThis.fetch;const calls:string[]=[];
 const access='header.'+Buffer.from(JSON.stringify({exp:Math.floor(Date.now()/1000)+600})).toString('base64url')+'.test-signature';
 globalThis.fetch=async(input,init)=>{const url=String(input);calls.push(url);assert.equal(init?.redirect,'error');if(url==='https://project.supabase.co/auth/v1/token?grant_type=password')return Response.json({access_token:access,refresh_token:'DISCARD_REFRESH_SENTINEL'});if(url==='https://project.supabase.co/auth/v1/user')return Response.json({id:uid,app_metadata:{optimesh_role:'DEV'},user_metadata:{optimesh_role:'ADMIN'}});throw new Error('unexpected endpoint');};
 try{
 const response=await handle(new Request('https://console.example.test/api/session',{method:'POST',headers:{host:'console.example.test',origin:'https://console.example.test','x-optimesh':'1','content-type':'application/json'},body:JSON.stringify({email:'unit@example.test',password:'unit-only-placeholder'})}),'session');
 assert.equal(response.status,200);const result=await response.json();assert.equal(result.session.role,'DEV');assert.deepEqual(result.session.workspaces,[]);assert.ok(!JSON.stringify(result).includes(access));assert.ok(!JSON.stringify(result).includes('DISCARD_REFRESH_SENTINEL'));const setCookie=response.headers.get('set-cookie')||'';assert.match(setCookie,/; Secure/);assert.ok(!setCookie.includes(access));
 assert.deepEqual(calls,['https://project.supabase.co/auth/v1/token?grant_type=password','https://project.supabase.co/auth/v1/user']);
 const sessionEntry=getSession(setCookie.split(';')[0].split('=')[1]);assert.ok(sessionEntry);assert.ok(!JSON.stringify(sessionEntry).includes('DISCARD_REFRESH_SENTINEL'));const originalNow=Date.now;Date.now=()=>originalNow()+601000;
 try{
 const expired=await handle(new Request('https://console.example.test/api/business/scan',{method:'POST',headers:{host:'console.example.test',origin:'https://console.example.test','x-optimesh':'1','content-type':'application/json',cookie:setCookie.split(';')[0]},body:JSON.stringify({workspace_id:wid})}),'scan');assert.equal(expired.status,401);assert.equal(calls.length,2);
 }finally{Date.now=originalNow;}
 }finally{globalThis.fetch=original;sessions.clear();delete process.env.OPTIMESH_SESSION_KEY;}
});
