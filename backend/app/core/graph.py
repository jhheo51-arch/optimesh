"""Trusted Python core; caller must authenticate before updating approval state."""
from copy import deepcopy
from threading import RLock
from typing import Protocol
from uuid import UUID, uuid4

from langchain_core.runnables import RunnableConfig
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph

from .sandbox import now
from .state import AuditEntry, Context, PlanItem, UniversalAgentState

class ApprovalError(ValueError):
    pass

class MetadataRepository(Protocol):
    def collect(self, workspace_id: str) -> Context: ...
    def read(self, workspace_id: str, target: str) -> dict[str, object]: ...
    def write(self, workspace_id: str, target: str, value: dict[str, object]) -> None: ...
    def append_audit(self, entries: list[AuditEntry]) -> None: ...

class Planner(Protocol):
    def plan(self, context: Context, prompt: str) -> list[PlanItem]: ...

def build_graph(repository: MetadataRepository, planner: Planner, *, persisted_plan_id: str | None = None):
    # Process-local ledger also rejects restarting an existing thread with new input.
    pending: dict[str, dict] = {}
    lock = RLock()

    def thread(config: RunnableConfig) -> str:
        value = config.get("configurable", {}).get("thread_id")
        if not isinstance(value, str) or not value.strip():
            raise ApprovalError("nonempty thread_id required")
        return value

    def context_retriever(state: UniversalAgentState, config: RunnableConfig):
        tid = thread(config)
        with lock:
            if tid in pending:
                raise ApprovalError("thread already used; create a new thread")
            if not state.get("workspace_id") or not state.get("user_prompt"):
                raise ApprovalError("workspace_id and user_prompt required")
            pending[tid] = {"workspace_id": state["workspace_id"], "claimed": False}
        return {"context": repository.collect(state["workspace_id"])}

    def action_planner(state: UniversalAgentState, config: RunnableConfig):
        items = planner.plan(deepcopy(state["context"]), state["user_prompt"])
        ids = [i["id"] for i in items]
        if len(ids) != len(set(ids)) or any(not isinstance(i, str) or not i for i in ids):
            raise ApprovalError("planner returned invalid item IDs")
        targets = [i["target_resource"] for i in items]
        if len(targets) != len(set(targets)):
            raise ApprovalError("planner returned duplicate targets")
        plan_id = persisted_plan_id or str(uuid4())
        with lock:
            pending[thread(config)].update(plan_id=plan_id, plan=deepcopy(items))
        # Never accept approval/snapshot/audit supplied in the initial input.
        return {"plan_id": plan_id, "plan": items, "status": "PENDING",
                "approved_item_ids": [], "actor": None, "rollback_snapshot": None,
                "execution_results": [], "audit": [], "errors": []}

    def tool_executor(state: UniversalAgentState, config: RunnableConfig):
        """Callable tool_executor is registered under the contracted node executor."""
        tid = thread(config)
        with lock:
            original = pending.get(tid)
            if not original or original["claimed"]:
                raise ApprovalError("unknown or already consumed execution")
            if (state.get("plan_id") != original["plan_id"]
                or state.get("plan") != original["plan"]
                or state.get("workspace_id") != original["workspace_id"]):
                raise ApprovalError("plan changed since planning")
            actor = state.get("actor")
            ids = state.get("approved_item_ids")
            valid_ids = {i["id"] for i in original["plan"]}
            if (state.get("status") != "APPROVED" or not isinstance(ids, list) or not ids
                or any(not isinstance(i, str) for i in ids)
                or len(ids) != len(set(ids)) or not set(ids) <= valid_ids):
                raise ApprovalError("explicit nonempty unique known approval IDs required")
            if not isinstance(actor, dict) or actor.get("role") not in ("PM", "DEV", "ADMIN"):
                raise ApprovalError("valid actor role required")
            try:
                UUID(actor["id"])
            except (ValueError, TypeError, KeyError, AttributeError):
                raise ApprovalError("actor UUID required") from None
            selected = [i for i in original["plan"] if i["id"] in ids]
            # Claim before any I/O: failures cannot cause automatic duplicate writes.
            original["claimed"] = True
            original["actor"] = deepcopy(actor)
            original["selected"] = deepcopy(selected)
            snapshot = {}
            results = []
            errors = []
            try:
                # All selected preimages are collected before the first mutation.
                snapshot = {i["target_resource"]: repository.read(state["workspace_id"], i["target_resource"])
                            for i in selected}
            except Exception as exc:
                errors.append(f"snapshot failed: {exc}")
            if not errors:
                for item in selected:
                    result = {"item_id": item["id"], "target_resource": item["target_resource"],
                              "write_ok": False, "verified": False}
                    try:
                        repository.write(state["workspace_id"], item["target_resource"], deepcopy(item["after"]))
                        result["write_ok"] = True
                    except Exception as exc:
                        result["error"] = str(exc)
                        errors.append(f'{item["id"]}: {exc}')
                    results.append(result)
            original["results"] = deepcopy(results)
            original["snapshot"] = deepcopy(snapshot)
            original["errors"] = errors[:]
        return {"rollback_snapshot": snapshot, "execution_results": results, "errors": errors}

    def verifier_and_logger(state: UniversalAgentState, config: RunnableConfig):
        with lock:
            receipt = pending[thread(config)]
            if receipt.get("logged"):
                raise ApprovalError("already logged")
            results = deepcopy(receipt["results"])
            errors = receipt["errors"][:]
            entries = []
            by_id = {i["id"]: i for i in receipt["selected"]}
            for result in results:
                item = by_id[result["item_id"]]
                outcome = "EXECUTION_FAILED"
                try:
                    # A timeout can occur after a side effect: always read back.
                    actual = repository.read(state["workspace_id"], item["target_resource"])
                    result["actual"] = actual
                    if result["write_ok"]:
                        result["verified"] = actual == item["after"]
                        if not result["verified"]:
                            raise ValueError("read-back mismatch")
                        outcome = "SUCCESS"
                except Exception as exc:
                    if result["write_ok"]:
                        outcome = "VERIFICATION_FAILED"
                    result["error"] = str(exc)
                    errors.append(f'{item["id"]}: {exc}')
                entries.append({"id": str(uuid4()), "plan_id": receipt["plan_id"],
                    "actor_id": receipt["actor"]["id"], "actor_role": receipt["actor"]["role"],
                    "action_type": item["action_type"], "target_resource": item["target_resource"],
                    "executed_at": now(), "result_status": outcome})
            # Mark consumed even if audit storage raises. No automatic retries of external writes.
            receipt["logged"] = True
            try:
                repository.append_audit(entries)
            except Exception as exc:
                errors.append(f"audit persistence failed: {exc}")
            success = bool(results) and not errors and all(r["verified"] for r in results)
        return {"execution_results": results, "audit": entries, "errors": errors,
                "status": "EXECUTED" if success else "APPROVED"}

    builder = StateGraph(UniversalAgentState)
    builder.add_node("context_retriever", context_retriever)
    builder.add_node("action_planner", action_planner)
    builder.add_node("executor", tool_executor)
    builder.add_node("verifier_and_logger", verifier_and_logger)
    builder.add_edge(START, "context_retriever")
    builder.add_edge("context_retriever", "action_planner")
    builder.add_edge("action_planner", "executor")
    builder.add_edge("executor", "verifier_and_logger")
    builder.add_edge("verifier_and_logger", END)
    return builder.compile(checkpointer=MemorySaver(), interrupt_before=["executor"])
