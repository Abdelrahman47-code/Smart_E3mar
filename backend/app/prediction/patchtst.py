"""PatchTST deep-sequence benchmark for BDG2 hourly forecasting.

Implements the core PatchTST idea (Nie et al., 2023): non-overlapping/strided
patches of each channel, a shared Transformer encoder across channels, and a
linear forecast head. Channel-independent weight sharing keeps the parameter
count modest on the 23-channel BDG2 panel.
"""

from pathlib import Path
import json
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np
import pandas as pd
import torch
import torch.nn as nn
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.preprocessing import StandardScaler
from torch.utils.data import DataLoader, TensorDataset
from xgboost import XGBRegressor

from app.core.config import get_settings
from app.core.logging import logger
from app.prediction.bdg2 import (
    BDG2_FEATURES,
    assign_temporal_split,
    load_bdg2_panel,
    make_supervised,
)

PATCHTST_CITATION = (
    "PatchTST: A Time Series is Worth 64 Words: Long-Term Forecasting with "
    "Transformers (Nie et al., ICLR 2023)."
)


class PatchTST(nn.Module):
    """Shared-weight patch Transformer for multivariate hourly forecasting."""

    def __init__(
        self,
        seq_len: int,
        n_channels: int,
        patch_len: int = 24,
        stride: int = 24,
        d_model: int = 64,
        n_heads: int = 4,
        n_layers: int = 2,
        dropout: float = 0.1,
    ) -> None:
        super().__init__()
        if (seq_len - patch_len) % stride != 0:
            raise ValueError("seq_len, patch_len and stride must satisfy (seq_len - patch_len) % stride == 0")
        self.seq_len = seq_len
        self.patch_len = patch_len
        self.stride = stride
        self.n_patches = (seq_len - patch_len) // stride + 1
        self.n_channels = n_channels

        self.patch_embed = nn.Linear(patch_len, d_model)
        self.pos_encoding = nn.Parameter(torch.randn(1, self.n_patches, d_model))
        encoder_layer = nn.TransformerEncoderLayer(
            d_model=d_model,
            nhead=n_heads,
            dim_feedforward=d_model * 2,
            dropout=dropout,
            batch_first=True,
            norm_first=True,
        )
        self.encoder = nn.TransformerEncoder(
            encoder_layer, num_layers=n_layers, enable_nested_tensor=False
        )
        flat_dim = n_channels * self.n_patches * d_model
        self.head = nn.Linear(flat_dim, 1)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        # x: (batch, seq_len, channels)
        patches = x.unfold(dimension=1, size=self.patch_len, step=self.stride)
        patches = patches.permute(0, 2, 1, 3)  # (batch, channels, patches, patch_len)
        batch, channels, n_patches, _ = patches.shape
        flat = patches.reshape(batch * channels, n_patches, self.patch_len)
        embedded = self.patch_embed(flat) + self.pos_encoding
        encoded = self.encoder(embedded)
        encoded = encoded.reshape(batch, channels, n_patches, -1)
        return self.head(encoded.reshape(batch, -1)).squeeze(-1)


def _sample_end_indices(df: pd.DataFrame, seq_len: int, max_windows: int, seed: int) -> np.ndarray:
    """Sample window end positions proportionally across buildings."""
    rng = np.random.default_rng(seed)
    groups = [(bid, group.index.to_numpy()) for bid, group in df.groupby("building_id", sort=True)]
    weights = np.array([max(0, len(idx) - seq_len + 1) for _, idx in groups], dtype=float)
    if weights.sum() <= 0:
        raise ValueError("No building has enough hours for the requested PatchTST sequence length.")
    n = min(max_windows, int(weights.sum()))
    chosen_groups = rng.choice(len(groups), size=n, p=weights / weights.sum())
    ends: List[int] = []
    for gi in chosen_groups:
        idx = groups[gi][1]
        low = seq_len - 1
        high = len(idx) - 1
        ends.append(int(idx[int(rng.integers(low, high + 1))]))
    return np.array(sorted(ends), dtype=int)


def _build_windows(
    df: pd.DataFrame,
    end_indices: np.ndarray,
    seq_len: int,
    feature_cols: Sequence[str],
) -> Tuple[np.ndarray, np.ndarray]:
    values = df[list(feature_cols)].to_numpy(dtype=float)
    targets = df["y_future"].to_numpy(dtype=float)
    windows = np.stack([values[end - seq_len + 1 : end + 1] for end in end_indices])
    return windows, targets[end_indices]


def _metrics(y_true: np.ndarray, y_pred: np.ndarray) -> Dict[str, float]:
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


def _normalize_input(x_scaled: np.ndarray) -> np.ndarray:
    """Per-window channel normalization for the Transformer input."""
    mean = x_scaled.mean(axis=1, keepdims=True)
    std = x_scaled.std(axis=1, keepdims=True) + 1e-5
    return (x_scaled - mean) / std


def _target_scale(x_raw: np.ndarray, target_channel: int) -> Tuple[np.ndarray, np.ndarray]:
    """Scale target relative to the observed current-energy channel of each window."""
    values = x_raw[:, :, target_channel]
    # A 1 kWh floor avoids exploding normalized targets for near-constant meters.
    return values.mean(axis=1), np.maximum(values.std(axis=1), 1.0)


