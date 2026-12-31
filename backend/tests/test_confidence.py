"""Tests for confidence-aware decision gating."""

from app.experiments.runner import run_experiment
from app.optimization.confidence import apply_forecast_confidence, interval_confidence
from app.simulation.building_configs import build_nexus_hq_config
from app.simulation.local_rc import LocalThermalSimulator
from app.optimization.controllers import get_controller


def test_interval_confidence_levels():
    assert interval_confidence(100.0, (90.0, 110.0))["level"] == "high"
    assert interval_confidence(100.0, (80.0, 125.0))["level"] == "moderate"
    assert interval_confidence(100.0, (40.0, 160.0))["level"] == "low"


def test_confidence_gate_softens_setpoint_and_records_reason():
    cfg = build_nexus_hq_config()
    state = LocalThermalSimulator().reset(cfg, scenario="normal_weather", seed=42)
    decisions = get_controller("mpc").decide(state, cfg)
    before = {code: dec.action.setpoint_c for code, dec in decisions.items()}
    apply_forecast_confidence(
        decisions,
        predicted_energy_kwh=100.0,
        energy_interval=(40.0, 160.0),
        comfort_band=(20.0, 24.0),
    )
    assert any(dec.action.setpoint_c != before[code] for code, dec in decisions.items())
    assert all("forecast_confidence" in dec.explanation for dec in decisions.values())


def test_exp15_confidence_gate_experiment():
    result = run_experiment(
        "EXP-15",
        primary_building=build_nexus_hq_config(),
        unseen_building=build_nexus_hq_config(),
        steps=12,
    )
    assert result["experiment_code"] == "EXP-15"
    assert len(result["rows"]) == 2
    assert {row["confidence_gate"] for row in result["rows"]} == {False, True}
