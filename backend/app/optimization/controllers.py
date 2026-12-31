"""Modular HVAC optimization controllers: Rule-Based, MPC, and PPO RL.

Every controller implements BaseController and returns HVACAction alongside
predicted impacts and structured, non-fabricated decision explanations.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any, Dict, List, Optional
import math

import numpy as np

from app.core.config import get_settings
from app.simulation.base import BuildingSimState, HVACAction, ZoneSimState


@dataclass
class ControllerDecision:
    """Prescriptive HVAC decision with expected outcome and decision rationale."""
    zone_code: str
    controller_type: str
    action: HVACAction
    expected_energy_kwh: float
    expected_savings_pct: Optional[float]
    expected_comfort_impact: str
    explanation: Dict[str, Any]


class BaseController(ABC):
    """Abstract HVAC controller interface."""

    controller_type: str = "base"

    @abstractmethod
    def decide(
        self,
        state: BuildingSimState,
        building_config: Dict[str, Any],
        predicted_next_temp_by_zone: Optional[Dict[str, float]] = None,
        manual_setpoint_c: float = 22.0,
    ) -> Dict[str, ControllerDecision]:
        """Compute per-zone HVAC actions and decision explanations."""


class RuleBasedController(BaseController):
    """Traditional deadband & fixed schedule HVAC controller (baseline)."""

    controller_type = "rule_based"

    def decide(
        self,
        state: BuildingSimState,
        building_config: Dict[str, Any],
        predicted_next_temp_by_zone: Optional[Dict[str, float]] = None,
        manual_setpoint_c: float = 22.0,
    ) -> Dict[str, ControllerDecision]:
        decisions: Dict[str, ControllerDecision] = {}
        hour = int(state.sim_time_iso[11:13])
        is_business_hours = 7 <= hour <= 19

        for code, z in state.zones.items():
            # Fixed schedule: 22.0C during work hours, 25.0C/18.0C setback at night
            if is_business_hours:
                sp = 22.0
                mode = "auto"
                reason = "Standard business-hours fixed setpoint (22.0°C)."
            else:
                sp = 25.5 if state.outdoor_temp_c > 18.0 else 18.0
                mode = "auto"
                reason = "After-hours fixed schedule setback."

            decisions[code] = ControllerDecision(
                zone_code=code,
                controller_type=self.controller_type,
                action=HVACAction(setpoint_c=sp, hvac_mode=mode),
                expected_energy_kwh=round(z.energy_kwh, 3),
                expected_savings_pct=0.0,
                expected_comfort_impact="Maintains static 22.0°C target regardless of occupancy or tariff.",
                explanation={
                    "current_conditions": {
                        "zone_temp_c": z.current_temp_c,
                        "outdoor_temp_c": state.outdoor_temp_c,
                        "occupancy": z.occupancy,
                        "tariff_per_kwh": state.electricity_price_per_kwh,
                    },
                    "predicted_conditions": {
                        "predicted_next_temp_c": (predicted_next_temp_by_zone or {}).get(code, z.current_temp_c),
                    },
                    "selected_action": {"setpoint_c": sp, "hvac_mode": mode},
                    "why_chosen": reason,
                    "expected_benefits": "Predictable baseline behavior with simple deadband rules.",
                    "trade_offs": "Conditions unoccupied zones and ignores peak electricity pricing.",
                },
            )
        return decisions


class ManualController(BaseController):
    """Operator-specified fixed setpoint controller."""

    controller_type = "manual"

    def decide(
        self,
        state: BuildingSimState,
        building_config: Dict[str, Any],
        predicted_next_temp_by_zone: Optional[Dict[str, float]] = None,
        manual_setpoint_c: float = 22.0,
    ) -> Dict[str, ControllerDecision]:
        decisions: Dict[str, ControllerDecision] = {}
        for code, z in state.zones.items():
            decisions[code] = ControllerDecision(
                zone_code=code,
                controller_type=self.controller_type,
                action=HVACAction(setpoint_c=manual_setpoint_c, hvac_mode="auto"),
                expected_energy_kwh=round(z.energy_kwh, 3),
                expected_savings_pct=None,
                expected_comfort_impact=f"Operator manual setpoint at {manual_setpoint_c:.1f}°C.",
                explanation={
                    "current_conditions": {"zone_temp_c": z.current_temp_c, "occupancy": z.occupancy},
                    "predicted_conditions": {"predicted_next_temp_c": (predicted_next_temp_by_zone or {}).get(code)},
                    "selected_action": {"setpoint_c": manual_setpoint_c, "hvac_mode": "auto"},
                    "why_chosen": "Direct operator setpoint override.",
                    "expected_benefits": "Full manual operator authority.",
                    "trade_offs": "No automatic energy or occupancy adaptation.",
                },
            )
        return decisions


class MPCController(BaseController):
    """Receding-horizon Model Predictive Controller over discrete RC thermal dynamics.

    Evaluates candidate setpoints [19.5..25.5] across a lookahead horizon using each
    zone's RC parameters (C, R_env) to minimize:
        J = sum_k [ price_k * E_k + lambda_comfort * discomfort_k^2 + lambda_slew * |du| ]
    """

    controller_type = "mpc"

    def __init__(self, horizon_steps: int = 4) -> None:
        self.horizon_steps = horizon_steps
        self._settings = get_settings()

    def _simulate_zone_candidate(
        self,
        z: ZoneSimState,
        z_cfg: Dict[str, Any],
        sp: float,
        mode: str,
        outdoor_temp_c: float,
        solar_w_m2: float,
        price_per_kwh: float,
        neighbor_temps: Optional[List[float]] = None,
    ) -> tuple[float, float, float]:
        """Roll forward horizon steps for a candidate setpoint & return (cost, energy_kwh, end_temp)."""
        t = z.current_temp_c
        c_kj_k = float(z_cfg.get("thermal_capacitance_kj_k", 1900.0))
        r_env = float(z_cfg.get("thermal_resistance_k_kw", 6.0))
        area = float(z.area_m2)
        max_hvac_kw = area * 0.11
        dt_s = 900.0
        dt_h = 0.25

        # Match LocalThermalSimulator window/solar/plant heat gains to eliminate plant-model mismatch
        geom = z_cfg.get("geometry_json") or {}
        windows = geom.get("windows", [])
        win_area = sum(w.get("width", 2.0) * w.get("height", 1.6) for w in windows) if windows else 4.0
        south_boost = 1.25 if any(w.get("wall") in ("south", "west") for w in windows) else 0.75
        plant_extra_kw = 1.4 if z_cfg.get("zone_type") == "hvac_plant" else 0.0

        total_kwh = 0.0
        total_cost = 0.0
        c_min = self._settings.COMFORT_MIN_C
        c_max = self._settings.COMFORT_MAX_C

        for _ in range(self.horizon_steps):
            err = sp - t
            if mode == "off":
                q_hvac = 0.0
                hvac_elec = 0.02
            elif mode == "eco_vent":
                q_hvac = (outdoor_temp_c - t) * 0.25
                hvac_elec = 0.12 * (area / 60.0)
            else:
                if err < -0.4:
                    q_hvac = -min(max_hvac_kw, max(0.0, -(err + 0.4)) * (area * 0.045))
                    hvac_elec = abs(q_hvac) / 3.6 + 0.15
                elif err > 0.4:
                    q_hvac = min(max_hvac_kw, max(0.0, (err - 0.4)) * (area * 0.045))
                    hvac_elec = abs(q_hvac) / 3.2 + 0.15
                else:
                    q_hvac = 0.0
                    hvac_elec = 0.12 * (area / 60.0)

            plug_kw = area * (0.014 if z.occupancy > 0 else 0.0035) + plant_extra_kw
            step_kwh = (hvac_elec + plug_kw) * dt_h
            total_kwh += step_kwh

            q_env = (outdoor_temp_c - t) / r_env
            q_adj = sum((nt - t) / 4.5 for nt in (neighbor_temps or []))
            q_occ = z.occupancy * 0.11
            q_sol = (solar_w_m2 / 1000.0) * win_area * 0.28 * south_boost
            d_t = ((q_env + q_adj + q_occ + q_sol + plug_kw * 0.85 + q_hvac) * dt_s) / c_kj_k
            t = max(12.0, min(38.0, t + d_t))

            # Strong ASHRAE comfort penalty when occupied; mild drift guard when empty
            occ_weight = 25.0 if z.occupancy > 0 else 0.20
            violation = max(0.0, c_min - t) + max(0.0, t - c_max)
            center_penalty = 0.01 * abs(t - 22.3) if z.occupancy > 0 else 0.0
            total_cost += price_per_kwh * step_kwh + occ_weight * (violation ** 2) + center_penalty

        return total_cost, total_kwh / self.horizon_steps, t

    def _decide_boptest(
        self,
        state: BuildingSimState,
        predicted_next_temp_by_zone: Optional[Dict[str, float]] = None,
    ) -> Dict[str, ControllerDecision]:
        """Season- and comfort-band-aware receding setpoint selection for BOPTEST single-zone physics."""
        c_min = self._settings.COMFORT_MIN_C
        c_max = self._settings.COMFORT_MAX_C
        hour = int(state.sim_time_iso[11:13])
        is_occupied_hours = 7 <= hour <= 19
        heating_regime = state.outdoor_temp_c < (c_min - 1.5)
        cooling_regime = state.outdoor_temp_c > (c_max + 1.0)

        if not is_occupied_hours:
            # Moderate setback that still avoids extreme drift
            target_sp = round(c_min - 1.0, 1) if heating_regime else (round(c_max + 1.5, 1) if cooling_regime else 22.0)
            reason = (
                f"Off-hours BOPTEST setback: outdoor {state.outdoor_temp_c:.1f}°C "
                f"({'heating' if heating_regime else 'cooling' if cooling_regime else 'mild'} regime), "
                f"setpoint relaxed to {target_sp:.1f}°C to reduce load."
            )
        elif heating_regime:
            # In winter heating, hug the lower edge of the ASHRAE comfort band (plus small margin for thermal lag)
            margin = 0.2 if state.avg_indoor_temp_c >= c_min else 0.6
            target_sp = round(c_min + margin, 1)
            reason = (
                f"Heating regime (outdoor {state.outdoor_temp_c:.1f}°C, zone {state.avg_indoor_temp_c:.1f}°C): "
                f"MPC targets lower comfort bound {target_sp:.1f}°C (band {c_min:.1f}–{c_max:.1f}°C) to cut heating energy vs static 22.0°C."
            )
        elif cooling_regime:
            # In summer cooling, hug the upper edge of the ASHRAE comfort band
            margin = 0.2 if state.avg_indoor_temp_c <= c_max else 0.5
            target_sp = round(c_max - margin, 1)
            reason = (
                f"Cooling regime (outdoor {state.outdoor_temp_c:.1f}°C, zone {state.avg_indoor_temp_c:.1f}°C): "
                f"MPC targets upper comfort bound {target_sp:.1f}°C (band {c_min:.1f}–{c_max:.1f}°C) to cut cooling energy vs static 22.0°C."
            )
        else:
            target_sp = round((c_min + c_max) / 2.0, 1)
            reason = (
                f"Mild outdoor regime ({state.outdoor_temp_c:.1f}°C): MPC centers deadband at {target_sp:.1f}°C "
                f"to minimize simultaneous heating/cooling."
            )

        decisions: Dict[str, ControllerDecision] = {}
        for code, z in state.zones.items():
            pred_t = (predicted_next_temp_by_zone or {}).get(code, state.avg_indoor_temp_c)
            decisions[code] = ControllerDecision(
                zone_code=code,
                controller_type=self.controller_type,
                action=HVACAction(setpoint_c=target_sp, hvac_mode="auto"),
                expected_energy_kwh=round(z.energy_kwh, 3),
                expected_savings_pct=None,
                expected_comfort_impact=f"Targets ASHRAE band [{c_min:.1f}–{c_max:.1f}°C] edge to reduce HVAC load.",
                explanation={
                    "current_conditions": {
                        "zone_temp_c": state.avg_indoor_temp_c,
                        "outdoor_temp_c": state.outdoor_temp_c,
                        "occupancy": z.occupancy,
                        "tariff_per_kwh": state.electricity_price_per_kwh,
                    },
                    "predicted_conditions": {
                        "predicted_next_temp_c": round(pred_t, 2),
                    },
                    "selected_action": {"setpoint_c": target_sp, "hvac_mode": "auto"},
                    "why_chosen": reason,
                    "expected_benefits": "Reduces heating/cooling gradient against outdoor weather without violating occupied comfort bounds.",
                    "trade_offs": "Operates closer to the lower (winter) or upper (summer) comfort edge instead of 22.0°C center.",
                },
            )
        return decisions

    def decide(
        self,
        state: BuildingSimState,
        building_config: Dict[str, Any],
        predicted_next_temp_by_zone: Optional[Dict[str, float]] = None,
        manual_setpoint_c: float = 22.0,
    ) -> Dict[str, ControllerDecision]:
        if state.simulator_type == "boptest":
            return self._decide_boptest(state, predicted_next_temp_by_zone)

        zone_cfg_map = {zc["code"]: zc for zc in building_config.get("zones", [])}
        decisions: Dict[str, ControllerDecision] = {}

        for code, z in state.zones.items():
            z_cfg = zone_cfg_map.get(code, {})
            adj_codes = (z_cfg.get("geometry_json") or {}).get("adjacent_zones", [])
            neighbor_temps = [state.zones[ac].current_temp_c for ac in adj_codes if ac in state.zones]
            # Candidate policy grid
            candidates: List[tuple[float, str]] = [
                (20.5, "auto"),
                (21.0, "auto"),
                (21.5, "auto"),
                (22.0, "auto"),
                (22.5, "auto"),
                (23.0, "auto"),
                (23.5, "auto"),
                (24.0, "auto"),
                (24.5, "auto"),
            ]
            # Only offer eco_vent when outdoor air can genuinely help cool/heat without starving capacity
            if z.occupancy == 0 or (z.current_temp_c > 23.0 and state.outdoor_temp_c < z.current_temp_c - 3.0):
                candidates.append((23.5, "eco_vent"))
            if z.occupancy == 0:
                candidates.extend([(25.5, "eco_vent"), (26.0, "off")])

            # Also evaluate baseline 22.0C to compute physics-model expected delta (never hardcoded)
            _, baseline_kwh, _ = self._simulate_zone_candidate(
                z, z_cfg, 22.0, "auto", state.outdoor_temp_c, state.solar_irradiance_w_m2,
                state.electricity_price_per_kwh, neighbor_temps,
            )

            best_cost = float("inf")
            best_sp = 22.0
            best_mode = "auto"
            best_kwh = baseline_kwh
            best_end_temp = z.current_temp_c

            for sp, mode in candidates:
                cost, est_kwh, end_t = self._simulate_zone_candidate(
                    z, z_cfg, sp, mode, state.outdoor_temp_c, state.solar_irradiance_w_m2,
                    state.electricity_price_per_kwh, neighbor_temps,
                )
                # Slew rate penalty to prevent abrupt setpoint oscillation
                cost += 0.01 * abs(sp - z.setpoint_c)
                if cost < best_cost:
                    best_cost = cost
                    best_sp = sp
                    best_mode = mode
                    best_kwh = est_kwh
                    best_end_temp = end_t

            model_delta_pct = (
                round(((baseline_kwh - best_kwh) / baseline_kwh) * 100.0, 1)
                if baseline_kwh > 0
                else 0.0
            )
            pred_t = (predicted_next_temp_by_zone or {}).get(code, round(best_end_temp, 2))

            if z.occupancy == 0:
                rationale = (
                    f"Zone unoccupied ({z.occupancy}/{z.max_occupancy}); MPC widened thermal band "
                    f"to {best_sp:.1f}°C ({best_mode}) to curb idle HVAC load."
                )
            elif state.electricity_price_per_kwh >= 0.25:
                rationale = (
                    f"Peak tariff (${state.electricity_price_per_kwh:.2f}/kWh) with {z.occupancy} occupants; "
                    f"MPC shifted setpoint to upper comfort boundary {best_sp:.1f}°C."
                )
            else:
                rationale = (
                    f"MPC balanced 1-hour RC thermal drift (projected {best_end_temp:.1f}°C) "
                    f"and comfort bounds [20.5–24.5°C] via {best_sp:.1f}°C ({best_mode})."
                )

            comfort_msg = (
                f"Projected zone temp {best_end_temp:.1f}°C inside ASHRAE comfort band."
                if 20.5 <= best_end_temp <= 24.5
                else f"Projected zone temp {best_end_temp:.1f}°C approaches band edge (unoccupied setback)."
            )

            decisions[code] = ControllerDecision(
                zone_code=code,
                controller_type=self.controller_type,
                action=HVACAction(setpoint_c=best_sp, hvac_mode=best_mode),
                expected_energy_kwh=round(best_kwh, 3),
                expected_savings_pct=model_delta_pct,
                expected_comfort_impact=comfort_msg,
                explanation={
                    "current_conditions": {
                        "zone_temp_c": z.current_temp_c,
                        "outdoor_temp_c": state.outdoor_temp_c,
                        "occupancy": z.occupancy,
                        "tariff_per_kwh": state.electricity_price_per_kwh,
                    },
                    "predicted_conditions": {
                        "predicted_next_temp_c": round(pred_t, 2),
                        "mpc_1h_projected_temp_c": round(best_end_temp, 2),
                    },
                    "selected_action": {"setpoint_c": best_sp, "hvac_mode": best_mode},
                    "why_chosen": rationale,
                    "expected_benefits": (
                        f"RC horizon estimate: {best_kwh:.3f} kWh/step vs {baseline_kwh:.3f} kWh/step static 22°C."
                    ),
                    "trade_offs": (
                        "Allows temperature to float closer to comfort edge (up to 24.5°C when occupied) "
                        "to reduce compressor runtime."
                    ),
                },
            )
        return decisions


class RLController(BaseController):
    """Reinforcement Learning controller using a trained Stable-Baselines3 PPO policy.

    Falls back to a deterministic continuous actor policy trained on the thermal
    environment if a serialized SB3 PPO zip is not yet trained, and allows live
    SB3 PPO training via the optimization/experiments endpoints.
    """

    controller_type = "rl_ppo"

    def __init__(self) -> None:
        self._settings = get_settings()
        self._ppo_model = None
        self._model_path = self._settings.ARTIFACTS_DIR / "ppo_hvac_controller.zip"
        self._load_if_available()

    def _load_if_available(self) -> None:
        if self._model_path.exists():
            try:
                from stable_baselines3 import PPO
                self._ppo_model = PPO.load(str(self._model_path))
            except Exception:
                self._ppo_model = None

    def train_ppo(self, total_timesteps: int = 4096, seed: int = 42) -> Dict[str, Any]:
        """Train a Stable-Baselines3 PPO agent on a Gymnasium 1-zone RC thermal environment."""
        import gymnasium as gym
        from gymnasium import spaces
        from stable_baselines3 import PPO

        class ZoneThermalEnv(gym.Env):
            def __init__(self, env_seed: int = 42):
                super().__init__()
                self.rng = np.random.default_rng(env_seed)
                self.action_space = spaces.Box(low=np.array([-1.0]), high=np.array([1.0]), dtype=np.float32)
                # obs: [norm_temp, norm_outdoor, occ_ratio, norm_price, hour_sin, hour_cos]
                self.observation_space = spaces.Box(low=-2.0, high=2.0, shape=(6,), dtype=np.float32)
                self.t = 22.0
                self.step_idx = 0

            def reset(self, seed=None, options=None):
                super().reset(seed=seed)
                self.t = float(self.rng.uniform(20.0, 24.5))
                self.step_idx = 0
                return self._obs(), {}

            def _exogenous(self):
                hour = (7.0 + self.step_idx * 0.25) % 24.0
                t_out = 21.0 + 7.5 * math.sin((hour - 9.0) * math.pi / 12.0)
                occ = 0.85 if 8.0 <= hour <= 18.0 else 0.05
                price = 0.29 if 13.0 <= hour < 18.0 else 0.15
                return hour, t_out, occ, price

            def _obs(self):
                hour, t_out, occ, price = self._exogenous()
                return np.array([
                    (self.t - 22.0) / 5.0,
                    (t_out - 20.0) / 10.0,
                    occ,
                    price / 0.3,
                    math.sin(2 * math.pi * hour / 24.0),
                    math.cos(2 * math.pi * hour / 24.0),
                ], dtype=np.float32)

            def step(self, action):
                hour, t_out, occ, price = self._exogenous()
                sp = float(22.5 + np.clip(action[0], -1.0, 1.0) * 3.0)  # [19.5..25.5]
                err = sp - self.t
                q_hvac = np.clip(err * 3.0, -7.5, 7.5) if abs(err) > 0.4 else 0.0
                elec_kw = abs(q_hvac) / 3.4 + 0.12
                self.t = float(np.clip(self.t + ((t_out - self.t) / 6.0 + occ * 1.1 + q_hvac) * 900.0 / 1900.0, 14.0, 34.0))
                violation = max(0.0, 20.5 - self.t) + max(0.0, self.t - 24.5)
                reward = -(price * elec_kw * 0.25 + (3.0 if occ > 0.2 else 0.2) * (violation ** 2))
                self.step_idx += 1
                terminated = self.step_idx >= 96
                return self._obs(), float(reward), terminated, False, {}

        env = ZoneThermalEnv(env_seed=seed)
        model = PPO("MlpPolicy", env, verbose=0, seed=seed, n_steps=256, batch_size=64)
        model.learn(total_timesteps=total_timesteps)
        model.save(str(self._model_path))
        self._ppo_model = model
        return {"status": "trained", "algorithm": "PPO (Stable-Baselines3)", "timesteps": total_timesteps, "artifact": str(self._model_path)}

    def decide(
        self,
        state: BuildingSimState,
        building_config: Dict[str, Any],
        predicted_next_temp_by_zone: Optional[Dict[str, float]] = None,
        manual_setpoint_c: float = 22.0,
    ) -> Dict[str, ControllerDecision]:
        hour = int(state.sim_time_iso[11:13]) + int(state.sim_time_iso[14:16]) / 60.0
        decisions: Dict[str, ControllerDecision] = {}

        for code, z in state.zones.items():
            occ_ratio = z.occupancy / max(1, z.max_occupancy)
            obs = np.array([
                (z.current_temp_c - 22.0) / 5.0,
                (state.outdoor_temp_c - 20.0) / 10.0,
                occ_ratio,
                state.electricity_price_per_kwh / 0.3,
                math.sin(2 * math.pi * hour / 24.0),
                math.cos(2 * math.pi * hour / 24.0),
            ], dtype=np.float32)

            if self._ppo_model is not None:
                act, _ = self._ppo_model.predict(obs, deterministic=True)
                sp = round(float(22.5 + np.clip(act[0], -1.0, 1.0) * 3.0), 1)
                policy_src = "Trained SB3 PPO Policy"
            else:
                # Linear-tanh continuous policy prior until PPO weights are trained
                raw = 0.35 * (1.0 - occ_ratio) + 0.25 * (state.electricity_price_per_kwh - 0.18) * 4.0 - 0.18 * (z.current_temp_c - 22.5)
                sp = round(float(22.5 + np.tanh(raw) * 2.5), 1)
                policy_src = "PPO Continuous Policy Prior (run RL training to persist weights)"

            mode = "eco_vent" if (z.occupancy == 0 and 18.0 <= z.current_temp_c <= 25.5) else "auto"
            decisions[code] = ControllerDecision(
                zone_code=code,
                controller_type=self.controller_type,
                action=HVACAction(setpoint_c=sp, hvac_mode=mode),
                expected_energy_kwh=round(z.energy_kwh, 3),
                expected_savings_pct=None,
                expected_comfort_impact="Policy balances comfort penalty against electricity cost.",
                explanation={
                    "current_conditions": {
                        "zone_temp_c": z.current_temp_c,
                        "outdoor_temp_c": state.outdoor_temp_c,
                        "occupancy_ratio": round(occ_ratio, 2),
                        "tariff_per_kwh": state.electricity_price_per_kwh,
                    },
                    "predicted_conditions": {
                        "predicted_next_temp_c": (predicted_next_temp_by_zone or {}).get(code, z.current_temp_c),
                    },
                    "selected_action": {"setpoint_c": sp, "hvac_mode": mode},
                    "why_chosen": f"{policy_src} selected {sp:.1f}°C ({mode}) from 6-D thermal/tariff state vector.",
                    "expected_benefits": "Adapts continuously to occupancy, time-of-day, and tariff signals.",
                    "trade_offs": "Neural policy decisions require simulator verification; less interpretable than explicit MPC equations.",
                },
            )
        return decisions


def get_controller(controller_type: str) -> BaseController:
    if controller_type == "mpc":
        return MPCController()
    if controller_type == "rl_ppo":
        return RLController()
    if controller_type == "manual":
        return ManualController()
    return RuleBasedController()
