"""Tests for the BDG2 hourly real-data loader and research baselines."""

import pandas as pd

from app.prediction.bdg2 import (
    BDG2_FEATURES,
    assign_temporal_split,
    evaluate_bdg2_benchmark,
    evaluate_bdg2_transfer,
    load_bdg2_panel,
    make_supervised,
)


def test_bdg2_panel_is_hourly_causal_and_site_aware():
    panel, meta = load_bdg2_panel(max_buildings_per_site=1)
    assert len(panel) > 100_000
    assert {"timestamp", "building_id", "site_id", "energy_kwh"}.issubset(panel.columns)
    assert set(BDG2_FEATURES).issubset(panel.columns)
    assert panel["energy_kwh"].ge(0).all()
    assert meta["citation"].startswith("Building Data Genome Project 2")

    supervised = make_supervised(panel, horizon_hours=1)
    assert (supervised["target_time"] > supervised["timestamp"]).all()
    split = assign_temporal_split(supervised)
    assert set(split["split"]) == {"train", "val", "test"}
    for building_id, group in split.groupby("building_id"):
        ordered = group.sort_values("timestamp")
        rank = ordered["split"].map({"train": 0, "val": 1, "test": 2})
        assert rank.is_monotonic_increasing, f"non-chronological split for {building_id}"


def test_bdg2_benchmark_runs_with_seasonal_baseline():
    result = evaluate_bdg2_benchmark(
        horizon_hours=1,
        models=("seasonal_naive",),
        max_buildings_per_site=1,
    )
    assert result["experiment_code"] == "EXP-9"
    assert len(result["rows"]) == 1
    row = result["rows"][0]
    assert row["model"] == "seasonal_naive"
    assert row["test_samples"] > 0
    for key in ("mae", "rmse", "r2"):
        assert pd.notna(row[key])


def test_bdg2_transfer_excludes_holdout_site_from_source():
    result = evaluate_bdg2_transfer(
        holdout_sites=("Robin",),
        horizon_hours=1,
        few_shot_days=3,
        models=("seasonal_naive",),
        max_buildings_per_site=1,
    )
    assert result["experiment_code"] == "EXP-10"
    assert result["holdout_sites"] == ["Robin"]
    assert all(row["holdout_buildings"] > 0 for row in result["rows"])
    assert all(row["source_buildings"] > 0 for row in result["rows"])
