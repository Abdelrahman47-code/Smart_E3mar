"""Explainable AI module: SHAP feature attribution + causal/trade-off control explanations.

Explicitly separates statistical feature attribution (SHAP values for predictive models)
from prescriptive control decision explanations (MPC/RL/RBC rationale & trade-offs).
"""

from pathlib import Path
import pickle
from typing import Any, Dict, List

import numpy as np
import shap

from app.prediction.pipeline import FEATURE_COLS, FEATURE_DOCS


def compute_shap_explanation(artifact_path: str, sample_index: int = -1) -> Dict[str, Any]:
    """Compute global SHAP feature importance and local waterfall contributions."""
    p = Path(artifact_path)
    if not p.exists():
        raise FileNotFoundError(f"Model artifact not found: {artifact_path}")
    if p.suffix == ".pt":
        return {
            "supported": False,
            "reason": "SHAP Tree/LinearExplainer applies to tabular models (Linear, Random Forest, XGBoost). Select a tree or linear model for exact SHAP attributions.",
            "global_importance": [],
            "local_explanation": [],
        }

    with open(p, "rb") as f:
        payload = pickle.load(f)

    X_train = payload["X_train"]
    X_test = payload["X_test"]
    model = payload["model"]

    idx = sample_index if 0 <= sample_index < len(X_test) else len(X_test) - 1
    bg = X_train[: min(120, len(X_train))]
    eval_slice = X_test[-min(80, len(X_test)) :]

    if payload["kind"] == "sklearn_scaled":
        scaler = payload["scaler"]
        explainer = shap.LinearExplainer(model, scaler.transform(bg))
        shap_vals = explainer.shap_values(scaler.transform(eval_slice))
        single_vals = explainer.shap_values(scaler.transform(X_test[idx : idx + 1]))[0]
        base_val = float(explainer.expected_value)
    else:
        explainer = shap.TreeExplainer(model)
        shap_vals = explainer.shap_values(eval_slice)
        single_vals = explainer.shap_values(X_test[idx : idx + 1])[0]
        ev = explainer.expected_value
        base_val = float(ev[0] if isinstance(ev, (list, np.ndarray)) else ev)

    mean_abs = np.mean(np.abs(shap_vals), axis=0)
    global_importance = sorted(
        [
            {
                "feature": feat,
                "description": FEATURE_DOCS.get(feat, feat),
                "mean_abs_shap": round(float(val), 4),
            }
            for feat, val in zip(FEATURE_COLS, mean_abs)
        ],
        key=lambda r: r["mean_abs_shap"],
        reverse=True,
    )

    sample_row = X_test[idx]
    local_explanation = sorted(
        [
            {
                "feature": feat,
                "description": FEATURE_DOCS.get(feat, feat),
                "feature_value": round(float(fval), 3),
                "shap_value": round(float(sval), 4),
                "direction": "increases_prediction" if sval >= 0 else "decreases_prediction",
            }
            for feat, fval, sval in zip(FEATURE_COLS, sample_row, single_vals)
        ],
        key=lambda r: abs(r["shap_value"]),
        reverse=True,
    )

    predicted_val = float(base_val + np.sum(single_vals))

    # Beeswarm-style summary sample points (top 6 features across 30 eval samples)
    top_feats = [g["feature"] for g in global_importance[:6]]
    summary_points: List[Dict[str, Any]] = []
    for f_name in top_feats:
        f_idx = FEATURE_COLS.index(f_name)
        col_vals = eval_slice[:, f_idx]
        col_min, col_max = float(np.min(col_vals)), float(np.max(col_vals))
        span = max(1e-6, col_max - col_min)
        for row_i in range(min(30, len(eval_slice))):
            summary_points.append({
                "feature": f_name,
                "shap_value": round(float(shap_vals[row_i, f_idx]), 4),
                "normalized_feature_value": round(float((eval_slice[row_i, f_idx] - col_min) / span), 3),
                "raw_value": round(float(eval_slice[row_i, f_idx]), 3),
            })

    return {
        "supported": True,
        "attribution_note": (
            "SHAP values quantify statistical feature contribution to the predictive model output relative to the training baseline; "
            "they indicate correlation learned by the model rather than direct physical causality."
        ),
        "sample_index": idx,
        "base_value": round(base_val, 3),
        "predicted_value": round(predicted_val, 3),
        "global_importance": global_importance,
        "local_explanation": local_explanation,
        "summary_points": summary_points,
    }
