import {test} from 'node:test'; import assert from 'node:assert/strict';
import {sessions, publicSession, getSession, handle} from '../src/lib/server';
process.env.OPTIMESH_APP_ORIGIN='http://127.0.0.1:3100';
test('session projection hides credentials, expiry deletes session and explicit logout invalidates',async()=>{
 const s={token:'PRIVATE_SENTINEL',expires:Date.now()+10000,role:'ADMIN' as const,user:'owner',mode:'local' as const,workspaces:['w']};
 assert.ok(!JSON.stringify(publicSession(s)).includes('PRIVATE_SENTINEL'));
 sessions.set('test',s); assert.equal(getSession('test')?.user,'owner');
 sessions.set('expired',{...s,expires:0}); assert.equal(getSession('expired'),undefined);
 const r=await handle(new Request('http://127.0.0.1:3100/api/session',{method:'DELETE',headers:{host:'127.0.0.1:3100',origin:'http://127.0.0.1:3100',cookie:'optimesh_session=test','x-optimesh':'1'}}),'session'); assert.equal(r.status,200); assert.equal(getSession('test'),undefined); assert.match(r.headers.get('set-cookie')||'',/Max-Age=0/);
});
test('business requests without session fail closed before upstream',async()=>{
 const r=await handle(new Request('http://127.0.0.1:3100/api/business/scan',{method:'POST',headers:{host:'127.0.0.1:3100',origin:'http://127.0.0.1:3100','x-optimesh':'1','content-type':'application/json'},body:'{}'}),'scan');assert.equal(r.status,401);
});
