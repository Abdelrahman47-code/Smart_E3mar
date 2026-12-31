"""BDG2 hourly real-building data loader and reproducible forecasting baselines.

Dataset: Building Data Genome Project 2 (BDG2), Zenodo 3887306, CC BY 4.0.
DOI: 10.5281/zenodo.3887306

This module deliberately keeps BDG2 separate from the synthetic 15-minute
simulation pipeline. BDG2 meters are hourly and do not contain indoor
temperature, occupancy, or HVAC setpoints, so a dedicated causal hourly
feature set is used. All splits are chronological and building/site grouped
for transfer experiments.
"""

from functools import lru_cache
import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.preprocessing import StandardScaler
from xgboost import XGBRegressor

from app.core.config import get_settings
from app.core.logging import logger

BDG2_CITATION = (
    "Building Data Genome Project 2 (BDG2). Zenodo 3887306. "
    "DOI: 10.5281/zenodo.3887306. License: CC BY 4.0."
)

BDG2_FEATURE_DOCS: Dict[str, str] = {
    "outdoor_temp_c": "Site outdoor air temperature (°C) from BDG2 weather",
    "outdoor_dew_c": "Site dew-point temperature (°C) from BDG2 weather",
    "temp_dew_spread_c": "Air–dew point spread (°C), proxy for moisture deficit",
    "relative_humidity_pct": "Relative humidity (%) estimated from temperature and dew point",
    "wind_speed_mps": "Site wind speed (m/s)",
    "cloud_coverage_pct": "Cloud cover (%) from BDG2 weather",
    "sea_level_pressure_pa": "Sea-level pressure (Pa) from BDG2 weather",
    "precip_1h_mm": "Precipitation in the preceding hour (mm)",
    "hour_sin": "Cyclical sine encoding of hour-of-day",
    "hour_cos": "Cyclical cosine encoding of hour-of-day",
    "dow_sin": "Cyclical sine encoding of day-of-week",
    "dow_cos": "Cyclical cosine encoding of day-of-week",
    "month_sin": "Cyclical sine encoding of month-of-year",
    "month_cos": "Cyclical cosine encoding of month-of-year",
    "is_weekend": "Binary indicator (1 = Saturday/Sunday)",
    "log_sqm": "Natural log of metered floor area (m²) from BDG2 metadata",
    "occupants": "Metered occupant count from BDG2 metadata (site-median imputed)",
    "energy_kwh": "Current-hour electricity use (kWh), observed before forecasting the next hour",
    "energy_lag_1h": "Energy use 1 hour earlier (kWh)",
    "energy_lag_24h": "Energy use 24 hours earlier (kWh) — daily seasonal naive value",
    "energy_lag_168h": "Energy use 168 hours earlier (kWh) — weekly seasonal value",
    "energy_roll_mean_24h": "Trailing 24-hour mean energy use (kWh)",
    "energy_roll_mean_168h": "Trailing 7-day mean energy use (kWh)",
    "energy_roll_std_24h": "Trailing 24-hour standard deviation of energy use (kWh)",
}

BDG2_FEATURES: List[str] = list(BDG2_FEATURE_DOCS.keys())

DEFAULT_HOLDOUT_SITES: Tuple[str, ...] = ("Robin", "Shrew")
DEFAULT_MODELS: Tuple[str, ...] = ("seasonal_naive", "ridge", "xgboost")

_WEATHER_COLS = [
    "timestamp",
    "site_id",
    "airTemperature",
    "cloudCoverage",
    "dewTemperature",
    "precipDepth1HR",
    "seaLvlPressure",
    "windSpeed",
]

_METADATA_COLS = ["building_id", "site_id", "primaryspaceusage", "electricity", "sqm", "occupants", "yearbuilt"]


def _relative_humidity(temp_c: pd.Series, dew_c: pd.Series) -> pd.Series:
    """Magnus-formula RH estimate; deterministic and bounded to [0, 100]."""
    rh = 100.0 * np.exp((17.625 * dew_c) / (243.04 + dew_c) - (17.625 * temp_c) / (243.04 + temp_c))
    return rh.clip(0.0, 100.0)


