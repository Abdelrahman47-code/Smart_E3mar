"""Tests for quantile interval calibration and coverage reporting."""

from app.prediction.uncertainty import evaluate_bdg2_uncertainty


def test_bdg2_quantile_coverage_bounds():
    result = evaluate_bdg2_uncertainty(models=("seasonal_naive",), alpha=0.05)
    assert result["experiment_code"] == "EXP-13"
    row = result["rows"][0]
    assert 0.0 <= row["empirical_coverage"] <= 1.0
    assert row["mean_interval_width_kwh"] > 0
    assert row["interval_score"] > 0
    assert len(result["previews"][0]["points"]) == 48
