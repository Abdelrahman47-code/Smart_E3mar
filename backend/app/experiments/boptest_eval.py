"""Closed-loop controller validation against an external BOPTEST service.

Returns a structured 'skipped' result when the BOPTEST REST server is not
reachable, so the experiment can be registered without fabricating results.
"""

import time
from typing import Any, Dict, List

import numpy as np

from app.core.config import get_settings
from app.optimization.controllers import get_controller
from app.simulation.boptest import BOPTESTAdapter


def evaluate_boptest_closed_loop(
    building_config: Dict[str, Any],
    steps: int = 48,
    seed: int = 42,
) -> Dict[str, Any]:
    """EXP-16: compare RBC/MPC/RL on the validated BOPTEST physics engine."""
    settings = get_settings()
    adapter = BOPTESTAdapter(settings.BOPTEST_URL, settings.BOPTEST_TESTCASE)
    meta = {
        "experiment_code": "EXP-16",
        "name": "BOPTEST Closed-Loop Control Validation",
        "simulator": "boptest",
        "testcase": settings.BOPTEST_TESTCASE,
        "url": settings.BOPTEST_URL,
        "steps": steps,
        "seed": seed,
        "chart_metric": "total_energy_kwh",
        "x_key": "controller",
    }
    if not adapter.check_health():
        return {
            **meta,
            "status": "skipped",
            "rows": [],
            "summary": (
                "BOPTEST service is not reachable; no closed-loop results are claimed. "
                "Start a BOPTEST REST server and set BOPTEST_URL/BOPTEST_TESTCASE, then rerun."
            ),
            "limitation": "BOPTEST is an external local service, not a static downloaded dataset.",
        }

    dt_hours = 900 / 3600.0
    rows: List[Dict[str, Any]] = []
    try:
        for controller_type in ("rule_based", "mpc", "rl_ppo"):
            controller = get_controller(controller_type)
            state = adapter.reset(
                building_config=building_config, scenario="normal_weather", seed=seed
            )
            total_kwh = 0.0
            total_cost = 0.0
            peak_kw = 0.0
            violation_hours = 0.0
            degree_hours = 0.0
            decision_ms: List[float] = []
            setpoints: List[float] = []

            for _ in range(steps):
                t0 = time.perf_counter()
                decisions = controller.decide(state, building_config)
                decision_ms.append((time.perf_counter() - t0) * 1000.0)
                actions = {code: dec.action for code, dec in decisions.items()}
                setpoints.append(
                    sum(a.setpoint_c for a in actions.values()) / max(1, len(actions))
                )
                state = adapter.step(actions=actions, dt_seconds=900)
                total_kwh += state.total_energy_kwh
                total_cost += state.total_energy_kwh * state.electricity_price_per_kwh
                peak_kw = max(peak_kw, state.total_energy_kwh / dt_hours)
                # BOPTEST testcases used here are single-zone emulators: measure comfort on
                # the actual zone air temperature instead of multiplying across 24 UI zones.
                tz = state.avg_indoor_temp_c
                if tz < settings.COMFORT_MIN_C:
                    violation_hours += dt_hours
                    degree_hours += (settings.COMFORT_MIN_C - tz) * dt_hours
                elif tz > settings.COMFORT_MAX_C:
                    violation_hours += dt_hours
                    degree_hours += (tz - settings.COMFORT_MAX_C) * dt_hours

            rows.append(
                {
                    "controller": controller_type,
                    "data_source_label": state.data_source_label,
                    "steps": steps,
                    "total_energy_kwh": round(total_kwh, 3),
                    "peak_demand_kw": round(peak_kw, 3),
                    "electricity_cost_usd": round(total_cost, 3),
                    "total_carbon_kg": round(total_kwh * settings.GRID_CARBON_KG_PER_KWH, 4),
                    "comfort_violation_hours": round(violation_hours, 3),
                    "degree_hours_outside_band": round(degree_hours, 3),
                    "avg_decision_ms": round(
                        sum(decision_ms) / max(1, len(decision_ms)), 3
                    ),
                    "setpoint_slew_std": round(
                        float(np.std(np.diff(setpoints))) if len(setpoints) > 1 else 0.0,
                        4,
                    ),
                }
            )
    finally:
        adapter.close()

    baseline = rows[0]["total_energy_kwh"]
    for row in rows:
        row["energy_savings_pct"] = round(
            ((baseline - row["total_energy_kwh"]) / max(1e-6, baseline)) * 100.0, 2
        )
    best = min(rows, key=lambda r: r["total_energy_kwh"])
    return {
        **meta,
        "status": "completed",
        "rows": rows,
        "summary": (
            f"On BOPTEST testcase {settings.BOPTEST_TESTCASE} over {steps} 15-minute steps, "
            f"{best['controller']} used the least energy ({best['total_energy_kwh']} kWh)."
        ),
        "limitation": (
            "BOPTEST actuation currently maps the mean requested setpoint to one override input; "
            "zone-level actuators are not independently controlled."
        ),
    }
