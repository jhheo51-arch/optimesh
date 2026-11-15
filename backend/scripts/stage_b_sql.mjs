import {PGlite} from '@electric-sql/pglite';
import {PGLiteSocketServer} from '@electric-sql/pglite-socket';
import {readFileSync} from 'node:fs';
import {spawn,spawnSync} from 'node:child_process';
import {createServer} from 'node:net';
import assert from 'node:assert/strict';
const db=await PGlite.create();let server;let child;
try{
  const emitted=spawnSync('.venv/bin/python',['scripts/stage_b_rls_emit.py'],{env:{...process.env,PYTHONPATH:'.'},encoding:'utf8',timeout:10000});
  console.log('SQL_EMITTER_RETURN_CODE='+emitted.status);assert.equal(emitted.status,0,emitted.stderr);
  const sql=JSON.parse(emitted.stdout);
  await db.exec('CREATE SCHEMA "TenantSchema"; CREATE TABLE "TenantSchema"."Orders"(id integer)');
  assert.equal((await db.query(sql.read)).rows[0].rls,false);
  assert.equal(sql.effects[0].read_only,false);await db.exec(sql.effects[0].query);
  assert.equal((await db.query(sql.read)).rows[0].rls,true);
  await db.exec(sql.effects[1].query);assert.equal((await db.query(sql.read)).rows[0].rls,false);
  console.log('PASS actual adapter-emitted quoted catalog/ENABLE/DISABLE RLS SQL in PGlite');
  await db.exec(`CREATE ROLE anon;CREATE ROLE authenticated;CREATE ROLE service_role BYPASSRLS;
    CREATE SCHEMA auth;CREATE TABLE auth.users(id uuid PRIMARY KEY);
    CREATE FUNCTION auth.uid() RETURNS uuid LANGUAGE sql STABLE AS $$SELECT nullif(current_setting('request.jwt.claim.sub',true),'')::uuid$$;
    GRANT USAGE ON SCHEMA public,auth TO service_role,authenticated,anon`);
  for(const migration of ['001_init_optimesh.sql','002_stage_a_durable_internals.sql'])await db.exec(readFileSync('../supabase/migrations/'+migration,'utf8'));
  const probe=createServer();await new Promise(r=>probe.listen(0,'127.0.0.1',r));const port=probe.address().port;await new Promise(r=>probe.close(r));
  server=new PGLiteSocketServer({db,host:'127.0.0.1',port,inspect:false,maxConnections:1});await server.start();
  child=spawn('.venv/bin/python',['scripts/stage_b_pg_probe.py'],{env:{...process.env,PYTHONPATH:'.',PGLITE_TEST_DSN:`postgresql://postgres@127.0.0.1:${port}/postgres`},stdio:['ignore','pipe','pipe']});
  child.stdout.on('data',b=>process.stdout.write(b));child.stderr.on('data',b=>process.stderr.write(b));
  const timer=setTimeout(()=>child.kill('SIGKILL'),40000);const rc=await new Promise(r=>child.on('exit',r));clearTimeout(timer);
  console.log('INTEGRATED_PSYCOPG_RETURN_CODE='+rc);assert.equal(rc,0);
  console.log('STAGE B ISOLATED SQL PASS: emitted RLS SQL + psycopg remote-intent path; all provider HTTP doubled');
}finally{
  if(child&&child.exitCode===null){child.kill('SIGTERM');await new Promise(r=>child.once('exit',r));}
  if(server)await server.stop();await db.close();
}
