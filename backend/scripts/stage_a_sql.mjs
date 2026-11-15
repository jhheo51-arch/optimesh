import {PGlite} from '@electric-sql/pglite';
import {PGLiteSocketServer} from '@electric-sql/pglite-socket';
import {readFileSync} from 'node:fs';
import {spawn} from 'node:child_process';
import {createServer} from 'node:net';
import assert from 'node:assert/strict';
const db=await PGlite.create();
let server;let checks=0;
async function check(label,fn){await fn();checks++;console.log('PASS',label);}
try {
  await db.exec(`CREATE ROLE anon; CREATE ROLE authenticated; CREATE ROLE service_role BYPASSRLS;
  CREATE SCHEMA auth; CREATE TABLE auth.users(id uuid PRIMARY KEY);
  CREATE FUNCTION auth.uid() RETURNS uuid LANGUAGE sql STABLE AS $$SELECT nullif(current_setting('request.jwt.claim.sub',true),'')::uuid$$;
  GRANT USAGE ON SCHEMA public,auth TO anon,authenticated,service_role;`);
  await db.exec(readFileSync('../supabase/migrations/001_init_optimesh.sql','utf8'));
  await check('additive 002 executes with unchanged 001',()=>db.exec(readFileSync('../supabase/migrations/002_stage_a_durable_internals.sql','utf8')));
  await check('public contracted column counts preserved',async()=>{
    const rows=(await db.query(`SELECT table_name,count(*)::int n FROM information_schema.columns WHERE table_schema='public' AND table_name IN ('workspaces','execution_plans','audit_logs') GROUP BY table_name ORDER BY table_name`)).rows;
    assert.deepEqual(rows.map(r=>r.n),[8,7,6]);
  });
  for(const role of ['anon','authenticated']){
    await db.exec('SET ROLE '+role);
    for(const table of ['optimesh_control','optimesh_resources']) await check(role+' internal '+table+' denied',async()=>assert.rejects(()=>db.exec('SELECT * FROM public.'+table)));
    await db.exec('RESET ROLE');
  }
  await check('internal RLS enabled and forced',async()=>{
    const rows=(await db.query("SELECT relrowsecurity,relforcerowsecurity FROM pg_class WHERE relname IN ('optimesh_control','optimesh_resources')")).rows;
    assert.equal(rows.length,2);assert(rows.every(r=>r.relrowsecurity&&r.relforcerowsecurity));
  });
  await check('service audit UPDATE/DELETE/TRUNCATE denied',async()=>{
    await db.exec('SET ROLE service_role');
    for(const sql of ['UPDATE audit_logs SET result_status=\'X\'','DELETE FROM audit_logs','TRUNCATE audit_logs']) await assert.rejects(()=>db.exec(sql));
    await db.exec('RESET ROLE');
  });
  // One disposable loopback server; never connect to configured user services.
  const probe=createServer();await new Promise(r=>probe.listen(0,'127.0.0.1',r));
  const port=probe.address().port;await new Promise(r=>probe.close(r));
  server=new PGLiteSocketServer({db,host:'127.0.0.1',port,inspect:false,maxConnections:1});
  await server.start();
  const child=spawn('.venv/bin/python',['scripts/stage_a_pg_probe.py'],{env:{...process.env,PYTHONPATH:'.',PGLITE_TEST_DSN:`postgresql://postgres@127.0.0.1:${port}/postgres`},stdio:['ignore','pipe','pipe']});
  let output='';child.stdout.on('data',b=>{output+=b;process.stdout.write(b)});child.stderr.on('data',b=>{output+=b;process.stderr.write(b)});
  const timer=setTimeout(()=>child.kill('SIGKILL'),45000);
  const rc=await new Promise(r=>child.on('exit',r));clearTimeout(timer);
  console.log('PSYCOPG_PROBE_RETURN_CODE='+rc);assert.equal(rc,0);
  console.log(`STAGE A SQL PASS: ${checks} checks + psycopg wire integration; isolated PGlite only`);
} finally {if(server) await server.stop();await db.close();}
