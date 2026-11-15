-- ADDITIVE Stage A internals. 001 and all three contracted tables remain unchanged.
-- Explicitly apply only to a reviewed target; application startup never runs this DDL.
BEGIN;
CREATE TABLE public.optimesh_resources (
    workspace_id uuid NOT NULL REFERENCES public.workspaces(id) ON DELETE RESTRICT,
    id text NOT NULL,
    metadata text NOT NULL CHECK (jsonb_typeof(metadata::jsonb) = 'object'),
    PRIMARY KEY (workspace_id, id)
);
CREATE TABLE public.optimesh_control (
    plan_id uuid PRIMARY KEY REFERENCES public.execution_plans(id) ON DELETE RESTRICT,
    workspace_id uuid NOT NULL REFERENCES public.workspaces(id) ON DELETE RESTRICT,
    phase text NOT NULL CHECK (phase IN ('NEW','EXECUTING','ROLLING_BACK','EXECUTED','ROLLED_BACK','ERROR','UNKNOWN')),
    lease_until double precision NOT NULL DEFAULT 0,
    token text NOT NULL DEFAULT '',
    data text NOT NULL CHECK (jsonb_typeof(data::jsonb) = 'object')
);
CREATE INDEX optimesh_control_workspace ON public.optimesh_control(workspace_id);
ALTER TABLE public.optimesh_resources ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.optimesh_resources FORCE ROW LEVEL SECURITY;
ALTER TABLE public.optimesh_control ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.optimesh_control FORCE ROW LEVEL SECURITY;
-- No client policies or grants. Internals are trusted server-only, never API responses.
REVOKE ALL ON public.optimesh_resources, public.optimesh_control FROM PUBLIC, anon, authenticated, service_role;
GRANT SELECT, INSERT, UPDATE ON public.optimesh_resources, public.optimesh_control TO service_role;
COMMIT;
