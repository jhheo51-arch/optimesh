from copy import deepcopy
from uuid import uuid4
import pytest
from langgraph.checkpoint.memory import MemorySaver
from app.core.graph import build_graph, ApprovalError
from app.core.sandbox import Sandbox, RulePlanner
from app.core.state import UniversalAgentState

def config(thread="t"):
    return {"configurable": {"thread_id": thread}}

def start(graph, thread="t", **extra):
    return graph.invoke({"workspace_id": "w", "user_prompt": "fix all", **extra}, config(thread))

def approve(graph, ids, thread="t", **extra):
    graph.update_state(config(thread), {"status": "APPROVED", "approved_item_ids": ids,
        "actor": {"id": str(uuid4()), "role": "ADMIN"}, **extra})

def setup():
    sandbox = Sandbox()
    return sandbox, build_graph(sandbox, RulePlanner())

def test_breakpoint_and_selected_resume_snapshot_and_repeat():
    repo, graph = setup()
    initial = deepcopy(repo.resources)
    pending = start(graph)
    assert graph.get_state(config()).next == ("executor",)
    assert pending["status"] == "PENDING"
    assert pending["rollback_snapshot"] is None
    assert pending["audit"] == [] and repo.audit == [] and repo.writes == []
    assert repo.resources == initial
    selected = pending["plan"][0]
    # A live edit after planning proves the snapshot is not captured at planning.
    repo.resources[selected["id"]]["value"]["live"] = 42
    latest = deepcopy(repo.resources[selected["id"]]["value"])
    approve(graph, [selected["id"]])
    result = graph.invoke(None, config())
    assert result["status"] == "EXECUTED"
    assert result["rollback_snapshot"] == {selected["id"]: latest}
    assert repo.resources[selected["id"]]["value"] == selected["after"]
    assert all(repo.resources[k] == v for k, v in initial.items() if k != selected["id"])
    assert len(result["audit"]) == len(repo.audit) == len(repo.writes) == 1
    assert result["audit"][0]["result_status"] == "SUCCESS"
    graph.invoke(None, config())
    assert len(repo.writes) == len(repo.audit) == 1

def test_full_mock_55_to_100():
    repo, graph = setup()
    assert repo.score().display == 55
    p = start(graph)
    assert len(p["plan"]) == 5
    approve(graph, [i["id"] for i in p["plan"]])
    assert graph.invoke(None, config())["status"] == "EXECUTED"
    assert repo.score().display == 100

@pytest.mark.parametrize("changes", [
    {}, {"status": "APPROVED"}, {"status": "REJECTED"},
    {"status": "APPROVED", "approved_item_ids": []},
    {"status": "APPROVED", "approved_item_ids": ["unknown"]},
    {"status": "APPROVED", "approved_item_ids": ["pr-1", "pr-1"]},
    {"status": "APPROVED", "approved_item_ids": ["pr-1"], "actor": {"id": str(uuid4()), "role": "root"}},
    {"status": "APPROVED", "approved_item_ids": ["pr-1"], "actor": {"id": "", "role": "PM"}},
])
def test_invalid_approval_fail_closed(changes):
    repo, graph = setup()
    start(graph)
    graph.update_state(config(), changes or {"errors": []})
    with pytest.raises(ApprovalError):
        graph.invoke(None, config())
    assert not repo.writes and not repo.audit
    assert graph.get_state(config()).values["rollback_snapshot"] is None

def test_injected_initial_approval_reset_and_thread_isolation():
    repo, graph = setup()
    a = start(graph, status="APPROVED", approved_item_ids=["pr-1"],
              actor={"id": str(uuid4()), "role": "ADMIN"}, rollback_snapshot={"fake": {}},
              audit=[{"fake": True}])
    b = start(graph, "other")
    assert a["status"] == b["status"] == "PENDING"
    assert a["plan_id"] != b["plan_id"]
    approve(graph, ["pr-1"])
    graph.invoke(None, config())
    assert graph.get_state(config("other")).values["status"] == "PENDING"
    with pytest.raises(ApprovalError):
        graph.invoke(None, config("other"))
    assert len(repo.writes) == 1

