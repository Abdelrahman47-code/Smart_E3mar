"""Transparent simplified RC thermal network simulator for local development & research demos.

Model documentation (1R1C per zone + inter-zone coupling):
  C_i * dT_i/dt = (T_out - T_i) / R_env_i
                + sum_{j in adj(i)} (T_j - T_i) / R_adj
                + Q_occ_i + Q_equip_i + Q_solar_i + Q_hvac_i

IMPORTANT: This is explicitly labeled as a simplified RC demonstration simulator,
not a validated EnergyPlus or Modelica building physics engine.
"""

from datetime import datetime, timedelta, timezone
import math
import random
from typing import Any, Dict, List, Optional

from app.core.config import get_settings
from app.simulation.base import (
    BaseBuildingSimulator,
    BuildingSimState,
    HVACAction,
    SimulatorMetadata,
    ZoneSimState,
)


SCENARIO_PARAMS: Dict[str, Dict[str, float]] = {
    "normal_weather": {"t_mean": 19.5, "t_amp": 5.5, "solar_scale": 1.0, "occ_scale": 1.0, "equip_scale": 1.0, "temp_shock": 0.0},
    "hot_weather": {"t_mean": 30.5, "t_amp": 6.5, "solar_scale": 1.35, "occ_scale": 1.0, "equip_scale": 1.05, "temp_shock": 0.0},
    "cold_weather": {"t_mean": 1.5, "t_amp": 4.5, "solar_scale": 0.55, "occ_scale": 1.0, "equip_scale": 1.0, "temp_shock": 0.0},
    "high_occupancy": {"t_mean": 21.0, "t_amp": 5.0, "solar_scale": 1.0, "occ_scale": 1.45, "equip_scale": 1.25, "temp_shock": 0.0},
    "low_occupancy": {"t_mean": 19.0, "t_amp": 5.0, "solar_scale": 1.0, "occ_scale": 0.35, "equip_scale": 0.7, "temp_shock": 0.0},
    "unexpected_temp_change": {"t_mean": 20.0, "t_amp": 5.0, "solar_scale": 1.1, "occ_scale": 1.0, "equip_scale": 1.0, "temp_shock": 8.5},
    "high_energy_demand": {"t_mean": 27.0, "t_amp": 6.0, "solar_scale": 1.25, "occ_scale": 1.25, "equip_scale": 1.45, "temp_shock": 0.0},
}


