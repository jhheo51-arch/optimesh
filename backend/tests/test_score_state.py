from typing import get_type_hints
import pytest
from app.core.health import health_score
from app.core.state import UniversalAgentState

def test_state_contract():
    assert {"context", "plan", "status", "approved_item_ids", "actor",
            "rollback_snapshot", "execution_results", "audit", "errors",
            "workspace_id", "plan_id", "user_prompt"} <= get_type_hints(UniversalAgentState).keys()

@pytest.mark.parametrize("counts,raw,display", [
    ((2, 3, 0), 55, 55), ((1, 2, 3), 72, 72), ((0, 0, 0), 100, 100), ((10, 0, 0), -50, 0)])
def test_formula(counts, raw, display):
    score = health_score(*counts)
    assert (score.raw, score.display) == (raw, display)

@pytest.mark.parametrize("bad", [-1, 1.5, True, "1", None])
@pytest.mark.parametrize("position", range(3))
def test_reject_bad_counts(bad, position):
    counts = [0, 0, 0]
    counts[position] = bad
    with pytest.raises(ValueError):
        health_score(*counts)
