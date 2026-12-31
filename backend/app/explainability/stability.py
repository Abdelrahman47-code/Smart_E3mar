"""SHAP global feature-rank stability across seeds on real BDG2 data."""

from pathlib import Path
import json
from typing import Any, Dict, List, Sequence

import numpy as np
import pandas as pd
import shap

from app.core.config import get_settings
from app.core.logging import logger
from app.prediction.bdg2 import (
    BDG2_FEATURES,
    _fit_predict,
    assign_temporal_split,
    load_bdg2_panel,
    make_supervised,
)

DEFAULT_SEEDS: Sequence[int] = (41, 42, 43)


def _rank_summary(explainer: shap.TreeExplainer, df: pd.DataFrame, top_k: int) -> Dict[str, Any]:
    """Compute mean |SHAP| feature importance and ranks for a slice of rows."""
    x_eval = df[BDG2_FEATURES].to_numpy(dtype=float)
    shap_values = np.asarray(explainer.shap_values(x_eval))
    mean_abs = np.mean(np.abs(shap_values), axis=0)
    importance = {
        feature: round(float(value), 6)
        for feature, value in zip(BDG2_FEATURES, mean_abs)
    }
    ranked = sorted(importance.items(), key=lambda kv: kv[1], reverse=True)
    ranks = pd.Series(
        {feature: rank for rank, (feature, _) in enumerate(ranked, start=1)}
    ).reindex(BDG2_FEATURES)
    return {
        "eval_samples": int(len(df)),
        "importance": importance,
        "ranks": ranks,
        "top_features": [f for f, _ in ranked[:top_k]],
        "top_set": {f for f, _ in ranked[:top_k]},
    }


def _pair_metrics(a: Dict[str, Any], b: Dict[str, Any], top_k: int) -> Dict[str, float]:
    spearman = float(a["ranks"].corr(b["ranks"], method="spearman"))
    kendall = float(a["ranks"].corr(b["ranks"], method="kendall"))
    union = a["top_set"] | b["top_set"]
    jaccard = len(a["top_set"] & b["top_set"]) / max(1, len(union))
    return {
        "spearman_rank_corr": round(spearman, 4),
        "kendall_tau": round(kendall, 4),
        f"top_{top_k}_jaccard": round(float(jaccard), 4),
    }


