"""Run: cd backend && .venv/bin/python demo.py"""
import json
from uuid import uuid4
from app.core.graph import build_graph
from app.core.sandbox import RulePlanner, Sandbox

def run(selected_only=False):
    repo = Sandbox()
    graph = build_graph(repo, RulePlanner())
    config = {"configurable": {"thread_id": str(uuid4())}}
    initial = repo.score().display
    p = graph.invoke({"workspace_id": "sandbox", "user_prompt": "Remediate sandbox issues"}, config)
    assert graph.get_state(config).next == ("executor",)
    assert p["status"] == "PENDING" and not repo.writes
    assert p["rollback_snapshot"] is None and not repo.audit
    ids = [i["id"] for i in p["plan"]]
    if selected_only:
        ids = ids[:1]
    print(json.dumps({"phase": "PENDING", "score": initial, "next": ["executor"],
                      "writes": len(repo.writes), "diff": p["plan"]}, ensure_ascii=False))
    graph.update_state(config, {"status": "APPROVED", "approved_item_ids": ids,
                        "actor": {"id": str(uuid4()), "role": "ADMIN"}})
    result = graph.invoke(None, config)
    assert result["status"] == "EXECUTED"
    assert set(result["rollback_snapshot"]) == set(ids)
    graph.invoke(None, config)
    assert len(repo.writes) == len(ids)
    assert repo.score().display == (60 if selected_only else 100)
    print(json.dumps({"phase": result["status"], "selected": ids, "score": repo.score().display,
                      "snapshot": result["rollback_snapshot"], "audit": result["audit"],
                      "repeat_resume_writes": len(repo.writes)}, ensure_ascii=False))

if __name__ == "__main__":
    run(selected_only=True)
    run()
    print("DEMO PASS: partial 55 -> 60; full 55 -> 100; no duplicate writes")
