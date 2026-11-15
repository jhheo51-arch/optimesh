// Project-local PostgreSQL WASM, no remote connections.
import { PGlite } from "@electric-sql/pglite";
import { readFileSync } from "node:fs";
import assert from "node:assert/strict";
const db = new PGlite();
let checks = 0;
async function check(name, fn) { await fn(); checks++; console.log("PASS", name); }
async function denied(sql) {
  await assert.rejects(() => db.exec(sql));
}
const u1 = "00000000-0000-0000-0000-000000000001";
const u2 = "00000000-0000-0000-0000-000000000002";
const w1 = "00000000-0000-0000-0000-000000000011";
const w2 = "00000000-0000-0000-0000-000000000012";
const p1 = "00000000-0000-0000-0000-000000000021";
const p2 = "00000000-0000-0000-0000-000000000022";
try {
  // Local stand-ins for Supabase identity infrastructure, NOT real JWT authentication.
  await db.exec(`
    CREATE ROLE anon;
    CREATE ROLE authenticated;
    CREATE ROLE service_role BYPASSRLS;
    CREATE SCHEMA auth;
    CREATE TABLE auth.users(id uuid PRIMARY KEY);
    CREATE FUNCTION auth.uid() RETURNS uuid LANGUAGE sql STABLE AS
      $$ SELECT nullif(current_setting('request.jwt.claim.sub', true), '')::uuid $$;
    GRANT USAGE ON SCHEMA auth, public TO authenticated, anon, service_role;
    GRANT EXECUTE ON FUNCTION auth.uid() TO authenticated;
  `);
  await check("migration executes in isolated PGlite", async () => {
    await db.exec(readFileSync("../supabase/migrations/001_init_optimesh.sql", "utf8"));
  });
  console.log("ENGINE", (await db.query("select version()")).rows[0].version);
  await db.exec(`
    INSERT INTO auth.users VALUES ('${u1}'), ('${u2}');
    INSERT INTO public.workspaces(id,user_id,saas_type,encrypted_token)
      VALUES ('${w1}','${u1}','mock','ciphertext-one'), ('${w2}','${u2}','mock','ciphertext-two');
    INSERT INTO public.execution_plans(id,workspace_id,user_prompt)
      VALUES ('${p1}','${w1}','fix'), ('${p2}','${w2}','fix');
    INSERT INTO public.audit_logs(plan_id,actor_id,actor_role,action_type,target_resource,result_status)
      VALUES ('${p1}','${u1}','ADMIN','REMEDIATE','pr-1','SUCCESS'),
             ('${p2}','${u2}','DEV','REMEDIATE','pr-2','SUCCESS');
    SET ROLE authenticated;
    SET request.jwt.claim.sub = '${u1}';
  `);
  await check("owner workspace RLS", async () => {
    assert.deepEqual((await db.query("select id from public.workspaces")).rows, [{id:w1}]);
  });
  await check("owner plan and audit RLS", async () => {
    assert.deepEqual((await db.query("select id from public.execution_plans")).rows, [{id:p1}]);
    assert.equal((await db.query("select plan_id from public.audit_logs")).rows[0].plan_id,p1);
  });
  await check("client token and SELECT * denied", async () => {
    await denied("select encrypted_token from public.workspaces");
    await denied("select * from public.workspaces");
  });
  await check("client writes denied", async () => {
    await denied("update public.workspaces set last_health_score=1");
    await denied("delete from public.execution_plans");
    await denied("insert into public.execution_plans(workspace_id,user_prompt) values ('"+w1+"','x')");
  });
  await check("other owner isolation", async () => {
    await db.exec("SET request.jwt.claim.sub = '"+u2+"'");
    assert.deepEqual((await db.query("select id from public.workspaces")).rows,[{id:w2}]);
    assert.deepEqual((await db.query("select id from public.execution_plans")).rows,[{id:p2}]);
    assert.equal((await db.query("select plan_id from public.audit_logs")).rows[0].plan_id,p2);
  });
  await check("anonymous reads denied", async () => {
    await db.exec("RESET ROLE; SET ROLE anon");
    for (const t of ["workspaces","execution_plans","audit_logs"]) await denied("select * from public."+t);
  });
  await db.exec("RESET ROLE; SET ROLE service_role");
  await check("server token read allowed", async () => {
    assert.equal((await db.query("select encrypted_token from public.workspaces")).rows.length,2);
  });
  await check("server audit insert allowed", async () => {
    await db.exec(`INSERT INTO public.audit_logs(plan_id,actor_id,actor_role,action_type,target_resource,result_status)
      VALUES ('${p1}','${u1}','PM','REMEDIATE','page-1','SUCCESS')`);
  });
  await check("server audit mutation and truncate denied", async () => {
    await denied("update public.audit_logs set result_status='FAKE'");
    await denied("delete from public.audit_logs");
    await denied("truncate public.audit_logs");
  });
  await check("audit survives parent delete attempt", async () => {
    await denied("delete from public.execution_plans where id='"+p1+"'");
    assert.equal((await db.query("select count(*)::int n from public.audit_logs")).rows[0].n,3);
  });
  await db.exec("RESET ROLE");
  await check("triggers reject ordinary owner/superuser DML too", async () => {
    await denied("update public.audit_logs set result_status='FAKE'");
    await denied("delete from public.audit_logs");
    await denied("truncate public.audit_logs");
  });
  await check("score bounds and enums enforced", async () => {
    for (const score of [-1,101]) await denied("update public.workspaces set last_health_score="+score);
    await denied("update public.workspaces set saas_type='jira'");
    await denied("update public.execution_plans set status='AUDITED'");
    await denied(`INSERT INTO public.audit_logs(plan_id,actor_id,actor_role,action_type,target_resource,result_status)
      VALUES ('${p1}','${u1}','ROOT','REMEDIATE','page-1','SUCCESS')`);
  });
  await check("JSON shapes and UUID FK enforced", async () => {
    await denied("update public.execution_plans set plan_json='{}'");
    await denied("update public.execution_plans set rollback_snapshot='[]'");
    await denied("insert into public.execution_plans(workspace_id,user_prompt) values ('00000000-0000-0000-0000-000000000099','x')");
  });
  console.log("SQL RUNTIME PASS:", checks, "checks; isolated PGlite; Supabase not applied");
} finally { await db.close(); }