def _bdg2_paths() -> Tuple[Path, Path, Path, Path]:
    data_dir = Path(get_settings().DATA_DIR) / "BDG2" / "data"
    return (
        data_dir / "meters" / "cleaned" / "electricity_cleaned.csv",
        data_dir / "metadata" / "metadata.csv",
        data_dir / "weather" / "weather.csv",
        data_dir,
    )


@lru_cache(maxsize=6)
def load_bdg2_panel(
    max_buildings_per_site: int = 4,
    min_coverage: float = 0.99,
    include_sites: Optional[Tuple[str, ...]] = None,
    start: str = "2016-01-01",
    end: str = "2017-12-31 23:00:00",
) -> Tuple[pd.DataFrame, Dict[str, Any]]:
    """Load a cached long-format BDG2 hourly panel with causal hourly features.

    Returns (panel, metadata). The panel has one row per building-hour and
    contains ``energy_kwh`` plus ``BDG2_FEATURES``. Building selection is
    deterministic: among office meters with an electricity flag, pick the
    ``max_buildings_per_site`` highest-coverage meters per site.
    """
    meter_path, metadata_path, weather_path, root = _bdg2_paths()
    for p in (meter_path, metadata_path, weather_path):
        if not p.exists():
            raise FileNotFoundError(f"BDG2 file not found: {p}")

    meta = pd.read_csv(metadata_path, usecols=_METADATA_COLS)
    meta = meta[(meta["primaryspaceusage"] == "Office") & (meta["electricity"] == "Yes")].copy()
    if include_sites is not None:
        meta = meta[meta["site_id"].isin(include_sites)].copy()
    if meta.empty:
        raise ValueError("No eligible BDG2 office meters found for the requested sites.")

    meter_cols = set(pd.read_csv(meter_path, nrows=0).columns)
    candidates = sorted(set(meta["building_id"]) & meter_cols)
    if not candidates:
        raise ValueError("No BDG2 meter columns matched the office metadata.")

    # First pass measures coverage only; second pass reads the selected meters.
    coverage = pd.read_csv(meter_path, usecols=["timestamp"] + candidates).notna().mean()
    coverage = coverage[coverage >= min_coverage]
    if coverage.empty:
        raise ValueError(f"No BDG2 office meters reached coverage >= {min_coverage}.")

    selected_ids: List[str] = []
    cov_frame = pd.DataFrame({"building_id": coverage.index, "coverage": coverage.values})
    cov_frame = cov_frame.merge(meta[["building_id", "site_id"]], on="building_id", how="left")
    cov_frame = cov_frame.dropna(subset=["site_id"])
    for site_id, group in cov_frame.groupby("site_id", sort=True):
        top = group.sort_values(["coverage", "building_id"], ascending=[False, True]).head(max_buildings_per_site)
        selected_ids.extend(top["building_id"].tolist())
    selected_ids = sorted(set(selected_ids))
    if not selected_ids:
        raise ValueError("BDG2 building selection produced no meters.")

    meters = pd.read_csv(meter_path, usecols=["timestamp"] + selected_ids)
    meters["timestamp"] = pd.to_datetime(meters["timestamp"], errors="coerce")
    meters = meters[(meters["timestamp"] >= pd.Timestamp(start)) & (meters["timestamp"] <= pd.Timestamp(end))]
    meters = meters.drop_duplicates("timestamp", keep="first").set_index("timestamp").sort_index()

    long = meters[selected_ids].reset_index().melt(
        id_vars="timestamp", var_name="building_id", value_name="energy_kwh"
    )
    long["energy_kwh"] = pd.to_numeric(long["energy_kwh"], errors="coerce")
    long = long.sort_values(["building_id", "timestamp"])

    # Interpolate short meter outages only; never extrapolate across the full range.
    long["energy_kwh"] = long.groupby("building_id")["energy_kwh"].transform(
        lambda s: s.interpolate(method="linear", limit=3).ffill().bfill()
    )

    info = meta[meta["building_id"].isin(selected_ids)][
        ["building_id", "site_id", "sqm", "occupants", "yearbuilt"]
    ].copy()
    site_median_occ = info.groupby("site_id")["occupants"].transform("median")
    info["occupants"] = info["occupants"].fillna(site_median_occ).fillna(info["occupants"].median()).fillna(0.0)
    info["sqm"] = info["sqm"].fillna(info["sqm"].median())
    long = long.merge(info, on="building_id", how="left")

    weather = pd.read_csv(weather_path, usecols=_WEATHER_COLS)
    weather["timestamp"] = pd.to_datetime(weather["timestamp"], errors="coerce")
    weather = weather.drop_duplicates(["timestamp", "site_id"], keep="first")
    weather = weather[
        (weather["timestamp"] >= pd.Timestamp(start)) & (weather["timestamp"] <= pd.Timestamp(end))
    ]
    for col in _WEATHER_COLS:
        if col not in ("timestamp", "site_id"):
            weather[col] = pd.to_numeric(weather[col], errors="coerce")
    weather = weather.sort_values(["site_id", "timestamp"])
    weather_cols = [c for c in _WEATHER_COLS if c not in ("timestamp", "site_id")]
    weather[weather_cols] = weather.groupby("site_id")[weather_cols].transform(
        lambda s: s.ffill().bfill()
    )
    # Some sites have no precipitation/pressure sensors at all. Fill those
    # columns with site median, then global median, then 0 so no building is
    # silently dropped from the panel.
    for col in weather_cols:
        site_median = weather.groupby("site_id")[col].transform("median")
        weather[col] = weather[col].fillna(site_median).fillna(weather[col].median()).fillna(0.0)
    long = long.merge(weather, on=["timestamp", "site_id"], how="left")

    long["outdoor_temp_c"] = long["airTemperature"]
    long["outdoor_dew_c"] = long["dewTemperature"]
    long["temp_dew_spread_c"] = long["outdoor_temp_c"] - long["outdoor_dew_c"]
    long["relative_humidity_pct"] = _relative_humidity(long["outdoor_temp_c"], long["outdoor_dew_c"])
    long["wind_speed_mps"] = long["windSpeed"]
    long["cloud_coverage_pct"] = long["cloudCoverage"]
    long["sea_level_pressure_pa"] = long["seaLvlPressure"]
    long["precip_1h_mm"] = long["precipDepth1HR"]

    ts = long["timestamp"]
    hour = ts.dt.hour + ts.dt.minute / 60.0
    dow = ts.dt.day_of_week
    month = ts.dt.month
    long["hour_sin"] = np.sin(2 * np.pi * hour / 24.0)
    long["hour_cos"] = np.cos(2 * np.pi * hour / 24.0)
    long["dow_sin"] = np.sin(2 * np.pi * dow / 7.0)
    long["dow_cos"] = np.cos(2 * np.pi * dow / 7.0)
    long["month_sin"] = np.sin(2 * np.pi * month / 12.0)
    long["month_cos"] = np.cos(2 * np.pi * month / 12.0)
    long["is_weekend"] = (dow >= 5).astype(float)
    long["log_sqm"] = np.log(long["sqm"].clip(lower=1.0))

    grp = long.groupby("building_id", sort=False)["energy_kwh"]
    long["energy_lag_1h"] = grp.shift(1)
    long["energy_lag_24h"] = grp.shift(24)
    long["energy_lag_168h"] = grp.shift(168)
    long["energy_roll_mean_24h"] = grp.transform(lambda s: s.rolling(24, min_periods=18).mean())
    long["energy_roll_mean_168h"] = grp.transform(lambda s: s.rolling(168, min_periods=120).mean())
    long["energy_roll_std_24h"] = grp.transform(lambda s: s.rolling(24, min_periods=18).std())

    long = long.dropna(subset=BDG2_FEATURES + ["energy_kwh"]).reset_index(drop=True)
    # Guard against degenerate/zero-variance weather values after joins.
    long = long[np.isfinite(long[BDG2_FEATURES].to_numpy(dtype=float)).all(axis=1)].reset_index(drop=True)

    metadata: Dict[str, Any] = {
        "dataset": "Building Data Genome Project 2 (BDG2)",
        "citation": BDG2_CITATION,
        "doi": "10.5281/zenodo.3887306",
        "root": str(root),
        "buildings": sorted(long["building_id"].unique().tolist()),
        "sites": sorted(long["site_id"].unique().tolist()),
        "rows": int(len(long)),
        "time_min": long["timestamp"].min().isoformat(),
        "time_max": long["timestamp"].max().isoformat(),
        "features": BDG2_FEATURES,
        "feature_docs": BDG2_FEATURE_DOCS,
        "selection": {
            "primaryspaceusage": "Office",
            "electricity": "Yes",
            "min_coverage": min_coverage,
            "max_buildings_per_site": max_buildings_per_site,
            "include_sites": list(include_sites) if include_sites else None,
        },
    }
    logger.info(
        "Loaded BDG2 panel: %d rows, %d buildings, %d sites",
        len(long),
        len(metadata["buildings"]),
        len(metadata["sites"]),
    )
    return long, metadata