class LocalThermalSimulator(BaseBuildingSimulator):
    """Discrete-time RC thermal network simulator with configurable building layouts."""

    DATA_SOURCE_LABEL = "Local RC Demo Simulator (Simplified Physics)"

    def __init__(self) -> None:
        self._settings = get_settings()
        self._rng = random.Random(42)
        self._building_config: Dict[str, Any] = {}
        self._scenario: str = "normal_weather"
        self._occupancy_multiplier: float = 1.0
        self._step_index: int = 0
        self._sim_time: datetime = datetime(2026, 6, 15, 7, 0, tzinfo=timezone.utc)
        self._zone_meta: Dict[str, Dict[str, Any]] = {}
        self._zone_temps: Dict[str, float] = {}
        self._zone_humidity: Dict[str, float] = {}
        self._zone_setpoints: Dict[str, float] = {}
        self._state: Optional[BuildingSimState] = None

    def get_metadata(self) -> SimulatorMetadata:
        return SimulatorMetadata(
            simulator_type="local_rc_demo",
            display_name=self.DATA_SOURCE_LABEL,
            is_validated_physics=False,
            description=(
                "Transparent discrete-time RC thermal model with solar, occupancy, "
                "inter-zone conductance, and COP-scaled HVAC dynamics for development and rapid experiments."
            ),
            available=True,
            details={"equations": "1R1C per zone + inter-zone thermal coupling", "cop_cool": 3.6, "cop_heat": 3.2},
        )

    def reset(
        self,
        building_config: Dict[str, Any],
        scenario: str = "normal_weather",
        seed: int = 42,
        occupancy_multiplier: float = 1.0,
    ) -> BuildingSimState:
        self._rng = random.Random(seed)
        self._building_config = building_config
        self._scenario = scenario if scenario in SCENARIO_PARAMS else "normal_weather"
        self._occupancy_multiplier = occupancy_multiplier
        self._step_index = 0
        # Start at 07:00 AM local simulation clock so morning warm-up and occupancy ramp are visible
        self._sim_time = datetime(2026, 6, 15, 7, 0, tzinfo=timezone.utc)

        self._zone_meta = {z["code"]: z for z in building_config["zones"]}
        base_temp = 21.8 if self._scenario != "hot_weather" else 23.4
        if self._scenario == "cold_weather":
            base_temp = 19.8

        self._zone_temps = {}
        self._zone_humidity = {}
        self._zone_setpoints = {}
        for code, z in self._zone_meta.items():
            offset = self._rng.uniform(-0.6, 0.7)
            if z["zone_type"] == "hvac_plant":
                offset += 1.2
            self._zone_temps[code] = round(base_temp + offset, 2)
            self._zone_humidity[code] = round(45.0 + self._rng.uniform(-4.0, 4.0), 1)
            self._zone_setpoints[code] = 22.0

        self._state = self._compute_step_state(actions=None, dt_seconds=900, advance_physics=False)
        return self._state

    def step(
        self,
        actions: Optional[Dict[str, HVACAction]] = None,
        dt_seconds: int = 900,
    ) -> BuildingSimState:
        if not self._zone_meta:
            raise RuntimeError("Simulator must be reset with a building configuration before stepping.")
        self._step_index += 1
        self._sim_time += timedelta(seconds=dt_seconds)
        self._state = self._compute_step_state(actions=actions, dt_seconds=dt_seconds, advance_physics=True)
        return self._state

    def get_state(self) -> BuildingSimState:
        if self._state is None:
            raise RuntimeError("Simulator has not been initialized.")
        return self._state

    def _weather_at_step(self) -> tuple[float, float, float]:
        params = SCENARIO_PARAMS[self._scenario]
        hour = self._sim_time.hour + self._sim_time.minute / 60.0
        # Diurnal temperature wave peaking around 15:00
        diurnal = math.sin((hour - 9.0) * math.pi / 12.0)
        shock = 0.0
        if params["temp_shock"] != 0.0 and 11.5 <= hour <= 16.5:
            shock = params["temp_shock"]
        outdoor_temp = params["t_mean"] + params["t_amp"] * diurnal + shock + self._rng.uniform(-0.25, 0.25)

        # Solar irradiance (0 at night, bell curve 06:00-19:00)
        if 6.0 <= hour <= 19.0:
            solar = max(0.0, math.sin((hour - 6.0) * math.pi / 13.0)) * 780.0 * params["solar_scale"]
        else:
            solar = 0.0

        outdoor_hum = max(25.0, min(88.0, 62.0 - 15.0 * diurnal + self._rng.uniform(-1.5, 1.5)))
        return round(outdoor_temp, 2), round(outdoor_hum, 1), round(solar, 1)

    def _electricity_tariff(self) -> float:
        hour = self._sim_time.hour
        base = 0.29 if 13 <= hour < 18 else (0.18 if 8 <= hour < 21 else 0.12)
        if self._scenario == "high_energy_demand":
            base *= 1.25
        return round(base, 3)

    def _zone_occupancy(self, z: Dict[str, Any]) -> int:
        params = SCENARIO_PARAMS[self._scenario]
        hour = self._sim_time.hour + self._sim_time.minute / 60.0
        weekday = self._sim_time.weekday() < 5
        if not weekday:
            schedule_factor = 0.08
        elif 8.0 <= hour < 12.0:
            schedule_factor = min(1.0, (hour - 7.5) / 2.0)
        elif 12.0 <= hour < 13.5:
            schedule_factor = 0.65
        elif 13.5 <= hour < 17.5:
            schedule_factor = 0.92
        elif 17.5 <= hour < 20.0:
            schedule_factor = max(0.05, 0.85 - (hour - 17.5) * 0.35)
        else:
            schedule_factor = 0.0

        if z["zone_type"] == "hvac_plant":
            schedule_factor *= 0.25
        elif z["zone_type"] == "conference":
            # Periodic meeting surges
            meeting_wave = 0.5 + 0.5 * math.sin(self._step_index * 0.45 + z["floor"])
            schedule_factor *= meeting_wave

        raw = z["max_occupancy"] * schedule_factor * params["occ_scale"] * self._occupancy_multiplier
        noisy = max(0, int(round(raw + self._rng.uniform(-0.8, 0.8))))
        return min(z["max_occupancy"], noisy)

    def _compute_step_state(
        self,
        actions: Optional[Dict[str, HVACAction]],
        dt_seconds: int,
        advance_physics: bool,
    ) -> BuildingSimState:
        outdoor_temp, outdoor_hum, solar = self._weather_at_step()
        price = self._electricity_tariff()
        params = SCENARIO_PARAMS[self._scenario]
        dt_hours = dt_seconds / 3600.0
        glazing_factor = float(self._building_config.get("config_json", {}).get("glazing_u_value", 1.8)) / 1.8

        prev_temps = dict(self._zone_temps)
        zone_states: Dict[str, ZoneSimState] = {}
        total_energy_kwh = 0.0
        total_occ = 0

        for code, z in self._zone_meta.items():
            t_curr = prev_temps[code]
            occ = self._zone_occupancy(z)
            total_occ += occ

            action = (actions or {}).get(code)
            setpoint = self._zone_setpoints[code]
            req_mode = "auto"
            if action is not None:
                setpoint = max(
                    self._settings.HVAC_SETPOINT_MIN_C,
                    min(self._settings.HVAC_SETPOINT_MAX_C, action.setpoint_c),
                )
                req_mode = action.hvac_mode
                self._zone_setpoints[code] = setpoint

            area = float(z["area_m2"])
            max_hvac_kw = area * 0.11  # Thermal capacity kW_th

            # Determine HVAC thermal delivery Q_hvac (kW_th, + = heating, - = cooling)
            deadband = 0.4
            error = setpoint - t_curr
            if req_mode == "off":
                q_hvac_th = 0.0
                active_mode = "off"
            elif req_mode == "eco_vent":
                # Free cooling / ventilation when outdoor air helps
                q_hvac_th = (outdoor_temp - t_curr) * 0.25
                active_mode = "eco_vent"
            elif req_mode == "cooling" or (req_mode == "auto" and error < -deadband):
                demand = max(0.0, -(error + deadband)) * (area * 0.045)
                q_hvac_th = -min(max_hvac_kw, demand)
                active_mode = "cooling" if abs(q_hvac_th) > 0.05 else "eco_vent"
            elif req_mode == "heating" or (req_mode == "auto" and error > deadband):
                demand = max(0.0, (error - deadband)) * (area * 0.045)
                q_hvac_th = min(max_hvac_kw, demand)
                active_mode = "heating" if abs(q_hvac_th) > 0.05 else "eco_vent"
            else:
                q_hvac_th = 0.0
                active_mode = "eco_vent"

            # Electrical HVAC power (kW_e) with COP
            if q_hvac_th < 0:
                hvac_elec_kw = abs(q_hvac_th) / 3.6 + 0.15
            elif q_hvac_th > 0:
                hvac_elec_kw = abs(q_hvac_th) / 3.2 + 0.15
            elif active_mode == "eco_vent":
                hvac_elec_kw = 0.12 * (area / 60.0)
            else:
                hvac_elec_kw = 0.02

            # Base plug + lighting load (kW_e)
            plug_kw = area * (0.014 if occ > 0 else 0.0035) * params["equip_scale"]
            if z["zone_type"] == "hvac_plant":
                plug_kw += 1.4

            zone_total_kw = hvac_elec_kw + plug_kw
            zone_energy_kwh = zone_total_kw * dt_hours

            # Update zone temperature via Euler integration of RC balance
            if advance_physics:
                c_kj_k = float(z["thermal_capacitance_kj_k"])
                r_env = float(z["thermal_resistance_k_kw"]) / glazing_factor
                q_env = (outdoor_temp - t_curr) / r_env

                adj_codes: List[str] = z["geometry_json"].get("adjacent_zones", [])
                q_adj = sum((prev_temps[adj] - t_curr) / 4.5 for adj in adj_codes if adj in prev_temps)

                windows = z["geometry_json"].get("windows", [])
                win_area = sum(w.get("width", 2.0) * w.get("height", 1.6) for w in windows)
                south_boost = 1.25 if any(w.get("wall") in ("south", "west") for w in windows) else 0.75
                q_solar = (solar / 1000.0) * win_area * 0.28 * south_boost * glazing_factor

                q_occ = occ * 0.11
                q_int = plug_kw * 0.85

                q_net_kw = q_env + q_adj + q_solar + q_occ + q_int + q_hvac_th
                # dT = (Q_kW * dt_s) / C_kJ_per_K
                d_temp = (q_net_kw * dt_seconds) / c_kj_k
                t_next = max(12.0, min(38.0, t_curr + d_temp + self._rng.uniform(-0.04, 0.04)))
                self._zone_temps[code] = round(t_next, 2)

                hum_next = 0.75 * self._zone_humidity[code] + 0.25 * (outdoor_hum * 0.6 + 18.0 + occ * 0.15)
                self._zone_humidity[code] = round(max(25.0, min(75.0, hum_next)), 1)
            else:
                t_next = t_curr

            waste = (
                (occ == 0 and hvac_elec_kw > 0.9 and z["zone_type"] != "hvac_plant")
                or (active_mode == "cooling" and t_next < self._settings.COMFORT_MIN_C)
                or (active_mode == "heating" and t_next > self._settings.COMFORT_MAX_C)
            )

            total_energy_kwh += zone_energy_kwh
            zone_states[code] = ZoneSimState(
                zone_code=code,
                name=z["name"],
                floor=int(z["floor"]),
                zone_type=z["zone_type"],
                area_m2=area,
                max_occupancy=int(z["max_occupancy"]),
                current_temp_c=round(t_next, 2),
                humidity_pct=self._zone_humidity[code],
                occupancy=occ,
                energy_kwh=round(zone_energy_kwh, 3),
                hvac_power_kw=round(hvac_elec_kw, 2),
                hvac_mode=active_mode,
                setpoint_c=round(setpoint, 1),
                waste_detected=waste,
            )

        avg_temp = sum(z.current_temp_c for z in zone_states.values()) / max(1, len(zone_states))
        return BuildingSimState(
            building_code=self._building_config["code"],
            simulator_type="local_rc_demo",
            data_source_label=self.DATA_SOURCE_LABEL,
            step_index=self._step_index,
            sim_time_iso=self._sim_time.isoformat(),
            outdoor_temp_c=outdoor_temp,
            outdoor_humidity_pct=outdoor_hum,
            solar_irradiance_w_m2=solar,
            electricity_price_per_kwh=price,
            total_energy_kwh=round(total_energy_kwh, 3),
            avg_indoor_temp_c=round(avg_temp, 2),
            total_occupancy=total_occ,
            zones=zone_states,
        )
