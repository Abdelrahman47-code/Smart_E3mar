"""Smoke test for the PatchTST deep-sequence benchmark."""

from app.prediction.patchtst import PatchTST, evaluate_bdg2_patchtst


def test_patchtst_forward_shape():
    model = PatchTST(seq_len=48, n_channels=4, patch_len=12, stride=12)
    import torch

    out = model(torch.randn(3, 48, 4))
    assert out.shape == (3,)


def test_bdg2_patchtst_benchmark_smoke():
    result = evaluate_bdg2_patchtst(
        seq_len=48,
        patch_len=12,
        stride=12,
        max_train_windows=500,
        max_val_windows=150,
        max_test_windows=200,
        epochs=1,
        batch_size=64,
    )
    assert result["experiment_code"] == "EXP-12"
    assert {row["model"] for row in result["rows"]} == {
        "seasonal_naive",
        "ridge",
        "xgboost",
        "patchtst",
    }
    assert all(row["test_windows"] == 200 for row in result["rows"])