def make_supervised(panel: pd.DataFrame, horizon_hours: int = 1) -> pd.DataFrame:
    """Add the future hourly target and drop rows without a valid horizon label."""
    if horizon_hours < 1:
        raise ValueError("horizon_hours must be >= 1")
    work = panel.copy().sort_values(["building_id", "timestamp"])
    work["y_future"] = work.groupby("building_id")["energy_kwh"].shift(-horizon_hours)
    work["target_time"] = work["timestamp"] + pd.Timedelta(hours=horizon_hours)
    return work.dropna(subset=["y_future"]).reset_index(drop=True)


def assign_temporal_split(
    df: pd.DataFrame,
    train_frac: float = 0.70,
    val_frac: float = 0.15,
) -> pd.DataFrame:
    """Assign chronological 70/15/15 splits independently inside each building."""
    work = df.copy().sort_values(["building_id", "timestamp"])
    work["split"] = "test"
    parts: List[pd.DataFrame] = []
    for _, group in work.groupby("building_id", sort=False):
        n = len(group)
        train_end = max(1, int(n * train_frac))
        val_end = max(train_end + 1, int(n * (train_frac + val_frac)))
        group = group.copy()
        group.iloc[:train_end, group.columns.get_loc("split")] = "train"
        group.iloc[train_end:val_end, group.columns.get_loc("split")] = "val"
        parts.append(group)
    return pd.concat(parts).sort_values(["building_id", "timestamp"]).reset_index(drop=True)


