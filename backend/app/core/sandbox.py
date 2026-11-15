"""Deterministic local metadata only. Never calls a SaaS or database."""
from copy import deepcopy
from datetime import datetime, timezone
from .health import health_score
from .state import AuditEntry, Context, PlanItem, Resource

def now() -> str:
    return datetime.now(timezone.utc).isoformat()

class Sandbox:
    def __init__(self):
        specs = [
            ("pr-1", "GitHub stale PR", "Medium", {"closed": False}, {"closed": True}),
            ("pr-2", "GitHub stale PR", "Medium", {"closed": False}, {"closed": True}),
            ("table-1", "Supabase table without RLS", "Critical", {"rls": False}, {"rls": True}),
            ("table-2", "Supabase table without RLS", "Critical", {"rls": False}, {"rls": True}),
            ("page-1", "Notion page without owner", "Medium", {"owner": None}, {"owner": "sandbox-owner"}),
        ]
        self.resources: dict[str, Resource] = {
            i: {"id": i, "kind": k, "severity": s, "value": v, "desired": d}
            for i, k, s, v, d in specs}
        self.writes: list[str] = []
        self._audit: list[AuditEntry] = []
        self.mode = "normal"

    @property
    def audit(self) -> list[AuditEntry]:
        return deepcopy(self._audit)

    def collect(self, workspace_id: str) -> Context:
        return {"resources": deepcopy(list(self.resources.values())), "collected_at": now()}

    def read(self, workspace_id: str, target: str) -> dict[str, object]:
        if self.mode == "read_fail" and target in self.writes:
            raise RuntimeError("sandbox read-back failure")
        return deepcopy(self.resources[target]["value"])

    def write(self, workspace_id: str, target: str, value: dict[str, object]) -> None:
        self.writes.append(target)
        if self.mode == "fail":
            raise RuntimeError("sandbox write failure")
        if self.mode != "mismatch":
            self.resources[target]["value"] = deepcopy(value)

    def append_audit(self, entries: list[AuditEntry]) -> None:
        self._audit.extend(deepcopy(entries))

    def score(self):
        counts = {"Critical": 0, "Medium": 0, "Low": 0}
        for r in self.resources.values():
            if r["value"] != r["desired"]:
                counts[r["severity"]] += 1
        return health_score(counts["Critical"], counts["Medium"], counts["Low"])

class RulePlanner:
    def plan(self, context: Context, prompt: str) -> list[PlanItem]:
        # Step 1: explicit deterministic "remediate all issues" sandbox policy.
        return [{"id": r["id"], "target_resource": r["id"], "action_type": "REMEDIATE",
                 "before": deepcopy(r["value"]), "after": deepcopy(r["desired"])}
                for r in context["resources"] if r["value"] != r["desired"]]
