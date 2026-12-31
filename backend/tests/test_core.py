"""Automated tests for simulation physics, prediction leakage safety, optimization, and API contracts."""

from fastapi.testclient import TestClient

from app.main import app
from app.optimization.controllers import MPCController, RuleBasedController
from app.prediction.pipeline import prepare_supervised_features, generate_benchmark_timeseries
from app.simulation.base import HVACAction
from app.simulation.building_configs import build_nexus_hq_config
from app.simulation.local_rc import LocalThermalSimulator


def test_local_rc_simulator_physics_and_bounds():
    cfg = build_nexus_hq_config()
    sim = LocalThermalSimulator()
    s0 = sim.reset(cfg, scenario="hot_weather", seed=42)
    assert s0.building_code == "nexus_hq"
    assert len(s0.zones) == 24
    assert "Simplified Physics" in s0.data_source_label

    # Apply cooling setpoint and verify simulation advances cleanly
    actions = {z["code"]: HVACAction(setpoint_c=21.5, hvac_mode="cooling") for z in cfg["zones"]}
    s1 = sim.step(actions=actions, dt_seconds=900)
    assert s1.step_index == 1
    assert s1.total_energy_kwh > 0.0


def test_temporal_split_features_have_no_nan():
    cfg = build_nexus_hq_config()
    df, _ = generate_benchmark_timeseries(cfg, days=8, seed=7)
    X, y, _ = prepare_supervised_features(df, target="energy_kwh", horizon_minutes=60)
    assert len(X) == len(y)
    assert len(X) > 200
    assert not X.isna().any().any()
    assert not y.isna().any()


def test_mpc_vs_rbc_controller_returns_valid_actions():
    cfg = build_nexus_hq_config()
    sim = LocalThermalSimulator()
    state = sim.reset(cfg, scenario="normal_weather", seed=42)

    rbc = RuleBasedController().decide(state, cfg)
    mpc = MPCController().decide(state, cfg)
    assert set(rbc.keys()) == set(mpc.keys())
    for code, dec in mpc.items():
        assert 17.0 <= dec.action.setpoint_c <= 28.0
        assert "why_chosen" in dec.explanation


def test_api_endpoints_end_to_end():
    with TestClient(app) as client:
        health = client.get("/api/v1/health")
        assert health.status_code == 200
        assert health.json()["status"] == "ok"

        buildings = client.get("/api/v1/buildings")
        assert buildings.status_code == 200
        data = buildings.json()
        assert len(data) >= 2
        assert len(data[0]["zones"]) == 24

        dash = client.get("/api/v1/dashboard/summary?building_code=nexus_hq")
        assert dash.status_code == 200
        assert len(dash.json()["history"]) >= 8

        sim_step = client.post("/api/v1/simulation/step")
        assert sim_step.status_code == 200
        assert sim_step.json()["step_index"] >= 1

        # Train XGBoost & Random Forest and verify SHAP + Forecast
        train_resp = client.post(
            "/api/v1/prediction/train",
            json={
                "building_code": "nexus_hq",
                "target": "energy_kwh",
                "horizon_minutes": 60,
                "model_types": ["random_forest", "xgboost"],
                "days": 10,
                "seed": 42,
            },
        )
        assert train_resp.status_code == 200
        trained_ids = train_resp.json()["model_ids"]
        assert len(trained_ids) == 2

        fc_resp = client.post(
            "/api/v1/prediction/forecast",
            json={"building_code": "nexus_hq", "target": "energy_kwh", "horizon_minutes": 60},
        )
        assert fc_resp.status_code == 200
        assert "predicted_value" in fc_resp.json()["forecast"]

        shap_resp = client.get(f"/api/v1/explainability/shap?model_id={trained_ids[0]}")
        assert shap_resp.status_code == 200
        assert shap_resp.json()["supported"] is True
        assert len(shap_resp.json()["global_importance"]) > 0

        # Execute EXP-2 and export CSV
        exp_resp = client.post(
            "/api/v1/experiments/run",
            json={"experiment_code": "EXP-2", "steps": 16, "seed": 42},
        )
        assert exp_resp.status_code == 200
        exp_id = exp_resp.json()["id"]

        csv_resp = client.get(f"/api/v1/experiments/{exp_id}/export")
        assert csv_resp.status_code == 200
        assert "total_energy_kwh" in csv_resp.text

        rep_csv = client.get("/api/v1/reports/summary?format=csv")
        assert rep_csv.status_code == 200
        assert "energy_kwh" in rep_csv.text
