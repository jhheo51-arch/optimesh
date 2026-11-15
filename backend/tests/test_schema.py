import json
from pathlib import Path
import pytest
from pglast import parse_sql, ast
from pglast.stream import RawStream

ROOT = Path(__file__).resolve().parents[2]
SQL = ROOT / "supabase/migrations/001_init_optimesh.sql"

def statements():
    return [r.stmt for r in parse_sql(SQL.read_text())]

def normalized(node):
    return RawStream()(node).lower()

def test_exact_tables_columns_types_defaults_and_checks():
    contract = json.loads((ROOT / "CONTRACTS.json").read_text())
    tables = {s.relation.relname: s for s in statements() if isinstance(s, ast.CreateStmt)}
    assert tables.keys() == contract["tables"].keys()
    for name, spec in contract["tables"].items():
        columns = {c.colname: c for c in tables[name].tableElts if isinstance(c, ast.ColumnDef)}
        assert list(columns) == spec["columns"]
        for c in columns.values():
            assert "not null" in normalized(c) or c.colname in {"encrypted_token", "rollback_snapshot"}
        assert "uuid" in normalized(columns["id"]) and "primary key" in normalized(columns["id"])
        assert "gen_random_uuid()" in normalized(columns["id"])
        for field, choices in spec.get("enums", {}).items():
            rendered = normalized(columns[field])
            assert "check" in rendered
            assert all("'" + choice.lower() + "'" in rendered for choice in choices)
    assert "jsonb" in normalized(tables["execution_plans"])
    assert "between 0 and 100" in normalized(tables["workspaces"])
    assert "references public.workspaces" in normalized(tables["execution_plans"])
    assert "references public.execution_plans" in normalized(tables["audit_logs"])
    assert "on delete cascade" not in normalized(tables["audit_logs"])
    for table, column in [("workspaces","updated_at"), ("execution_plans","created_at"), ("audit_logs","executed_at")]:
        assert "timestamptz" in normalized(tables[table]) or "timestamp with time zone" in normalized(tables[table])
        assert "default now()" in normalized(tables[table])

def test_security_structure_not_runtime():
    nodes = statements()
    text = "\n".join(normalized(n) for n in nodes)
    for table in ("workspaces", "execution_plans", "audit_logs"):
        assert f"alter table public.{table} enable row level security" in text
        assert f"alter table public.{table} force row level security" in text
    policies = [s for s in nodes if isinstance(s, ast.CreatePolicyStmt)]
    assert len(policies) == 3
    assert all(s.cmd_name == "select" and "auth.uid()" in normalized(s) for s in policies)
    grants = [normalized(s) for s in nodes if isinstance(s, ast.GrantStmt) and s.is_grant]
    client_grants = [s for s in grants if "authenticated" in s]
    assert len(client_grants) == 3
    assert all(s.startswith("grant select") for s in client_grants)
    workspace_grant = next(s for s in client_grants if "public.workspaces" in s)
    assert "encrypted_token" not in workspace_grant
    assert "select (" in workspace_grant
    audit_service = [s for s in grants if "service_role" in s and "public.audit_logs" in s]
    assert len(audit_service) == 1 and "select, insert" in audit_service[0]
    assert "update" not in audit_service[0] and "delete" not in audit_service[0]
    triggers = [normalized(s) for s in nodes if isinstance(s, ast.CreateTrigStmt)]
    assert any("before" in s and "update" in s and "delete" in s and "audit_logs" in s for s in triggers)
    assert any("truncate" in s and "audit_logs" in s for s in triggers)
    functions = [s for s in nodes if isinstance(s, ast.CreateFunctionStmt)]
    assert any("raise exception" in normalized(s) for s in functions)
    indexes = [s for s in nodes if isinstance(s, ast.IndexStmt)]
    assert len(indexes) >= 4

def test_sql_is_parseable():
    assert len(statements()) >= 25
