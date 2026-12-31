"""Predictive AI pipeline: temporal dataset creation, training, validation, and forecasting.

Enforces strict chronological train/val/test separation to prevent temporal data leakage.
Supports Linear Regression, Random Forest (with tree-variance uncertainty), XGBoost, and PyTorch LSTM.
"""

from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import pickle
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.preprocessing import StandardScaler
import torch
import torch.nn as nn
from xgboost import XGBRegressor

from app.core.config import get_settings
from app.core.logging import logger
from app.simulation.base import HVACAction
from app.simulation.local_rc import LocalThermalSimulator


FEATURE_DOCS: Dict[str, str] = {
    "outdoor_temp_c": "Outdoor dry-bulb temperature (°C)",
    "outdoor_humidity_pct": "Outdoor relative humidity (%)",
    "solar_irradiance_w_m2": "Global horizontal solar irradiance (W/m²)",
    "total_occupancy": "Total building occupant count",
    "avg_indoor_temp_c": "Building mean indoor air temperature (°C)",
    "avg_setpoint_c": "Mean active HVAC zone setpoint (°C)",
    "hour_sin": "Cyclical sine encoding of hour-of-day",
    "hour_cos": "Cyclical cosine encoding of hour-of-day",
    "is_weekend": "Binary indicator (1 = Saturday/Sunday, 0 = weekday)",
    "energy_lag_1": "Building energy consumption 15 minutes prior (kWh)",
    "energy_lag_4": "Building energy consumption 1 hour prior (kWh)",
    "temp_lag_1": "Mean indoor temperature 15 minutes prior (°C)",
    "energy_roll_mean_4": "Trailing 1-hour mean energy consumption (kWh)",
}

FEATURE_COLS = list(FEATURE_DOCS.keys())


class LSTMRegressor(nn.Module):
    """Lightweight PyTorch LSTM sequence model for building time-series forecasting."""

    def __init__(self, input_dim: int, hidden_dim: int = 32) -> None:
        super().__init__()
        self.lstm = nn.LSTM(input_dim, hidden_dim, num_layers=1, batch_first=True)
        self.head = nn.Sequential(nn.Linear(hidden_dim, 16), nn.ReLU(), nn.Linear(16, 1))

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        out, _ = self.lstm(x)
        return self.head(out[:, -1, :]).squeeze(-1)


def generate_benchmark_timeseries(
    building_config: Dict[str, Any],
    days: int = 30,
    seed: int = 42,
) -> Tuple[pd.DataFrame, str]:
    """Generate a multi-day 15-minute physical simulation dataset for training & evaluation."""
    sim = LocalThermalSimulator()
    rng = np.random.default_rng(seed)
    steps_per_day = 96  # 24h * 4 (15-min steps)
    total_steps = days * steps_per_day

    sim.reset(building_config=building_config, scenario="normal_weather", seed=seed)
    rows: List[Dict[str, Any]] = []

    for step in range(total_steps):
        day_idx = step // steps_per_day
        # Vary daily weather & occupancy regime so models learn realistic variance
        sim_dt = datetime(2026, 5, 1, 0, 0, tzinfo=timezone.utc) + timedelta(minutes=15 * step)
        sim._sim_time = sim_dt  # noqa: SLF001
        seasonal_shift = 4.0 * np.sin(2 * np.pi * day_idx / max(7, days))
        day_noise = float(rng.normal(0.0, 1.2)) if step % steps_per_day == 0 else 0.0
        if step % steps_per_day == 0:
            sim._occupancy_multiplier = float(np.clip(1.0 + rng.normal(0.0, 0.18), 0.4, 1.4))  # noqa: SLF001

        # Vary setpoint schedule slightly across days for identifiability
        hour = sim_dt.hour
        sp = 21.8 + (0.6 if day_idx % 3 == 0 else 0.0) if 7 <= hour <= 19 else 25.0
        actions = {z["code"]: HVACAction(setpoint_c=sp, hvac_mode="auto") for z in building_config["zones"]}
        st = sim.step(actions=actions, dt_seconds=900)

        avg_sp = float(np.mean([z.setpoint_c for z in st.zones.values()]))
        rows.append({
            "sim_time_iso": st.sim_time_iso,
            "outdoor_temp_c": round(st.outdoor_temp_c + seasonal_shift + day_noise, 2),
            "outdoor_humidity_pct": st.outdoor_humidity_pct,
            "solar_irradiance_w_m2": st.solar_irradiance_w_m2,
            "total_occupancy": st.total_occupancy,
            "avg_indoor_temp_c": st.avg_indoor_temp_c,
            "avg_setpoint_c": round(avg_sp, 2),
            "energy_kwh": st.total_energy_kwh,
            "hour": hour + sim_dt.minute / 60.0,
            "is_weekend": 1.0 if sim_dt.weekday() >= 5 else 0.0,
        })

    df = pd.DataFrame(rows)
    dataset_source = f"LocalThermalSimulator RC Benchmark ({days}d @ 15min, seed={seed})"
    return df, dataset_source