def _seasonal_lag_col(horizon_hours: int) -> str:
    return "energy_lag_24h" if horizon_hours < 24 else "energy_lag_168h"


def _fit_predict(
    model_type: str,
    train_df: pd.DataFrame,
    pred_df: pd.DataFrame,
    horizon_hours: int,
    seed: int,
    val_df: Optional[pd.DataFrame] = None,
    max_train_rows: int = 150_000,
) -> Tuple[np.ndarray, Dict[str, Any]]:
    """Fit one baseline and return predictions plus artifact metadata."""
    if model_type == "seasonal_naive":
        lag_col = _seasonal_lag_col(horizon_hours)
        return pred_df[lag_col].to_numpy(dtype=float), {"kind": "seasonal_naive", "lag": lag_col}

    if model_type not in {"ridge", "xgboost"}:
        raise ValueError(f"Unsupported BDG2 model type: {model_type}")

    train_use = train_df
    if len(train_use) > max_train_rows:
        train_use = train_use.sample(n=max_train_rows, random_state=seed).sort_index()
    x_train = train_use[BDG2_FEATURES].to_numpy(dtype=float)
    y_train = train_use["y_future"].to_numpy(dtype=float)
    x_pred = pred_df[BDG2_FEATURES].to_numpy(dtype=float)

    if model_type == "ridge":
        scaler = StandardScaler().fit(x_train)
        model = Ridge(alpha=1.0)
        model.fit(scaler.transform(x_train), y_train)
        pred = model.predict(scaler.transform(x_pred))
        return pred, {"kind": "sklearn_scaled", "scaler": scaler, "model": model}

    model = XGBRegressor(
        n_estimators=140,
        max_depth=5,
        learning_rate=0.06,
        subsample=0.85,
        colsample_bytree=0.85,
        random_state=seed,
        n_jobs=2,
        tree_method="hist",
    )
    if val_df is not None and len(val_df) > 0:
        model.fit(
            x_train,
            y_train,
            eval_set=[(val_df[BDG2_FEATURES].to_numpy(dtype=float), val_df["y_future"].to_numpy(dtype=float))],
            verbose=False,
        )
    else:
        model.fit(x_train, y_train)
    return model.predict(x_pred), {"kind": "xgboost", "model": model}


