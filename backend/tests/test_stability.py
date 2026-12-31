"""Tests for SHAP global-rank stability reporting."""

from app.explainability.stability import evaluate_shap_stability


def test_shap_stability_pairwise_metrics():
    result = evaluate_shap_stability(seeds=(41, 42), max_train_rows=8_000, eval_samples=300, top_k=3)
    assert result["experiment_code"] == "EXP-14"
    assert len(result["pairwise"]) == 1
    pair = result["pairwise"][0]
    assert -1.0 <= pair["spearman_rank_corr"] <= 1.0
    assert -1.0 <= pair["kendall_tau"] <= 1.0
    assert 0.0 <= pair["top_3_jaccard"] <= 1.0
    assert result["rows"] == result["pairwise"] + result["time_stability"] + result["site_stability"]
    assert len(result["time_stability"]) == 1
    assert len(result["site_stability"]) >= 1
