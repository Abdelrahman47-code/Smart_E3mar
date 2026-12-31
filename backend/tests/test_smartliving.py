"""Tests for the SmartLivingEPC real-sensor loader and indoor benchmark."""

import pandas as pd

from app.prediction.smartliving import (
    SMARTLIVING_FEATURES,
    evaluate_smartliving_benchmark,
    load_smartliving_panel,
    make_supervised,
)


def test_smartliving_panel_is_hourly_and_causal():
    panel, meta = load_smartliving_panel()
    assert len(panel) > 20_000
    assert len(meta["buildings"]) >= 5
    assert {"timestamp", "building_id", "indoor_temp_c"}.issubset(panel.columns)
    assert set(SMARTLIVING_FEATURES).issubset(panel.columns)
    assert panel["indoor_temp_c"].between(5.0, 45.0).all()

    supervised = make_supervised(panel, horizon_hours=1)
    assert (supervised["target_time"] > supervised["timestamp"]).all()
    assert supervised["y_future"].between(5.0, 45.0).all()


def test_smartliving_benchmark_runs_with_seasonal_baseline():
    result = evaluate_smartliving_benchmark(models=("seasonal_naive",))
    assert result["experiment_code"] == "EXP-11"
    assert len(result["rows"]) == 1
    row = result["rows"][0]
    assert row["target"] == "indoor_temp_c"
    assert row["test_samples"] > 0
    for key in ("mae", "rmse", "r2"):
        assert pd.notna(row[key])