def evaluate_shap_stability(
    horizon_hours: int = 1,
    seeds: Sequence[int] = DEFAULT_SEEDS,
    max_train_rows: int = 60_000,
    eval_samples: int = 2_000,
    top_k: int = 5,
) -> Dict[str, Any]:
    """EXP-14: SHAP rank agreement across seeds, across buildings/sites, and across time."""
    if len(seeds) < 2:
        raise ValueError("At least two seeds are required for rank stability.")

    panel, meta = load_bdg2_panel()
    supervised = make_supervised(panel, horizon_hours=horizon_hours)
    split = assign_temporal_split(supervised)
    train = split[split["split"] == "train"]
    val = split[split["split"] == "val"].sort_values("timestamp").reset_index(drop=True)
    eval_df = val.sample(n=min(eval_samples, len(val)), random_state=42).sort_index()

    runs: List[Dict[str, Any]] = []
    seed_summaries: Dict[int, Dict[str, Any]] = {}
    ref_explainer = None
    for seed in seeds:
        _, payload = _fit_predict(
            "xgboost",
            train,
            eval_df,
            horizon_hours,
            int(seed),
            max_train_rows=max_train_rows,
        )
        explainer = shap.TreeExplainer(payload["model"])
        if ref_explainer is None:
            ref_explainer = explainer
        stats = _rank_summary(explainer, eval_df, top_k)
        seed_summaries[int(seed)] = stats
        runs.append(
            {
                "seed": int(seed),
                "train_samples": int(min(max_train_rows, len(train))),
                "eval_samples": stats["eval_samples"],
                "importance": stats["importance"],
                "ranks": {f: int(stats["ranks"][f]) for f in BDG2_FEATURES},
                "top_features": stats["top_features"],
            }
        )

    pairs: List[Dict[str, Any]] = []
    for i, seed_a in enumerate(seeds):
        for seed_b in list(seeds)[i + 1 :]:
            m = _pair_metrics(seed_summaries[int(seed_a)], seed_summaries[int(seed_b)], top_k)
            pairs.append(
                {
                    "dimension": "seed",
                    "comparison": f"seed {seed_a} vs {seed_b}",
                    "seed_pair": f"{seed_a}-{seed_b}",
                    "seed_a": int(seed_a),
                    "seed_b": int(seed_b),
                    **m,
                }
            )

    # Across-time stability (early vs late half of validation period)
    time_stability: List[Dict[str, Any]] = []
    if ref_explainer is not None and len(val) >= 200:
        mid = len(val) // 2
        early_df = val.iloc[:mid].sample(n=min(eval_samples // 2, mid), random_state=42)
        late_df = val.iloc[mid:].sample(n=min(eval_samples // 2, len(val) - mid), random_state=43)
        early_stats = _rank_summary(ref_explainer, early_df, top_k)
        late_stats = _rank_summary(ref_explainer, late_df, top_k)
        m = _pair_metrics(early_stats, late_stats, top_k)
        time_stability.append(
            {
                "dimension": "time",
                "comparison": "early_val vs late_val",
                "seed_pair": "early-vs-late",
                **m,
            }
        )

    # Across-building/site stability (pairwise across top sites with sufficient rows)
    site_stability: List[Dict[str, Any]] = []
    if ref_explainer is not None:
        site_counts = val["site_id"].value_counts()
        eligible_sites = [str(s) for s, cnt in site_counts.items() if cnt >= 200][:5]
        site_stats: Dict[str, Dict[str, Any]] = {}
        for site in eligible_sites:
            s_df = val[val["site_id"] == site]
            s_sample = s_df.sample(n=min(400, len(s_df)), random_state=42)
            site_stats[site] = _rank_summary(ref_explainer, s_sample, top_k)
        for i, site_a in enumerate(eligible_sites):
            for site_b in eligible_sites[i + 1 :]:
                m = _pair_metrics(site_stats[site_a], site_stats[site_b], top_k)
                site_stability.append(
                    {
                        "dimension": "site",
                        "comparison": f"{site_a} vs {site_b}",
                        "seed_pair": f"{site_a}-{site_b}",
                        **m,
                    }
                )

    all_rows = pairs + time_stability + site_stability
    mean_spearman = float(np.mean([p["spearman_rank_corr"] for p in pairs]))
    mean_kendall = float(np.mean([p["kendall_tau"] for p in pairs]))
    mean_jaccard = float(np.mean([p[f"top_{top_k}_jaccard"] for p in pairs]))
    time_sp = time_stability[0]["spearman_rank_corr"] if time_stability else None
    site_sp = float(np.mean([p["spearman_rank_corr"] for p in site_stability])) if site_stability else None

    extra_parts = []
    if time_sp is not None:
        extra_parts.append(f"across-time Spearman={time_sp:.4f}")
    if site_sp is not None:
        extra_parts.append(f"across-site mean Spearman={site_sp:.4f}")
    extra_text = ("; " + ", ".join(extra_parts)) if extra_parts else ""

    result: Dict[str, Any] = {
        "experiment_code": "EXP-14",
        "name": "BDG2 SHAP Rank Stability (Seeds, Sites & Time)",
        "dataset_source": meta["citation"],
        "doi": meta["doi"],
        "horizon_hours": horizon_hours,
        "seeds": [int(s) for s in seeds],
        "runs": runs,
        "pairwise": pairs,
        "time_stability": time_stability,
        "site_stability": site_stability,
        "rows": all_rows,
        "chart_metric": "spearman_rank_corr",
        "x_key": "comparison",
        "summary": (
            f"Across {len(seeds)} seeded XGBoost models on {len(eval_df):,} BDG2 validation hours (h={horizon_hours}h): "
            f"seed SHAP Spearman={mean_spearman:.4f}, Kendall tau={mean_kendall:.4f}, "
            f"top-{top_k} Jaccard={mean_jaccard:.4f}{extra_text}."
        ),
    }

    out_dir = Path(get_settings().ARTIFACTS_DIR) / "bdg2"
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"shap_stability_h{horizon_hours}_s{'-'.join(str(s) for s in seeds)}.json"
    path.write_text(json.dumps(result, indent=2), encoding="utf-8")
    result["artifact_path"] = str(path)
    logger.info("SHAP stability complete: seed Spearman=%s, time=%s, site=%s", mean_spearman, time_sp, site_sp)
    return result