def _train_patchtst(
    x_train: np.ndarray,
    y_train: np.ndarray,
    x_val: np.ndarray,
    y_val: np.ndarray,
    target_channel: int,
    seed: int,
    seq_len: int,
    patch_len: int,
    stride: int,
    epochs: int,
    batch_size: int,
) -> Tuple[PatchTST, StandardScaler]:
    torch.manual_seed(seed)
    np.random.seed(seed)

    x_scaler = StandardScaler().fit(x_train.reshape(-1, x_train.shape[-1]))
    x_tr = x_scaler.transform(x_train.reshape(-1, x_train.shape[-1])).reshape(x_train.shape)
    x_va = x_scaler.transform(x_val.reshape(-1, x_val.shape[-1])).reshape(x_val.shape)
    x_tr = _normalize_input(x_tr)
    x_va = _normalize_input(x_va)
    tr_mean, tr_std = _target_scale(x_train, target_channel)
    va_mean, va_std = _target_scale(x_val, target_channel)
    y_tr = (y_train - tr_mean) / tr_std
    y_va = (y_val - va_mean) / va_std

    loader = DataLoader(
        TensorDataset(torch.tensor(x_tr, dtype=torch.float32), torch.tensor(y_tr, dtype=torch.float32)),
        batch_size=batch_size,
        shuffle=True,
    )
    model = PatchTST(
        seq_len=seq_len,
        n_channels=x_train.shape[-1],
        patch_len=patch_len,
        stride=stride,
    )
    optimizer = torch.optim.AdamW(model.parameters(), lr=1e-3, weight_decay=1e-4)
    loss_fn = nn.MSELoss()

    best_state: Optional[Dict[str, torch.Tensor]] = None
    best_val = float("inf")
    for _ in range(epochs):
        model.train()
        for bx, by in loader:
            optimizer.zero_grad()
            loss = loss_fn(model(bx), by)
            loss.backward()
            optimizer.step()
        model.eval()
        with torch.no_grad():
            val_pred = model(torch.tensor(x_va, dtype=torch.float32))
            val_loss = float(loss_fn(val_pred, torch.tensor(y_va, dtype=torch.float32)))
        if val_loss < best_val:
            best_val = val_loss
            best_state = {k: v.clone() for k, v in model.state_dict().items()}

    if best_state is not None:
        model.load_state_dict(best_state)
    model.eval()
    return model, x_scaler


def _neural_attribution(
    model: PatchTST,
    x_scaler: StandardScaler,
    x_raw: np.ndarray,
    feature_names: Sequence[str],
    max_samples: int = 256,
) -> Dict[str, Any]:
    """Input × Gradient attribution aggregated across time patches for PatchTST."""
    x_sub = x_raw[: min(max_samples, len(x_raw))]
    scaled = x_scaler.transform(x_sub.reshape(-1, x_sub.shape[-1])).reshape(x_sub.shape)
    normalized = _normalize_input(scaled)
    t_in = torch.tensor(normalized, dtype=torch.float32, requires_grad=True)
    model.eval()
    out = model(t_in)
    out.sum().backward()
    attr = (t_in.grad * t_in).abs().detach().numpy()  # (n, seq_len, channels)
    channel_imp = attr.mean(axis=(0, 1))
    ranked = sorted(
        ((f, round(float(v), 6)) for f, v in zip(feature_names, channel_imp)),
        key=lambda kv: kv[1],
        reverse=True,
    )
    return {
        "method": "Input×Gradient (channel-averaged across lookback window)",
        "samples": int(len(x_sub)),
        "feature_importance": dict(ranked),
        "top_features": [f for f, _ in ranked[:10]],
    }


def _predict_patchtst(
    model: PatchTST,
    x_scaler: StandardScaler,
    x_raw: np.ndarray,
    target_channel: int,
    batch_size: int = 256,
) -> np.ndarray:
    scaled = x_scaler.transform(x_raw.reshape(-1, x_raw.shape[-1])).reshape(x_raw.shape)
    normalized = _normalize_input(scaled)
    target_mean, target_std = _target_scale(x_raw, target_channel)

    preds: List[np.ndarray] = []
    model.eval()
    with torch.no_grad():
        for start in range(0, len(normalized), batch_size):
            batch = torch.tensor(normalized[start : start + batch_size], dtype=torch.float32)
            preds.append(model(batch).numpy())
    return np.concatenate(preds) * target_std + target_mean