def _metrics_frame(df: pd.DataFrame, predictions: np.ndarray) -> Dict[str, float]:
    """Metrics with a stable MAPE calculated only on material-demand hours."""
    y_true = df["y_future"].to_numpy(dtype=float)
    y_pred = np.asarray(predictions, dtype=float)
    mask = np.abs(y_true) >= 1.0
    mape = (
        float(np.mean(np.abs((y_true[mask] - y_pred[mask]) / y_true[mask])) * 100.0)
        if mask.any()
        else 0.0
    )
    return {
        "mae": round(float(mean_absolute_error(y_true, y_pred)), 4),
        "rmse": round(float(np.sqrt(mean_squared_error(y_true, y_pred))), 4),
        "mape_ge_1kwh": round(mape, 2),
        "mape_samples": int(mask.sum()),
        "r2": round(float(r2_score(y_true, y_pred)), 4),
    }


def _persist_json(name: str, payload: Dict[str, Any]) -> str:
    out_dir = Path(get_settings().ARTIFACTS_DIR) / "bdg2"
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"{name}.json"
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return str(path)


def evaluate_bdg2_benchmark(
    horizon_hours: int = 1,
    models: Sequence[str] = DEFAULT_MODELS,
    max_buildings_per_site: int = 4,
    seed: int = 42,
    max_train_rows: int = 150_000,
) -> Dict[str, Any]:
    """O1: hourly forecast benchmark on real BDG2 meters with pooled metrics."""
    panel, meta = load_bdg2_panel(max_buildings_per_site=max_buildings_per_site)
    supervised = make_supervised(panel, horizon_hours=horizon_hours)
    split = assign_temporal_split(supervised)
    train = split[split["split"] == "train"]
    val = split[split["split"] == "val"]
    test = split[split["split"] == "test"]

    rows: List[Dict[str, Any]] = []
    per_building: List[Dict[str, Any]] = []
    previews: List[Dict[str, Any]] = []
    for model_type in models:
        pred, _ = _fit_predict(model_type, train, test, horizon_hours, seed, val, max_train_rows)
        metrics = _metrics_frame(test, pred)
        rows.append(
            {
                "model": model_type,
                "dataset": "BDG2",
                "horizon_hours": horizon_hours,
                "protocol": "temporal_holdout",
                "train_samples": int(len(train)) if model_type != "seasonal_naive" else 0,
                "test_samples": int(len(test)),
                **metrics,
            }
        )
        preview = test[["building_id", "timestamp", "y_future"]].copy().reset_index(drop=True)
        preview["predicted"] = pred
        preview = preview.tail(48)
        previews.append(
            {
                "model": model_type,
                "points": [
                    {
                        "building_id": str(r.building_id),
                        "time": r.timestamp.isoformat(),
                        "actual": round(float(r.y_future), 3),
                        "predicted": round(float(r.predicted), 3),
                    }
                    for r in preview.itertuples(index=False)
                ],
            }
        )
        for building_id, group in test.groupby("building_id", sort=True):
            idx = test.index.get_indexer(group.index)
            per_building.append(
                {
                    "model": model_type,
                    "building_id": building_id,
                    "site_id": group["site_id"].iloc[0],
                    "test_samples": int(len(group)),
                    **_metrics_frame(group, pred[idx]),
                }
            )

    best = min(rows, key=lambda r: r["rmse"])
    result: Dict[str, Any] = {
        "experiment_code": "EXP-9",
        "name": "BDG2 Real-Building Hourly Forecast Benchmark",
        "dataset_source": meta["citation"],
        "doi": meta["doi"],
        "horizon_hours": horizon_hours,
        "seed": seed,
        "buildings": meta["buildings"],
        "sites": meta["sites"],
        "rows": rows,
        "per_building": per_building,
        "previews": previews,
        "chart_metric": "rmse",
        "x_key": "model",
        "summary": (
            f"On {len(meta['buildings'])} real BDG2 office meters ({len(test)} held-out hours), "
            f"best {horizon_hours}h predictor by RMSE was {best['model']} "
            f"(RMSE={best['rmse']}, MAE={best['mae']}, R²={best['r2']})."
        ),
    }
    result["artifact_path"] = _persist_json(f"benchmark_h{horizon_hours}_s{seed}", result)
    logger.info("BDG2 benchmark complete: best=%s rmse=%s", best["model"], best["rmse"])
    return result


