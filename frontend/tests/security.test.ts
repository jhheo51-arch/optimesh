import {test} from 'node:test';
import assert from 'node:assert/strict';
import {checkOrigin} from '../src/lib/security';
const origin='http://127.0.0.1:3100'; process.env.OPTIMESH_APP_ORIGIN=origin;
test('rejects missing/foreign Origin, forged Host and cross-site requests',()=>{
 for(const headers of ([{host:'127.0.0.1:3100'}, {host:'127.0.0.1:3100',origin:'https://evil.test'}, {host:'evil.test',origin}, {host:'127.0.0.1:3100',origin,'sec-fetch-site':'cross-site'}] as Record<string,string>[])) assert.throws(()=>checkOrigin(new Request(origin,{headers})));
 assert.doesNotThrow(()=>checkOrigin(new Request(origin,{headers:{host:'127.0.0.1:3100',origin,'sec-fetch-site':'same-origin'}})));
});

import {backendPath} from '../src/lib/security';
test('only four fixed backend paths; rejects traversal and arbitrary URLs',()=>{
 assert.equal(backendPath('scan'),'/api/v1/scan'); assert.equal(backendPath('plan'),'/api/v1/plan');
 const id='11111111-1111-4111-8111-111111111111';
 for(const a of ['approve','rollback']) assert.equal(backendPath(a,id),`/api/v1/plan/${id}/${a}`);
 for(const a of ['https://evil.test','../scan','admin','scan?x']) assert.throws(()=>backendPath(a));
 assert.throws(()=>backendPath('approve','../../foo'));
});
