"""Confidence-aware decision gating using forecast prediction intervals."""

from typing import Any, Dict, Optional, Tuple

from app.simulation.base import HVACAction

Interval = Tuple[Optional[float], Optional[float]]


def interval_confidence(predicted: float, interval: Interval) -> Dict[str, Any]:
    """Classify a prediction interval into a usable confidence state."""
    low, high = interval
    if low is None or high is None or not predicted:
        return {"level": "unknown", "relative_width": None, "gate_active": False}

    width = max(0.0, float(high) - float(low))
    relative = width / max(1e-6, abs(float(predicted)))
    if relative <= 0.20:
        level = "high"
    elif relative <= 0.50:
        level = "moderate"
    else:
        level = "low"
    return {
        "level": level,
        "relative_width": round(relative, 4),
        "gate_active": level == "low",
    }


def apply_forecast_confidence(
    decisions: Dict[str, Any],
    predicted_energy_kwh: float,
    energy_interval: Interval,
    comfort_band: Tuple[float, float],
    fallback_setpoint_c: Optional[float] = None,
) -> Dict[str, Any]:
    """Pull aggressive setpoints toward comfort centre when energy forecasts are uncertain.

    The gate is intentionally conservative: it never violates the configured
    comfort band, and it records the uncertainty state in each explanation so
    the UI/report can audit why an action was softened.
    """
    info = interval_confidence(predicted_energy_kwh, energy_interval)
    comfort_min, comfort_max = comfort_band
    centre = fallback_setpoint_c if fallback_setpoint_c is not None else (comfort_min + comfort_max) / 2.0
    centre = min(max(centre, comfort_min), comfort_max)

    for decision in decisions.values():
        explanation = decision.explanation.setdefault("forecast_confidence", {})
        explanation.update(info)
        explanation["interval_kwh"] = [energy_interval[0], energy_interval[1]]
        if not info["gate_active"]:
            explanation["decision_note"] = "Forecast confidence sufficient; original action retained."
            continue

        action: HVACAction = decision.action
        adjusted = round(float(action.setpoint_c) * 0.6 + centre * 0.4, 2)
        adjusted = min(max(adjusted, comfort_min), comfort_max)
        action.setpoint_c = adjusted
        explanation["decision_note"] = (
            f"Low forecast confidence (relative interval width {info['relative_width']}); "
            f"setpoint softened toward {centre:.1f}°C comfort centre."
        )
    return decisions


__all__ = ["apply_forecast_confidence", "interval_confidence"]