def evaluate_bdg2_transfer(
    holdout_sites: Sequence[str] = DEFAULT_HOLDOUT_SITES,
    horizon_hours: int = 1,
    few_shot_days: int = 7,
    models: Sequence[str] = DEFAULT_MODELS,
    max_buildings_per_site: int = 4,
    seed: int = 42,
    max_train_rows: int = 150_000,
) -> Dict[str, Any]:
    """O2: zero-shot and few-shot transfer to buildings/sites excluded from training."""
    holdout_sites_t = tuple(sorted(holdout_sites))
    panel, meta = load_bdg2_panel(max_buildings_per_site=max_buildings_per_site)
    supervised = make_supervised(panel, horizon_hours=horizon_hours)
    source = supervised[~supervised["site_id"].isin(holdout_sites_t)].copy()
    holdout = supervised[supervised["site_id"].isin(holdout_sites_t)].copy()
    if source.empty or holdout.empty:
        raise ValueError("BDG2 transfer split is empty; choose different holdout sites.")

    holdout_tests: List[pd.DataFrame] = []
    adaptation_frames: List[pd.DataFrame] = []
    for _, group in holdout.groupby("building_id", sort=True):
        sorted_group = group.sort_values("timestamp")
        cut = max(1, int(len(sorted_group) * 0.85))
        holdout_tests.append(sorted_group.iloc[cut:].copy())
        if few_shot_days > 0:
            cutoff = sorted_group["timestamp"].min() + pd.Timedelta(days=few_shot_days)
            adaptation_frames.append(sorted_group[sorted_group["timestamp"] < cutoff].copy())
    test = pd.concat(holdout_tests).sort_values(["building_id", "timestamp"]).reset_index(drop=True)
    adaptation = (
        pd.concat(adaptation_frames).sort_values(["building_id", "timestamp"]).reset_index(drop=True)
        if adaptation_frames
        else test.iloc[0:0].copy()
    )

    rows: List[Dict[str, Any]] = []
    per_building: List[Dict[str, Any]] = []
    for model_type in models:
        preds_by_protocol: Dict[str, np.ndarray] = {}
        if model_type == "seasonal_naive":
            protocols: Sequence[str] = ("zero_shot",)
        elif few_shot_days > 0:
            protocols = ("scratch", "zero_shot", "few_shot")
        else:
            protocols = ("zero_shot",)
        for protocol in protocols:
            if model_type == "seasonal_naive":
                pred, _ = _fit_predict(model_type, source, test, horizon_hours, seed)
            elif protocol == "scratch":
                # Trained ONLY on the target buildings' few-shot window (no source buildings)
                pred, _ = _fit_predict(model_type, adaptation, test, horizon_hours, seed, max_train_rows=max_train_rows)
            else:
                fit_source = source if protocol == "zero_shot" else pd.concat([source, adaptation], ignore_index=True)
                pred, _ = _fit_predict(model_type, fit_source, test, horizon_hours, seed, max_train_rows=max_train_rows)
            preds_by_protocol[protocol] = pred
            if protocol == "scratch":
                src_count = 0
                adapt_hours = int(len(adaptation))
            elif protocol == "few_shot":
                src_count = int(source["building_id"].nunique())
                adapt_hours = int(len(adaptation))
            else:
                src_count = int(source["building_id"].nunique())
                adapt_hours = 0
            rows.append(
                {
                    "model": model_type,
                    "protocol": protocol,
                    "dataset": "BDG2",
                    "horizon_hours": horizon_hours,
                    "holdout_sites": ",".join(holdout_sites_t),
                    "source_buildings": src_count,
                    "holdout_buildings": int(test["building_id"].nunique()),
                    "adaptation_hours": adapt_hours,
                    "test_samples": int(len(test)),
                    **_metrics_frame(test, pred),
                }
            )
            offset = 0
            for building_id, group in test.groupby("building_id", sort=True):
                n = len(group)
                per_building.append(
                    {
                        "model": model_type,
                        "protocol": protocol,
                        "building_id": building_id,
                        "site_id": group["site_id"].iloc[0],
                        "test_samples": n,
                        **_metrics_frame(group, pred[offset : offset + n]),
                    }
                )
                offset += n

    zero_best = min(
        (r for r in rows if r["protocol"] == "zero_shot"),
        key=lambda r: r["rmse"],
    )
    scratch_rows = [r for r in rows if r["protocol"] == "scratch"]
    scratch_note = ""
    if scratch_rows:
        scratch_best = min(scratch_rows, key=lambda r: r["rmse"])
        scratch_note = f" Target-only scratch ({few_shot_days}d) best RMSE={scratch_best['rmse']} ({scratch_best['model']})."
    few_rows = [r for r in rows if r["protocol"] == "few_shot"]
    few_gain = ""
    if few_rows:
        few_best = min(few_rows, key=lambda r: r["rmse"])
        delta = zero_best["rmse"] - few_best["rmse"]
        few_gain = (
            f" Few-shot adaptation ({few_shot_days}d) changed best RMSE by {delta:+.4f} "
            f"to {few_best['rmse']} ({few_best['model']})."
        )
    result: Dict[str, Any] = {
        "experiment_code": "EXP-10",
        "name": "BDG2 Scratch vs Zero/Few-Shot Transfer to Unseen Buildings",
        "dataset_source": meta["citation"],
        "doi": meta["doi"],
        "horizon_hours": horizon_hours,
        "holdout_sites": list(holdout_sites_t),
        "few_shot_days": few_shot_days,
        "seed": seed,
        "rows": rows,
        "per_building": per_building,
        "chart_metric": "rmse",
        "x_key": "model",
        "summary": (
            f"Transfer from {source['building_id'].nunique()} source buildings to "
            f"{test['building_id'].nunique()} held-out buildings across sites "
            f"{', '.join(holdout_sites_t)} (h={horizon_hours}h): zero-shot best RMSE={zero_best['rmse']} "
            f"({zero_best['model']}, R²={zero_best['r2']}).{scratch_note}{few_gain}"
        ),
    }
    result["artifact_path"] = _persist_json(
        f"transfer_h{horizon_hours}_holdout_{'_'.join(holdout_sites_t)}_s{seed}",
        result,
    )
    logger.info("BDG2 transfer complete: zero-shot best rmse=%s", zero_best["rmse"])
    return result