def prepare_supervised_features(
    df: pd.DataFrame,
    target: str,
    horizon_minutes: int,
) -> Tuple[pd.DataFrame, pd.Series, pd.Series]:
    """Create causal lag features and future horizon targets without data leakage."""
    horizon_steps = max(1, horizon_minutes // 15)
    work = df.copy()

    # Handle missing values deterministically (forward-fill then median)
    work = work.ffill().bfill()

    work["hour_sin"] = np.sin(2 * np.pi * work["hour"] / 24.0)
    work["hour_cos"] = np.cos(2 * np.pi * work["hour"] / 24.0)
    work["energy_lag_1"] = work["energy_kwh"].shift(1)
    work["energy_lag_4"] = work["energy_kwh"].shift(4)
    work["temp_lag_1"] = work["avg_indoor_temp_c"].shift(1)
    work["energy_roll_mean_4"] = work["energy_kwh"].rolling(4).mean()

    target_col = "energy_kwh" if target == "energy_kwh" else "avg_indoor_temp_c"
    work["y_future"] = work[target_col].shift(-horizon_steps)
    work["y_time"] = work["sim_time_iso"].shift(-horizon_steps)

    work = work.dropna(subset=FEATURE_COLS + ["y_future"]).reset_index(drop=True)
    return work[FEATURE_COLS], work["y_future"], work["y_time"]


def compute_metrics(y_true: np.ndarray, y_pred: np.ndarray) -> Dict[str, float]:
    """Compute MAE, RMSE, MAPE, and R2 on held-out test observations."""
    mae = float(mean_absolute_error(y_true, y_pred))
    rmse = float(np.sqrt(mean_squared_error(y_true, y_pred)))
    denom = np.where(np.abs(y_true) < 1e-3, 1.0, np.abs(y_true))
    mape = float(np.mean(np.abs((y_true - y_pred) / denom)) * 100.0)
    r2 = float(r2_score(y_true, y_pred))
    return {
        "mae": round(mae, 4),
        "rmse": round(rmse, 4),
        "mape": round(mape, 2),
        "r2": round(r2, 4),
    }


def _train_lstm(
    x_train: np.ndarray,
    y_train: np.ndarray,
    x_val: np.ndarray,
    y_val: np.ndarray,
    seed: int,
    seq_len: int = 8,
    epochs: int = 18,
) -> Tuple[LSTMRegressor, StandardScaler, StandardScaler]:
    """Train PyTorch LSTM over sliding causal sequences."""
    torch.manual_seed(seed)
    np.random.seed(seed)

    x_scaler = StandardScaler().fit(x_train)
    y_scaler = StandardScaler().fit(y_train.reshape(-1, 1))

    def make_seq(x_arr: np.ndarray, y_arr: np.ndarray):
        xs = x_scaler.transform(x_arr)
        ys = y_scaler.transform(y_arr.reshape(-1, 1)).ravel()
        seqs, targets = [], []
        for i in range(seq_len, len(xs)):
            seqs.append(xs[i - seq_len : i])
            targets.append(ys[i])
        return torch.tensor(np.array(seqs), dtype=torch.float32), torch.tensor(np.array(targets), dtype=torch.float32)

    tx, ty = make_seq(x_train, y_train)
    vx, vy = make_seq(x_val, y_val)

    model = LSTMRegressor(input_dim=x_train.shape[1], hidden_dim=32)
    opt = torch.optim.Adam(model.parameters(), lr=0.008)
    loss_fn = nn.MSELoss()

    best_val = float("inf")
    best_state = None
    for _ in range(epochs):
        model.train()
        opt.zero_grad()
        pred = model(tx)
        loss = loss_fn(pred, ty)
        loss.backward()
        opt.step()

        if len(vx) > 0:
            model.eval()
            with torch.no_grad():
                vloss = float(loss_fn(model(vx), vy).item())
            if vloss < best_val:
                best_val = vloss
                best_state = {k: v.clone() for k, v in model.state_dict().items()}

    if best_state is not None:
        model.load_state_dict(best_state)
    model.eval()
    return model, x_scaler, y_scaler


def train_and_evaluate_models(
    building_config: Dict[str, Any],
    target: str = "energy_kwh",
    horizon_minutes: int = 60,
    model_types: Optional[List[str]] = None,
    days: int = 30,
    seed: int = 42,
) -> List[Dict[str, Any]]:
    """Train requested candidate models with strict 70/15/15 temporal split and persist artifacts."""
    settings = get_settings()
    model_dir = settings.ARTIFACTS_DIR / "models"
    model_dir.mkdir(parents=True, exist_ok=True)

    if model_types is None:
        model_types = ["linear_regression", "random_forest", "xgboost"]

    df, dataset_source = generate_benchmark_timeseries(building_config, days=days, seed=seed)
    X, y, y_time = prepare_supervised_features(df, target=target, horizon_minutes=horizon_minutes)

    n = len(X)
    train_end = int(n * 0.70)
    val_end = int(n * 0.85)

    X_train, y_train = X.iloc[:train_end].values, y.iloc[:train_end].values
    X_val, y_val = X.iloc[train_end:val_end].values, y.iloc[train_end:val_end].values
    X_test, y_test = X.iloc[val_end:].values, y.iloc[val_end:].values
    test_times = y_time.iloc[val_end:].tolist()

    results: List[Dict[str, Any]] = []
    building_code = building_config["code"]

    for mtype in model_types:
        artifact_path = model_dir / f"{building_code}_{target}_{horizon_minutes}m_{mtype}_s{seed}.pkl"
        y_std: Optional[np.ndarray] = None

        if mtype == "linear_regression":
            scaler = StandardScaler().fit(X_train)
            est = Ridge(alpha=1.0)
            est.fit(scaler.transform(X_train), y_train)
            y_pred = est.predict(scaler.transform(X_test))
            payload = {"kind": "sklearn_scaled", "scaler": scaler, "model": est, "X_train": X_train, "X_test": X_test}
            with open(artifact_path, "wb") as f:
                pickle.dump(payload, f)

        elif mtype == "random_forest":
            est = RandomForestRegressor(n_estimators=80, max_depth=10, random_state=seed, n_jobs=-1)
            est.fit(X_train, y_train)
            tree_preds = np.array([tree.predict(X_test) for tree in est.estimators_])
            y_pred = tree_preds.mean(axis=0)
            y_std = tree_preds.std(axis=0)
            payload = {"kind": "tree", "model": est, "X_train": X_train, "X_test": X_test}
            with open(artifact_path, "wb") as f:
                pickle.dump(payload, f)

        elif mtype == "xgboost":
            est = XGBRegressor(
                n_estimators=120,
                max_depth=5,
                learning_rate=0.06,
                subsample=0.85,
                colsample_bytree=0.85,
                random_state=seed,
                n_jobs=2,
            )
            est.fit(X_train, y_train, eval_set=[(X_val, y_val)], verbose=False)
            y_pred = est.predict(X_test)
            payload = {"kind": "tree", "model": est, "X_train": X_train, "X_test": X_test}
            with open(artifact_path, "wb") as f:
                pickle.dump(payload, f)

        elif mtype == "lstm":
            seq_len = 8
            lstm_model, x_scaler, y_scaler = _train_lstm(X_train, y_train, X_val, y_val, seed=seed, seq_len=seq_len)
            xs_test = x_scaler.transform(X_test)
            seqs = np.array([xs_test[i - seq_len : i] for i in range(seq_len, len(xs_test))])
            with torch.no_grad():
                scaled_pred = lstm_model(torch.tensor(seqs, dtype=torch.float32)).numpy()
            y_pred_seq = y_scaler.inverse_transform(scaled_pred.reshape(-1, 1)).ravel()
            # Align test array to sequence output
            y_test_eval = y_test[seq_len:]
            y_pred = y_pred_seq
            test_times_eval = test_times[seq_len:]

            pt_path = model_dir / f"{building_code}_{target}_{horizon_minutes}m_lstm_s{seed}.pt"
            torch.save({"state_dict": lstm_model.state_dict(), "x_scaler": x_scaler, "y_scaler": y_scaler, "seq_len": seq_len}, pt_path)
            artifact_path = pt_path
            metrics = compute_metrics(y_test_eval, y_pred)
            preview = [
                {"time": str(t), "actual": round(float(a), 3), "predicted": round(float(p), 3)}
                for t, a, p in list(zip(test_times_eval, y_test_eval, y_pred))[-48:]
            ]
            results.append({
                "building_code": building_code,
                "target": target,
                "horizon_minutes": horizon_minutes,
                "model_type": mtype,
                "dataset_source": dataset_source,
                "seed": seed,
                "train_samples": len(X_train),
                "val_samples": len(X_val),
                "test_samples": len(y_test_eval),
                "metrics": metrics,
                "feature_names": FEATURE_COLS,
                "artifact_path": str(artifact_path),
                "test_preview": preview,
            })
            continue
        else:
            continue

        metrics = compute_metrics(y_test, y_pred)
        preview = []
        for idx, (t, a, p) in enumerate(list(zip(test_times, y_test, y_pred))[-48:]):
            row = {"time": str(t), "actual": round(float(a), 3), "predicted": round(float(p), 3)}
            if y_std is not None:
                std_val = float(y_std[-48:][idx])
                row["lower_ci"] = round(float(p) - 1.96 * std_val, 3)
                row["upper_ci"] = round(float(p) + 1.96 * std_val, 3)
            preview.append(row)

        # Save preview alongside model metadata
        meta_path = Path(str(artifact_path) + ".preview.json")
        meta_path.write_text(json.dumps(preview), encoding="utf-8")

        results.append({
            "building_code": building_code,
            "target": target,
            "horizon_minutes": horizon_minutes,
            "model_type": mtype,
            "dataset_source": dataset_source,
            "seed": seed,
            "train_samples": len(X_train),
            "val_samples": len(X_val),
            "test_samples": len(X_test),
            "metrics": metrics,
            "feature_names": FEATURE_COLS,
            "artifact_path": str(artifact_path),
            "test_preview": preview,
        })

    logger.info("Trained %d models for %s (%s, %dm)", len(results), building_code, target, horizon_minutes)
    return results


def forecast_from_artifact(
    artifact_path: str,
    recent_history: List[Dict[str, Any]],
) -> Dict[str, Any]:
    """Generate multi-step forecast + uncertainty from a persisted trained model."""
    p = Path(artifact_path)
    if not p.exists():
        raise FileNotFoundError(f"Model artifact not found: {artifact_path}")

    if len(recent_history) < 6:
        raise ValueError("Need at least 6 recent telemetry points to compute lag features.")

    df = pd.DataFrame(recent_history)
    df["hour"] = df["sim_time_iso"].apply(lambda s: int(s[11:13]) + int(s[14:16]) / 60.0)
    df["is_weekend"] = 0.0
    df["avg_setpoint_c"] = df.get("avg_setpoint_c", pd.Series([22.0] * len(df)))
    df["hour_sin"] = np.sin(2 * np.pi * df["hour"] / 24.0)
    df["hour_cos"] = np.cos(2 * np.pi * df["hour"] / 24.0)
    df["energy_lag_1"] = df["energy_kwh"].shift(1)
    df["energy_lag_4"] = df["energy_kwh"].shift(4)
    df["temp_lag_1"] = df["avg_indoor_temp_c"].shift(1)
    df["energy_roll_mean_4"] = df["energy_kwh"].rolling(4).mean()
    df = df.ffill().bfill()

    latest_x = df[FEATURE_COLS].iloc[-1:].values

    if p.suffix == ".pt":
        ckpt = torch.load(p, map_location="cpu", weights_only=False)
        seq_len = ckpt["seq_len"]
        if len(df) < seq_len:
            pad = pd.concat([df.iloc[:1]] * (seq_len - len(df)) + [df], ignore_index=True)
        else:
            pad = df.iloc[-seq_len:]
        xs = ckpt["x_scaler"].transform(pad[FEATURE_COLS].values)
        model = LSTMRegressor(input_dim=len(FEATURE_COLS), hidden_dim=32)
        model.load_state_dict(ckpt["state_dict"])
        model.eval()
        with torch.no_grad():
            pred_s = model(torch.tensor(xs[None, :, :], dtype=torch.float32)).numpy()
        val = float(ckpt["y_scaler"].inverse_transform(pred_s.reshape(-1, 1))[0, 0])
        return {"predicted_value": round(val, 3), "lower_ci": None, "upper_ci": None, "uncertainty_supported": False}

    with open(p, "rb") as f:
        payload = pickle.load(f)

    if payload["kind"] == "sklearn_scaled":
        val = float(payload["model"].predict(payload["scaler"].transform(latest_x))[0])
        return {"predicted_value": round(val, 3), "lower_ci": None, "upper_ci": None, "uncertainty_supported": False}

    model = payload["model"]
    val = float(model.predict(latest_x)[0])
    if isinstance(model, RandomForestRegressor):
        tree_vals = np.array([t.predict(latest_x)[0] for t in model.estimators_])
        std = float(tree_vals.std())
        return {
            "predicted_value": round(val, 3),
            "lower_ci": round(val - 1.96 * std, 3),
            "upper_ci": round(val + 1.96 * std, 3),
            "uncertainty_supported": True,
        }
    return {"predicted_value": round(val, 3), "lower_ci": None, "upper_ci": None, "uncertainty_supported": False}
