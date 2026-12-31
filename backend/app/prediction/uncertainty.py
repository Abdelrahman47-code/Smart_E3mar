"""Conformal quantile intervals and coverage evaluation for BDG2 forecasts."""

from pathlib import Path
import json
from typing import Any, Dict, List, Sequence

import numpy as np
import pandas as pd

from app.core.config import get_settings
from app.core.logging import logger
from app.prediction.bdg2 import (
    _fit_predict,
    assign_temporal_split,
    load_bdg2_panel,
    make_supervised,
)

DEFAULT_MODELS: Sequence[str] = ("seasonal_naive", "ridge", "xgboost")


def evaluate_bdg2_uncertainty(
    horizon_hours: int = 1,
    alpha: float = 0.05,
    models: Sequence[str] = DEFAULT_MODELS,
    seed: int = 42,
) -> Dict[str, Any]:
    """EXP-13: calibrate 1-alpha prediction intervals on validation residuals.

    Reports empirical coverage (PICP), mean interval width (MPIW) and the
    mean interval score. Calibration uses only the chronological validation
    split; the test split is touched once for reporting.
    """
    if not 0.0 < alpha < 1.0:
        raise ValueError("alpha must be between 0 and 1")

    panel, meta = load_bdg2_panel()
    supervised = make_supervised(panel, horizon_hours=horizon_hours)
    split = assign_temporal_split(supervised)
    train = split[split["split"] == "train"]
    val = split[split["split"] == "val"]
    test = split[split["split"] == "test"]

    rows: List[Dict[str, Any]] = []
    previews: List[Dict[str, Any]] = []
    for model_type in models:
        val_pred, _ = _fit_predict(model_type, train, val, horizon_hours, seed)
        residuals = val["y_future"].to_numpy(dtype=float) - val_pred
        q_low = float(np.quantile(residuals, alpha / 2.0))
        q_high = float(np.quantile(residuals, 1.0 - alpha / 2.0))

        test_pred, _ = _fit_predict(model_type, train, test, horizon_hours, seed)
        lower = test_pred + q_low
        upper = test_pred + q_high
        y_test = test["y_future"].to_numpy(dtype=float)

        coverage = float(np.mean((y_test >= lower) & (y_test <= upper)))
        width = float(np.mean(upper - lower))
        below = np.maximum(lower - y_test, 0.0)
        above = np.maximum(y_test - upper, 0.0)
        interval_score = float(np.mean((upper - lower) + (2.0 / alpha) * (below + above)))

        rows.append(
            {
                "model": model_type,
                "dataset": "BDG2",
                "horizon_hours": horizon_hours,
                "target_coverage": round(1.0 - alpha, 3),
                "empirical_coverage": round(coverage, 4),
                "mean_interval_width_kwh": round(width, 4),
                "interval_score": round(interval_score, 4),
                "calibration_samples": int(len(val)),
                "test_samples": int(len(test)),
                "residual_quantile_low": round(q_low, 4),
                "residual_quantile_high": round(q_high, 4),
            }
        )
        preview = test[["building_id", "timestamp", "y_future"]].copy().reset_index(drop=True)
        preview["predicted"] = test_pred
        preview["lower"] = lower
        preview["upper"] = upper
        previews.append(
            {
                "model": model_type,
                "points": [
                    {
                        "building_id": str(r.building_id),
                        "time": r.timestamp.isoformat(),
                        "actual": round(float(r.y_future), 3),
                        "predicted": round(float(r.predicted), 3),
                        "lower_ci": round(float(r.lower), 3),
                        "upper_ci": round(float(r.upper), 3),
                    }
                    for r in preview.tail(48).itertuples(index=False)
                ],
            }
        )

    best = min(rows, key=lambda r: r["interval_score"])
    result: Dict[str, Any] = {
        "experiment_code": "EXP-13",
        "name": "BDG2 Quantile Forecast Coverage",
        "dataset_source": meta["citation"],
        "doi": meta["doi"],
        "horizon_hours": horizon_hours,
        "alpha": alpha,
        "seed": seed,
        "rows": rows,
        "previews": previews,
        "chart_metric": "empirical_coverage",
        "x_key": "model",
        "summary": (
            f"Validation-calibrated {int((1 - alpha) * 100)}% intervals on {len(test):,} held-out BDG2 hours: "
            f"best interval score {best['interval_score']} for {best['model']} with empirical coverage "
            f"{best['empirical_coverage']} (target {1 - alpha})."
        ),
    }
    out_dir = Path(get_settings().ARTIFACTS_DIR) / "bdg2"
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"uncertainty_h{horizon_hours}_a{alpha}_s{seed}.json"
    path.write_text(json.dumps(result, indent=2), encoding="utf-8")
    result["artifact_path"] = str(path)
    logger.info("BDG2 uncertainty evaluation complete: best interval score=%s", best["interval_score"])
    return result