def dataset_summary(max_buildings_per_site: int = 4) -> Dict[str, Any]:
    """Lightweight dataset description for API/UI display without training."""
    _, meta = load_bdg2_panel(max_buildings_per_site=max_buildings_per_site)
    return {k: meta[k] for k in ("dataset", "citation", "doi", "buildings", "sites", "rows", "time_min", "time_max", "features", "feature_docs", "selection")}


def dataset_sample(limit: int = 200, max_buildings_per_site: int = 4) -> List[Dict[str, Any]]:
    """Return a deterministic sample of prepared hourly rows for inspection."""
    panel, _ = load_bdg2_panel(max_buildings_per_site=max_buildings_per_site)
    cols = ["timestamp", "building_id", "site_id", "energy_kwh"] + BDG2_FEATURES
    sample = panel[cols].head(max(1, min(limit, 2000)))
    out: List[Dict[str, Any]] = []
    for row in sample.itertuples(index=False):
        item: Dict[str, Any] = {
            "timestamp": row.timestamp.isoformat(),
            "building_id": row.building_id,
            "site_id": row.site_id,
            "energy_kwh": round(float(row.energy_kwh), 4),
        }
        item.update({c: round(float(getattr(row, c)), 4) for c in BDG2_FEATURES})
        out.append(item)
    return out