def evaluate_bdg2_patchtst(
    horizon_hours: int = 1,
    seq_len: int = 168,
    patch_len: int = 24,
    stride: int = 24,
    max_train_windows: int = 8_000,
    max_val_windows: int = 1_500,
    max_test_windows: int = 3_000,
    epochs: int = 6,
    batch_size: int = 128,
    seed: int = 42,
) -> Dict[str, Any]:
    """EXP-12: PatchTST versus tabular baselines on identical sampled windows."""
    panel, meta = load_bdg2_panel()
    supervised = make_supervised(panel, horizon_hours=horizon_hours)
    split = assign_temporal_split(supervised)
    train_df = split[split["split"] == "train"].sort_values(["building_id", "timestamp"]).reset_index(drop=True)
    val_df = split[split["split"] == "val"].sort_values(["building_id", "timestamp"]).reset_index(drop=True)
    test_df = split[split["split"] == "test"].sort_values(["building_id", "timestamp"]).reset_index(drop=True)

    train_end = _sample_end_indices(train_df, seq_len, max_train_windows, seed)
    val_end = _sample_end_indices(val_df, seq_len, max_val_windows, seed + 1)
    test_end = _sample_end_indices(test_df, seq_len, max_test_windows, seed + 2)
    x_train, y_train = _build_windows(train_df, train_end, seq_len, BDG2_FEATURES)
    x_val, y_val = _build_windows(val_df, val_end, seq_len, BDG2_FEATURES)
    x_test, y_test = _build_windows(test_df, test_end, seq_len, BDG2_FEATURES)

    target_channel = BDG2_FEATURES.index("energy_kwh")
    model, x_scaler = _train_patchtst(
        x_train,
        y_train,
        x_val,
        y_val,
        target_channel,
        seed,
        seq_len,
        patch_len,
        stride,
        epochs,
        batch_size,
    )
    patch_pred = _predict_patchtst(model, x_scaler, x_test, target_channel, batch_size)
    neural_attr = _neural_attribution(model, x_scaler, x_test, BDG2_FEATURES)

    # Baselines on the same end-row targets for an apples-to-apples comparison.
    seasonal_pred = test_df.iloc[test_end]["energy_lag_24h"].to_numpy(dtype=float)
    ridge_x_train = train_df[BDG2_FEATURES].to_numpy(dtype=float)
    ridge_y_train = train_df["y_future"].to_numpy(dtype=float)
    ridge_x_test = test_df.iloc[test_end][BDG2_FEATURES].to_numpy(dtype=float)
    ridge_scaler = StandardScaler().fit(ridge_x_train)
    ridge = Ridge(alpha=1.0).fit(ridge_scaler.transform(ridge_x_train), ridge_y_train)
    ridge_pred = ridge.predict(ridge_scaler.transform(ridge_x_test))

    xgb = XGBRegressor(
        n_estimators=140,
        max_depth=5,
        learning_rate=0.06,
        subsample=0.85,
        colsample_bytree=0.85,
        random_state=seed,
        n_jobs=2,
        tree_method="hist",
    ).fit(ridge_x_train, ridge_y_train)
    xgb_pred = xgb.predict(ridge_x_test)

    rows: List[Dict[str, Any]] = []
    for name, pred in (
        ("seasonal_naive", seasonal_pred),
        ("ridge", ridge_pred),
        ("xgboost", xgb_pred),
        ("patchtst", patch_pred),
    ):
        rows.append(
            {
                "model": name,
                "dataset": "BDG2",
                "horizon_hours": horizon_hours,
                "protocol": "sampled_hourly_windows",
                "seq_len_hours": seq_len,
                "patch_len_hours": patch_len,
                "train_windows": int(len(x_train)),
                "test_windows": int(len(x_test)),
                **_metrics(y_test, pred),
            }
        )

    best = min(rows, key=lambda r: r["rmse"])
    artifacts = Path(get_settings().ARTIFACTS_DIR) / "bdg2"
    artifacts.mkdir(parents=True, exist_ok=True)
    ckpt_path = artifacts / f"patchtst_h{horizon_hours}_s{seed}.pt"
    torch.save(
        {
            "state_dict": model.state_dict(),
            "x_scaler": x_scaler,
            "config": {
                "seq_len": seq_len,
                "n_channels": len(BDG2_FEATURES),
                "patch_len": patch_len,
                "stride": stride,
                "feature_names": BDG2_FEATURES,
            },
        },
        ckpt_path,
    )

    result: Dict[str, Any] = {
        "experiment_code": "EXP-12",
        "name": "BDG2 PatchTST Deep-Sequence Benchmark",
        "method_citation": PATCHTST_CITATION,
        "dataset_source": meta["citation"],
        "doi": meta["doi"],
        "horizon_hours": horizon_hours,
        "seed": seed,
        "rows": rows,
        "neural_attribution": neural_attr,
        "chart_metric": "rmse",
        "x_key": "model",
        "summary": (
            f"On {len(x_test):,} matched hourly BDG2 windows ({seq_len}h lookback), best RMSE was "
            f"{best['model']} at {best['rmse']} (R²={best['r2']}). PatchTST uses shared patch-Transformer "
            f"encoders across {len(BDG2_FEATURES)} causal channels."
        ),
        "artifact_path": str(ckpt_path),
    }
    (artifacts / f"patchtst_benchmark_h{horizon_hours}_s{seed}.json").write_text(
        json.dumps(result, indent=2), encoding="utf-8"
    )
    logger.info("BDG2 PatchTST benchmark complete: best=%s rmse=%s", best["model"], best["rmse"])
    return result
