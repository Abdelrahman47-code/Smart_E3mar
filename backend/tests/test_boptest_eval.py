"""Tests for the BOPTEST closed-loop experiment's graceful skip path."""

from app.experiments.boptest_eval import evaluate_boptest_closed_loop
from app.simulation.building_configs import build_nexus_hq_config


def test_boptest_experiment_reports_skip_when_service_unavailable(monkeypatch):
    monkeypatch.setattr("app.simulation.boptest.BOPTESTAdapter.check_health", lambda self: False)
    result = evaluate_boptest_closed_loop(build_nexus_hq_config(), steps=12)
    assert result["experiment_code"] == "EXP-16"
    assert result["status"] == "skipped"
    assert result["rows"] == []
    assert "not reachable" in result["summary"]
