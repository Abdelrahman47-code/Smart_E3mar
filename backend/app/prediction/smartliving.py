"""SmartLivingEPC real-sensor loader and indoor-temperature forecasting baselines.

Dataset: SmartLivingEPC (Zenodo 15781077), CC BY 4.0.
DOI: 10.5281/zenodo.15781077

The BDG2 meters contain electricity but no indoor conditions. This module
loads the downloaded SmartLivingEPC building folders, aggregates irregular
temperature/humidity/CO2 sensor streams and hourly energy meters into a clean
hourly panel, and evaluates one-hour-ahead indoor temperature forecasting.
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
from app.prediction.bdg2 import assign_temporal_split

SMARTLIVING_CITATION = (
    "SmartLivingEPC. Zenodo 15781077. DOI: 10.5281/zenodo.15781077. "
    "License: CC BY 4.0."
)

SMARTLIVING_FEATURE_DOCS: Dict[str, str] = {
    "indoor_temp_c": "Mean indoor air temperature at prediction time (°C)",
    "avg_humidity_pct": "Mean indoor relative humidity at prediction time (%)",
    "avg_co2_ppm": "Mean indoor CO₂ concentration at prediction time (ppm)",
    "energy_kwh_log": "log(1 + hourly building electricity use in kWh)",
    "hour_sin": "Cyclical sine encoding of hour-of-day",
    "hour_cos": "Cyclical cosine encoding of hour-of-day",
    "dow_sin": "Cyclical sine encoding of day-of-week",
    "dow_cos": "Cyclical cosine encoding of day-of-week",
    "is_weekend": "Binary indicator (1 = Saturday/Sunday)",
    "temp_lag_1h": "Indoor temperature 1 hour earlier (°C)",
    "temp_lag_24h": "Indoor temperature 24 hours earlier (°C) — daily seasonal value",
    "temp_lag_168h": "Indoor temperature 168 hours earlier (°C) — weekly seasonal value",
    "temp_roll_mean_24h": "Trailing 24-hour mean indoor temperature (°C)",
    "temp_roll_std_24h": "Trailing 24-hour standard deviation of indoor temperature (°C)",
    "energy_lag_1h": "Electricity use 1 hour earlier (log kWh)",
    "energy_roll_mean_24h": "Trailing 24-hour mean electricity use (log kWh)",
}

SMARTLIVING_FEATURES: List[str] = list(SMARTLIVING_FEATURE_DOCS.keys())

DEFAULT_MODELS: Tuple[str, ...] = ("seasonal_naive", "ridge", "xgboost")

_SENSOR_RANGES: Dict[str, Tuple[float, float]] = {
    "ENERGYMETER": (0.0, np.inf),
    "TEMPERATURESENSOR": (5.0, 45.0),
    "HUMIDITYSENSOR": (0.0, 100.0),
    "CO2SENSOR": (300.0, 5000.0),
}


def _slug(label: str) -> str:
    return "".join(ch.lower() if ch.isalnum() else "_" for ch in label).strip("_")


def _smartliving_root() -> Path:
    return Path(get_settings().DATA_DIR) / "SmartLivingEPC"


def _aggregate_sensor(folder: Path, kind: str, output_col: str) -> pd.Series:
    """Aggregate all devices of one sensor kind in a building folder to hourly."""
    low, high = _SENSOR_RANGES[kind]
    frames: List[pd.DataFrame] = []
    for path in sorted(folder.glob(f"*{kind}.csv")):
        raw = pd.read_csv(path, usecols=["device_id", "timestamp", "meas_type", "value", "unit"])
        raw = raw[raw["meas_type"] == kind].copy()
        ts = pd.to_datetime(raw["timestamp"], errors="coerce", utc=True).dt.tz_localize(None)
        values = pd.to_numeric(raw["value"], errors="coerce")
        values = values.where((values >= low) & (values <= high))
        if kind == "ENERGYMETER" and values.notna().any():
            # Cap isolated meter spikes while retaining normal demand variance.
            cap = float(values.quantile(0.999))
            if np.isfinite(cap) and cap > 0:
                values = values.clip(upper=cap)
        frame = pd.DataFrame({"timestamp": ts, "value": values, "device_id": raw["device_id"]})
        frame = frame.dropna(subset=["timestamp", "value"])
        if not frame.empty:
            frames.append(frame)
    if not frames:
        return pd.Series(dtype=float, name=output_col)

    all_rows = pd.concat(frames, ignore_index=True)
    if kind == "ENERGYMETER":
        per_stamp = all_rows.groupby("timestamp")["value"].sum()
        hourly = per_stamp.resample("h").sum()
    else:
        per_stamp = all_rows.groupby("timestamp")["value"].mean()
        hourly = per_stamp.resample("h").mean()
    return hourly.rename(output_col)


@lru_cache(maxsize=4)
def load_smartliving_panel(min_hours: int = 1000) -> Tuple[pd.DataFrame, Dict[str, Any]]:
    """Load a cached hourly indoor-temperature panel from SmartLivingEPC folders."""
    root = _smartliving_root()
    if not root.exists():
        raise FileNotFoundError(f"SmartLivingEPC directory not found: {root}")

    parts: List[pd.DataFrame] = []
    summaries: List[Dict[str, Any]] = []
    for folder in sorted(p for p in root.iterdir() if p.is_dir()):
        temp = _aggregate_sensor(folder, "TEMPERATURESENSOR", "indoor_temp_c")
        if temp.empty or len(temp) < min_hours:
            continue
        energy = _aggregate_sensor(folder, "ENERGYMETER", "energy_kwh")
        humidity = _aggregate_sensor(folder, "HUMIDITYSENSOR", "avg_humidity_pct")
        co2 = _aggregate_sensor(folder, "CO2SENSOR", "avg_co2_ppm")

        building_id = _slug(folder.name)
        df = temp.to_frame()
        for series in (energy, humidity, co2):
            df = df.join(series, how="outer")
        df = df.sort_index()
        for col in ("energy_kwh", "avg_humidity_pct", "avg_co2_ppm"):
            if col not in df.columns:
                df[col] = np.nan
            df[col] = df[col].interpolate(limit=3).ffill().bfill().fillna(df[col].median()).fillna(0.0)

        df["building_id"] = building_id
        df["building_type"] = folder.name
        df = df.reset_index().rename(columns={"index": "timestamp"})
        df["energy_kwh"] = df["energy_kwh"].clip(lower=0.0)
        df["energy_kwh_log"] = np.log1p(df["energy_kwh"])
        df["avg_humidity_pct"] = df["avg_humidity_pct"].clip(0.0, 100.0)
        df["avg_co2_ppm"] = df["avg_co2_ppm"].clip(300.0, 5000.0)

        ts = df["timestamp"]
        hour = ts.dt.hour
        dow = ts.dt.day_of_week
        df["hour_sin"] = np.sin(2 * np.pi * hour / 24.0)
        df["hour_cos"] = np.cos(2 * np.pi * hour / 24.0)
        df["dow_sin"] = np.sin(2 * np.pi * dow / 7.0)
        df["dow_cos"] = np.cos(2 * np.pi * dow / 7.0)
        df["is_weekend"] = (dow >= 5).astype(float)

        grp = df.groupby("building_id")["indoor_temp_c"]
        egrp = df.groupby("building_id")["energy_kwh_log"]
        df["temp_lag_1h"] = grp.shift(1)
        df["temp_lag_24h"] = grp.shift(24)
        df["temp_lag_168h"] = grp.shift(168)
        df["temp_roll_mean_24h"] = grp.transform(lambda s: s.rolling(24, min_periods=18).mean())
        df["temp_roll_std_24h"] = grp.transform(lambda s: s.rolling(24, min_periods=18).std())
        df["energy_lag_1h"] = egrp.shift(1)
        df["energy_roll_mean_24h"] = egrp.transform(lambda s: s.rolling(24, min_periods=18).mean())

        df = df.dropna(subset=SMARTLIVING_FEATURES).reset_index(drop=True)
        if df.empty:
            continue
        parts.append(df)
        summaries.append(
            {
                "building_id": building_id,
                "building_type": folder.name,
                "hours": int(len(df)),
                "temp_min_c": round(float(df["indoor_temp_c"].min()), 2),
                "temp_max_c": round(float(df["indoor_temp_c"].max()), 2),
                "energy_kwh_median": round(float(df["energy_kwh"].median()), 2),
            }
        )

    if not parts:
        raise ValueError("No SmartLivingEPC building folder had sufficient indoor-temperature data.")

    panel = pd.concat(parts, ignore_index=True).sort_values(["building_id", "timestamp"]).reset_index(drop=True)
    meta: Dict[str, Any] = {
        "dataset": "SmartLivingEPC",
        "citation": SMARTLIVING_CITATION,
        "doi": "10.5281/zenodo.15781077",
        "root": str(root),
        "buildings": [s["building_id"] for s in summaries],
        "building_details": summaries,
        "rows": int(len(panel)),
        "time_min": panel["timestamp"].min().isoformat(),
        "time_max": panel["timestamp"].max().isoformat(),
        "features": SMARTLIVING_FEATURES,
        "feature_docs": SMARTLIVING_FEATURE_DOCS,
        "note": "Irregular sensor streams resampled to hourly means; temperatures outside 5–45°C discarded as sensor faults.",
    }
    logger.info(
        "Loaded SmartLivingEPC panel: %d rows, %d buildings",
        len(panel),
        len(meta["buildings"]),
    )
    return panel, meta


def make_supervised(panel: pd.DataFrame, horizon_hours: int = 1) -> pd.DataFrame:
    """Attach the future indoor temperature target without leaking future values."""
    if horizon_hours < 1:
        raise ValueError("horizon_hours must be >= 1")
    work = panel.copy().sort_values(["building_id", "timestamp"])
    work["y_future"] = work.groupby("building_id")["indoor_temp_c"].shift(-horizon_hours)
    work["target_time"] = work["timestamp"] + pd.Timedelta(hours=horizon_hours)
    return work.dropna(subset=["y_future"]).reset_index(drop=True)


def _fit_predict(
    model_type: str,
    train_df: pd.DataFrame,
    pred_df: pd.DataFrame,
    seed: int,
    val_df: Optional[pd.DataFrame] = None,
) -> np.ndarray:
    if model_type == "seasonal_naive":
        return pred_df["temp_lag_24h"].to_numpy(dtype=float)

    if model_type not in {"ridge", "xgboost"}:
        raise ValueError(f"Unsupported SmartLivingEPC model type: {model_type}")

    x_train = train_df[SMARTLIVING_FEATURES].to_numpy(dtype=float)
    y_train = train_df["y_future"].to_numpy(dtype=float)
    x_pred = pred_df[SMARTLIVING_FEATURES].to_numpy(dtype=float)

    if model_type == "ridge":
        scaler = StandardScaler().fit(x_train)
        model = Ridge(alpha=1.0)
        model.fit(scaler.transform(x_train), y_train)
        return model.predict(scaler.transform(x_pred))

    model = XGBRegressor(
        n_estimators=140,
        max_depth=4,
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
            eval_set=[(val_df[SMARTLIVING_FEATURES].to_numpy(dtype=float), val_df["y_future"].to_numpy(dtype=float))],
            verbose=False,
        )
    else:
        model.fit(x_train, y_train)
    return model.predict(x_pred)


def _metrics(y_true: pd.Series, predictions: np.ndarray) -> Dict[str, float]:
    y = y_true.to_numpy(dtype=float)
    p = np.asarray(predictions, dtype=float)
    return {
        "mae": round(float(mean_absolute_error(y, p)), 4),
        "rmse": round(float(np.sqrt(mean_squared_error(y, p))), 4),
        "r2": round(float(r2_score(y, p)), 4),
    }


def _persist(name: str, payload: Dict[str, Any]) -> str:
    out_dir = Path(get_settings().ARTIFACTS_DIR) / "smartliving"
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"{name}.json"
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return str(path)


def evaluate_smartliving_benchmark(
    horizon_hours: int = 1,
    models: Sequence[str] = DEFAULT_MODELS,
    seed: int = 42,
) -> Dict[str, Any]:
    """EXP-11: indoor-temperature forecast benchmark on real SmartLivingEPC sensors."""
    panel, meta = load_smartliving_panel()
    supervised = make_supervised(panel, horizon_hours=horizon_hours)
    split = assign_temporal_split(supervised)
    train = split[split["split"] == "train"]
    val = split[split["split"] == "val"]
    test = split[split["split"] == "test"]

    rows: List[Dict[str, Any]] = []
    per_building: List[Dict[str, Any]] = []
    previews: List[Dict[str, Any]] = []
    for model_type in models:
        pred = _fit_predict(model_type, train, test, seed, val)
        rows.append(
            {
                "model": model_type,
                "dataset": "SmartLivingEPC",
                "target": "indoor_temp_c",
                "horizon_hours": horizon_hours,
                "protocol": "temporal_holdout",
                "train_samples": int(len(train)) if model_type != "seasonal_naive" else 0,
                "test_samples": int(len(test)),
                **_metrics(test["y_future"], pred),
            }
        )
        preview = test[["building_id", "timestamp", "y_future"]].copy().reset_index(drop=True)
        preview["predicted"] = pred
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
                    for r in preview.tail(48).itertuples(index=False)
                ],
            }
        )
        offset = 0
        for building_id, group in test.groupby("building_id", sort=True):
            n = len(group)
            per_building.append(
                {
                    "model": model_type,
                    "building_id": building_id,
                    "building_type": group["building_type"].iloc[0],
                    "test_samples": n,
                    **_metrics(group["y_future"], pred[offset : offset + n]),
                }
            )
            offset += n

    best = min(rows, key=lambda r: r["rmse"])
    result: Dict[str, Any] = {
        "experiment_code": "EXP-11",
        "name": "SmartLivingEPC Indoor Temperature Benchmark",
        "dataset_source": meta["citation"],
        "doi": meta["doi"],
        "horizon_hours": horizon_hours,
        "seed": seed,
        "buildings": meta["buildings"],
        "building_details": meta["building_details"],
        "rows": rows,
        "per_building": per_building,
        "previews": previews,
        "chart_metric": "rmse",
        "x_key": "model",
        "summary": (
            f"On {len(meta['buildings'])} real SmartLivingEPC buildings ({len(test)} held-out hours), "
            f"best {horizon_hours}h indoor-temperature predictor by RMSE was {best['model']} "
            f"(RMSE={best['rmse']}°C, MAE={best['mae']}°C, R²={best['r2']})."
        ),
    }
    result["artifact_path"] = _persist(f"benchmark_h{horizon_hours}_s{seed}", result)
    logger.info("SmartLivingEPC benchmark complete: best=%s rmse=%s", best["model"], best["rmse"])
    return result


def dataset_summary() -> Dict[str, Any]:
    """Lightweight dataset description for API/UI display."""
    _, meta = load_smartliving_panel()
    return {k: meta[k] for k in ("dataset", "citation", "doi", "buildings", "building_details", "rows", "time_min", "time_max", "features", "feature_docs", "note")}


def dataset_sample(limit: int = 200) -> List[Dict[str, Any]]:
    """Return a deterministic hourly sample for inspection."""
    panel, _ = load_smartliving_panel()
    cols = ["timestamp", "building_id", "building_type", "indoor_temp_c", "energy_kwh"] + SMARTLIVING_FEATURES
    sample = panel[cols].head(max(1, min(limit, 2000)))
    out: List[Dict[str, Any]] = []
    for row in sample.itertuples(index=False):
        item: Dict[str, Any] = {
            "timestamp": row.timestamp.isoformat(),
            "building_id": row.building_id,
            "building_type": row.building_type,
            "energy_kwh": round(float(row.energy_kwh), 4),
        }
        item.update({c: round(float(getattr(row, c)), 4) for c in SMARTLIVING_FEATURES})
        out.append(item)
    return out