def test_missing_thread_and_resume_unknown():
    repo, graph = setup()
    with pytest.raises(ValueError):
        graph.invoke({"workspace_id": "w", "user_prompt": "fix"})
    with pytest.raises(Exception):
        graph.invoke(None, config("missing"))
    assert not repo.writes

@pytest.mark.parametrize("mode,expected", [("fail", "EXECUTION_FAILED"), ("mismatch", "VERIFICATION_FAILED"),
                                          ("read_fail", "VERIFICATION_FAILED")])
def test_failed_execution_or_verification_never_executed(mode, expected):
    repo, graph = setup()
    start(graph)
    repo.mode = mode
    approve(graph, ["pr-1", "pr-2"])
    result = graph.invoke(None, config())
    assert result["status"] == "APPROVED"
    assert result["errors"]
    assert len(result["audit"]) == 2
    assert {a["result_status"] for a in result["audit"]} == {expected}
    assert all(not r["verified"] for r in result["execution_results"])
    assert len(result["rollback_snapshot"]) == 2
    graph.invoke(None, config())
    assert len(repo.audit) == 2

def test_forged_plan_and_repeated_new_input_rejected():
    repo, graph = setup()
    p = start(graph)
    forged = deepcopy(p["plan"])
    forged[0]["after"] = {"admin": True}
    approve(graph, ["pr-1"], plan=forged)
    with pytest.raises(ApprovalError):
        graph.invoke(None, config())
    assert not repo.writes
    with pytest.raises(ApprovalError):
        start(graph)

def test_write_exception_still_reads_actual_side_effect():
    class SideEffectThenFail(Sandbox):
        def write(self, workspace_id, target, value):
            super().write(workspace_id, target, value)
            raise RuntimeError("timeout after mutation")
    repo = SideEffectThenFail()
    graph = build_graph(repo, RulePlanner())
    start(graph)
    approve(graph, ["pr-1"])
    result = graph.invoke(None, config())
    assert result["status"] == "APPROVED"
    assert result["execution_results"][0]["actual"] == {"closed": True}
    assert result["audit"][0]["result_status"] == "EXECUTION_FAILED"
    assert not result["execution_results"][0]["verified"]

def test_snapshot_failure_aborts_all_writes():
    class SnapshotFails(Sandbox):
        def read(self, workspace_id, target):
            raise RuntimeError("snapshot unavailable")
    repo = SnapshotFails()
    graph = build_graph(repo, RulePlanner())
    start(graph)
    approve(graph, ["pr-1", "pr-2"])
    result = graph.invoke(None, config())
    assert result["status"] == "APPROVED" and result["errors"]
    assert not repo.writes and not result["audit"]
    assert result["rollback_snapshot"] == {}

def test_snapshot_all_reads_before_first_write():
    class Ordered(Sandbox):
        def __init__(self):
            super().__init__()
            self.events = []
        def read(self, workspace_id, target):
            self.events.append(("read", target))
            return super().read(workspace_id, target)
        def write(self, workspace_id, target, value):
            self.events.append(("write", target))
            return super().write(workspace_id, target, value)
    repo = Ordered()
    graph = build_graph(repo, RulePlanner())
    start(graph)
    assert not repo.events
    approve(graph, ["pr-1", "pr-2"])
    graph.invoke(None, config())
    assert repo.events == [("read","pr-1"), ("read","pr-2"), ("write","pr-1"),
                           ("write","pr-2"), ("read","pr-1"), ("read","pr-2")]

def test_audit_storage_failure_cannot_report_executed():
    class AuditFails(Sandbox):
        def append_audit(self, entries):
            raise RuntimeError("audit storage unavailable")
    repo = AuditFails()
    graph = build_graph(repo, RulePlanner())
    start(graph)
    approve(graph, ["pr-1"])
    result = graph.invoke(None, config())
    assert result["status"] == "APPROVED"
    assert "audit persistence failed" in result["errors"][0]
    graph.invoke(None, config())
    assert len(repo.writes) == 1
