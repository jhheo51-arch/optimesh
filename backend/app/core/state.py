from typing import Literal, NotRequired, TypedDict

Status = Literal["PENDING", "APPROVED", "REJECTED", "EXECUTED", "ROLLED_BACK"]
Role = Literal["PM", "DEV", "ADMIN"]
Severity = Literal["Critical", "Medium", "Low"]

class Resource(TypedDict):
    id: str
    kind: str
    severity: Severity
    value: dict[str, object]
    desired: dict[str, object]

class Context(TypedDict):
    resources: list[Resource]
    collected_at: str

class PlanItem(TypedDict):
    id: str
    target_resource: str
    action_type: str
    before: dict[str, object]
    after: dict[str, object]

class Actor(TypedDict):
    id: str
    role: Role

class ExecutionResult(TypedDict):
    item_id: str
    target_resource: str
    write_ok: bool
    verified: bool
    actual: NotRequired[dict[str, object]]
    error: NotRequired[str]

class AuditEntry(TypedDict):
    id: str
    plan_id: str
    actor_id: str
    actor_role: Role
    action_type: str
    target_resource: str
    executed_at: str
    result_status: Literal["SUCCESS", "EXECUTION_FAILED", "VERIFICATION_FAILED"]

class UniversalAgentState(TypedDict, total=False):
    workspace_id: str
    plan_id: str
    user_prompt: str
    context: Context
    plan: list[PlanItem]
    status: Status
    approved_item_ids: list[str]
    actor: Actor | None
    rollback_snapshot: dict[str, dict[str, object]] | None
    execution_results: list[ExecutionResult]
    audit: list[AuditEntry]
    errors: list[str]
