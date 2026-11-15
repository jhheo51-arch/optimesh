-- Supabase prerequisites: auth.users, auth.uid(), anon/authenticated/service_role.
-- Apply only to a fresh isolated/local database after review; never auto-apply remotely.
BEGIN;
CREATE TABLE public.workspaces (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid() NOT NULL,
    user_id uuid NOT NULL REFERENCES auth.users(id) ON DELETE RESTRICT,
    saas_type text NOT NULL CHECK (saas_type IN ('github', 'supabase', 'notion', 'mock')),
    encrypted_token text,
    last_health_score integer NOT NULL DEFAULT 100 CHECK (last_health_score BETWEEN 0 AND 100),
    updated_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE public.execution_plans (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid() NOT NULL,
    workspace_id uuid NOT NULL REFERENCES public.workspaces(id) ON DELETE RESTRICT,
    user_prompt text NOT NULL,
    plan_json jsonb NOT NULL DEFAULT '[]'::jsonb CHECK (jsonb_typeof(plan_json) = 'array'),
    status text NOT NULL DEFAULT 'PENDING'
        CHECK (status IN ('PENDING', 'APPROVED', 'REJECTED', 'EXECUTED', 'ROLLED_BACK')),
    rollback_snapshot jsonb CHECK (jsonb_typeof(rollback_snapshot) = 'object'),
    created_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE public.audit_logs (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid() NOT NULL,
    plan_id uuid NOT NULL REFERENCES public.execution_plans(id) ON DELETE RESTRICT,
    actor_id uuid NOT NULL REFERENCES auth.users(id) ON DELETE RESTRICT,
    actor_role text NOT NULL CHECK (actor_role IN ('PM', 'DEV', 'ADMIN')),
    action_type text NOT NULL,
    target_resource text NOT NULL,
    executed_at timestamptz NOT NULL DEFAULT now(),
    result_status text NOT NULL
);
CREATE INDEX workspaces_user_id_idx ON public.workspaces(user_id);
CREATE INDEX execution_plans_workspace_created_idx ON public.execution_plans(workspace_id, created_at);
CREATE INDEX audit_logs_plan_time_idx ON public.audit_logs(plan_id, executed_at);
CREATE INDEX audit_logs_actor_time_idx ON public.audit_logs(actor_id, executed_at);

ALTER TABLE public.workspaces ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.workspaces FORCE ROW LEVEL SECURITY;
ALTER TABLE public.execution_plans ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.execution_plans FORCE ROW LEVEL SECURITY;
ALTER TABLE public.audit_logs ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.audit_logs FORCE ROW LEVEL SECURITY;

-- Clients can read only their own workspace metadata; no client write policies.
CREATE POLICY workspace_owner_read ON public.workspaces FOR SELECT TO authenticated
    USING (user_id = (SELECT auth.uid()));
CREATE POLICY plan_owner_read ON public.execution_plans FOR SELECT TO authenticated
    USING (EXISTS (SELECT 1 FROM public.workspaces w
                   WHERE w.id = workspace_id AND w.user_id = (SELECT auth.uid())));
CREATE POLICY audit_owner_read ON public.audit_logs FOR SELECT TO authenticated
    USING (EXISTS (SELECT 1 FROM public.execution_plans p
                   JOIN public.workspaces w ON w.id = p.workspace_id
                   WHERE p.id = plan_id AND w.user_id = (SELECT auth.uid())));

REVOKE ALL ON public.workspaces, public.execution_plans, public.audit_logs
    FROM PUBLIC, anon, authenticated, service_role;
-- Table-level SELECT would expose encrypted_token; grant only these columns.
GRANT SELECT (id, user_id, saas_type, last_health_score, updated_at)
    ON public.workspaces TO authenticated;
GRANT SELECT ON public.execution_plans TO authenticated;
GRANT SELECT ON public.audit_logs TO authenticated;
-- Trusted server role (Supabase BYPASSRLS); never expose this key to clients.
GRANT SELECT, INSERT, UPDATE, DELETE ON public.workspaces, public.execution_plans TO service_role;
GRANT SELECT, INSERT ON public.audit_logs TO service_role;

CREATE FUNCTION public.optimesh_deny_audit_mutation() RETURNS trigger
LANGUAGE plpgsql SET search_path = pg_catalog AS $$
BEGIN
    RAISE EXCEPTION 'OptiMesh audit logs are append-only' USING ERRCODE = '42501';
END;
$$;
REVOKE ALL ON FUNCTION public.optimesh_deny_audit_mutation() FROM PUBLIC, anon, authenticated, service_role;
CREATE TRIGGER audit_logs_no_change BEFORE UPDATE OR DELETE ON public.audit_logs
    FOR EACH ROW EXECUTE FUNCTION public.optimesh_deny_audit_mutation();
CREATE TRIGGER audit_logs_no_truncate BEFORE TRUNCATE ON public.audit_logs
    FOR EACH STATEMENT EXECUTE FUNCTION public.optimesh_deny_audit_mutation();

CREATE FUNCTION public.optimesh_touch_workspace() RETURNS trigger
LANGUAGE plpgsql SET search_path = pg_catalog AS $$
BEGIN
    NEW.updated_at = now();
    RETURN NEW;
END;
$$;
REVOKE ALL ON FUNCTION public.optimesh_touch_workspace() FROM PUBLIC, anon, authenticated, service_role;
CREATE TRIGGER workspaces_touch BEFORE UPDATE ON public.workspaces
    FOR EACH ROW EXECUTE FUNCTION public.optimesh_touch_workspace();
-- Owners/superusers can alter/drop triggers/tables; this is NOT superuser-proof.
COMMIT;
