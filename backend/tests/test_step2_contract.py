import inspect
from abc import ABC
import importlib
import pytest
from app.adapters.base import BaseSaaSAdapter

def test_requested_adapter_contract_is_abstract():
    assert inspect.isabstract(BaseSaaSAdapter), 'BaseSaaSAdapter must be a genuine ABC, not a Protocol'
    expected={'fetch_metadata','run_diagnostics','execute_plan','create_snapshot','restore_snapshot'}
    assert expected <= BaseSaaSAdapter.__abstractmethods__
    with pytest.raises(TypeError):BaseSaaSAdapter()
