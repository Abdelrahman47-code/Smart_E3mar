"""Live simulation orchestrator implementing the 8-step closed-loop cycle.

Cycle per tick:
  1. Collect current simulator sensor state
  2. Forecast future energy & zone temperatures (trained ML model or RC projection)
  3. Run selected AI/traditional HVAC controller
  4. Apply actions to active simulator AND step a parallel RBC shadow baseline
  5. Persist telemetry + control decision rationale to database
  6. Broadcast updated SimulationStateOut payload over WebSocket
"""

import asyncio
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.logging import logger
from app.database.session import SessionLocal
from app.models.entities import (
    Building,
    ControlDecisionRecord,
    SimulationRun,
    TelemetryRecord,
    TrainedModelRecord,
)
from app.optimization.confidence import apply_forecast_confidence
from app.optimization.controllers import ControllerDecision, RuleBasedController, get_controller
from app.prediction.pipeline import forecast_from_artifact
from app.schemas.contracts import ControlActionOut, SimulationStateOut, ZoneLiveState
from app.services.seed_db import building_to_sim_config
from app.simulation.base import BaseBuildingSimulator, BuildingSimState
from app.simulation.boptest import BOPTESTAdapter
from app.simulation.local_rc import LocalThermalSimulator
from app.websocket.manager import ws_manager


class SimulationOrchestrator:
    """Manages active simulation run, background tick loop, and baseline comparison."""

    def __init__(self) -> None:
        self._settings = get_settings()
        self._lock = asyncio.Lock()
        self._task: Optional[asyncio.Task] = None

        self._simulator_type: str = "local_rc_demo"
        self._sim: BaseBuildingSimulator = LocalThermalSimulator()
        self._baseline_sim: LocalThermalSimulator = LocalThermalSimulator()
        self._baseline_ctrl = RuleBasedController()

        self._building_code: str = "nexus_hq"
        self._building_config: Dict[str, Any] = {}
        self._scenario: str = "normal_weather"
        self._controller_type: str = "mpc"
        self._speed: int = 1
        self._status: str = "paused"  # running | paused | stopped
        self._seed: int = 42
        self._occupancy_multiplier: float = 1.0
        self._manual_setpoint_c: float = 22.0
        self._run_id: Optional[int] = None

        self._latest_decisions: Dict[str, ControllerDecision] = {}
        self._latest_state_out: Optional[SimulationStateOut] = None
        self._recent_building_history: List[Dict[str, Any]] = []

    def initialize(self, warmup_steps: int = 16) -> SimulationStateOut:
        """Initialize building config from DB, create a simulation run, and step initial history."""
        db = SessionLocal()
        try:
            building = db.query(Building).filter(Building.code == self._building_code).first()
            if building is None:
                raise RuntimeError(f"Building '{self._building_code}' not found in database.")
            self._building_config = building_to_sim_config(building)
            self._create_or_reset_run(db, warmup_steps=warmup_steps)
            return self._latest_state_out  # type: ignore[return-value]
        finally:
            db.close()

    def _select_simulator(self, simulator_type: str) -> BaseBuildingSimulator:
        if simulator_type == "boptest":
            adapter = BOPTESTAdapter()
            if adapter.check_health():
                return adapter
            logger.warning("BOPTEST server unavailable at %s; falling back to local_rc_demo.", self._settings.BOPTEST_URL)
            self._simulator_type = "local_rc_demo"
            return LocalThermalSimulator()
        return LocalThermalSimulator()

    def _create_or_reset_run(self, db: Session, warmup_steps: int = 8) -> None:
        building = db.query(Building).filter(Building.code == self._building_code).first()
        if building is None:
            raise ValueError(f"Unknown building_code: {self._building_code}")
        self._building_config = building_to_sim_config(building)

        self._sim = self._select_simulator(self._simulator_type)
        self._baseline_sim = LocalThermalSimulator()

        state = self._sim.reset(
            building_config=self._building_config,
            scenario=self._scenario,
            seed=self._seed,
            occupancy_multiplier=self._occupancy_multiplier,
        )
        base_state = self._baseline_sim.reset(
            building_config=self._building_config,
            scenario=self._scenario,
            seed=self._seed,
            occupancy_multiplier=self._occupancy_multiplier,
        )

        run = SimulationRun(
            building_id=building.id,
            simulator_type=self._simulator_type,
            scenario=self._scenario,
            controller_type=self._controller_type,
            speed=self._speed,
            status=self._status,
            seed=self._seed,
            step_count=0,
        )
        db.add(run)
        db.commit()
        db.refresh(run)
        self._run_id = run.id
        self._recent_building_history = []
        self._latest_decisions = {}

        # Record step 0 and optional short warm-up so charts start populated with genuine simulator data
        self._record_snapshot(db, state, base_state, predicted_energy=None)
        for _ in range(warmup_steps):
            self._execute_one_step_sync(db)

    def _predict_next(
        self, db: Session, state: BuildingSimState
    ) -> tuple[Optional[float], Dict[str, float], tuple[Optional[float], Optional[float]]]:
        """Run trained ML model if persisted for this building; otherwise compute RC 1-step horizon estimate."""
        pred_energy: Optional[float] = None
        energy_interval: tuple[Optional[float], Optional[float]] = (None, None)
        if len(self._recent_building_history) >= 6:
            model_rec = (
                db.query(TrainedModelRecord)
                .filter(
                    TrainedModelRecord.building_code == self._building_code,
                    TrainedModelRecord.target == "energy_kwh",
                )
                .order_by(TrainedModelRecord.is_promoted.desc(), TrainedModelRecord.id.desc())
                .first()
            )
            if model_rec is not None:
                try:
                    fc = forecast_from_artifact(model_rec.artifact_path, self._recent_building_history)
                    pred_energy = fc["predicted_value"]
                    energy_interval = (fc.get("lower_ci"), fc.get("upper_ci"))
                except Exception as exc:
                    logger.debug("Skipping ML forecast step: %s", exc)

        # Per-zone short-horizon thermal drift estimate from RC parameters
        zone_preds: Dict[str, float] = {}
        zone_cfg_map = {zc["code"]: zc for zc in self._building_config.get("zones", [])}
        for code, z in state.zones.items():
            zc = zone_cfg_map.get(code, {})
            c_kj_k = float(zc.get("thermal_capacitance_kj_k", 1900.0))
            r_env = float(zc.get("thermal_resistance_k_kw", 6.0))
            q_env = (state.outdoor_temp_c - z.current_temp_c) / r_env
            q_occ = z.occupancy * 0.11
            drift = ((q_env + q_occ) * 900.0) / c_kj_k
            zone_preds[code] = round(z.current_temp_c + drift * 0.4, 2)

        return pred_energy, zone_preds, energy_interval

    def _execute_one_step_sync(self, db: Session) -> SimulationStateOut:
        state = self._sim.get_state()
        pred_energy, zone_pred_temps, energy_interval = self._predict_next(db, state)

        # Active controller decision
        controller = get_controller(self._controller_type)
        decisions = controller.decide(
            state=state,
            building_config=self._building_config,
            predicted_next_temp_by_zone=zone_pred_temps,
            manual_setpoint_c=self._manual_setpoint_c,
        )
        if pred_energy is not None and energy_interval[0] is not None and energy_interval[1] is not None:
            decisions = apply_forecast_confidence(
                decisions,
                predicted_energy_kwh=pred_energy,
                energy_interval=energy_interval,
                comfort_band=(self._settings.COMFORT_MIN_C, self._settings.COMFORT_MAX_C),
            )
        self._latest_decisions = decisions
        actions = {code: dec.action for code, dec in decisions.items()}

        # Baseline RBC shadow step under identical weather & seed for fair savings calculation
        base_curr = self._baseline_sim.get_state()
        base_decisions = self._baseline_ctrl.decide(base_curr, self._building_config)
        base_actions = {code: dec.action for code, dec in base_decisions.items()}

        next_state = self._sim.step(actions=actions, dt_seconds=self._settings.SIM_STEP_SECONDS)
        next_base_state = self._baseline_sim.step(actions=base_actions, dt_seconds=self._settings.SIM_STEP_SECONDS)

        return self._record_snapshot(
            db,
            next_state,
            next_base_state,
            predicted_energy=pred_energy,
            zone_pred_temps=zone_pred_temps,
        )

    def _record_snapshot(
        self,
        db: Session,
        state: BuildingSimState,
        base_state: BuildingSimState,
        predicted_energy: Optional[float],
        zone_pred_temps: Optional[Dict[str, float]] = None,
    ) -> SimulationStateOut:
        assert self._run_id is not None
        avg_sp = sum(z.setpoint_c for z in state.zones.values()) / max(1, len(state.zones))

        self._recent_building_history.append({
            "sim_time_iso": state.sim_time_iso,
            "outdoor_temp_c": state.outdoor_temp_c,
            "outdoor_humidity_pct": state.outdoor_humidity_pct,
            "solar_irradiance_w_m2": state.solar_irradiance_w_m2,
            "total_occupancy": state.total_occupancy,
            "avg_indoor_temp_c": state.avg_indoor_temp_c,
            "avg_setpoint_c": round(avg_sp, 2),
            "energy_kwh": state.total_energy_kwh,
        })
        if len(self._recent_building_history) > 192:
            self._recent_building_history = self._recent_building_history[-192:]

        # Persist building aggregate telemetry
        db.add(
            TelemetryRecord(
                run_id=self._run_id,
                zone_code=None,
                step_index=state.step_index,
                sim_time_iso=state.sim_time_iso,
                indoor_temp_c=state.avg_indoor_temp_c,
                outdoor_temp_c=state.outdoor_temp_c,
                humidity_pct=state.outdoor_humidity_pct,
                occupancy=state.total_occupancy,
                energy_kwh=state.total_energy_kwh,
                hvac_power_kw=round(sum(z.hvac_power_kw for z in state.zones.values()), 2),
                hvac_mode=self._controller_type,
                setpoint_c=round(avg_sp, 2),
                predicted_temp_c=None,
                predicted_energy_kwh=predicted_energy,
                data_source=state.data_source_label,
            )
        )

        zones_out: List[ZoneLiveState] = []
        violations = 0
        waste_alerts: List[str] = []

        for code, z in state.zones.items():
            p_temp = (zone_pred_temps or {}).get(code)
            db.add(
                TelemetryRecord(
                    run_id=self._run_id,
                    zone_code=code,
                    step_index=state.step_index,
                    sim_time_iso=state.sim_time_iso,
                    indoor_temp_c=z.current_temp_c,
                    outdoor_temp_c=state.outdoor_temp_c,
                    humidity_pct=z.humidity_pct,
                    occupancy=z.occupancy,
                    energy_kwh=z.energy_kwh,
                    hvac_power_kw=z.hvac_power_kw,
                    hvac_mode=z.hvac_mode,
                    setpoint_c=z.setpoint_c,
                    predicted_temp_c=p_temp,
                    predicted_energy_kwh=None,
                    data_source=state.data_source_label,
                )
            )

            if z.current_temp_c < self._settings.COMFORT_MIN_C - 1.0:
                comfort_status = "cool"
            elif z.current_temp_c < self._settings.COMFORT_MIN_C:
                comfort_status = "cool"
            elif z.current_temp_c <= self._settings.COMFORT_MAX_C:
                comfort_status = "comfortable"
            elif z.current_temp_c <= self._settings.COMFORT_MAX_C + 1.5:
                comfort_status = "warning"
            else:
                comfort_status = "critical"

            if z.occupancy > 0 and (
                z.current_temp_c < self._settings.COMFORT_MIN_C or z.current_temp_c > self._settings.COMFORT_MAX_C
            ):
                violations += 1

            if z.waste_detected:
                waste_alerts.append(f"{z.name}: active HVAC ({z.hvac_power_kw} kW) while unoccupied or over-conditioned")

            dec = self._latest_decisions.get(code)
            rec_text = dec.explanation.get("why_chosen") if dec else None

            zones_out.append(
                ZoneLiveState(
                    zone_code=code,
                    name=z.name,
                    floor=z.floor,
                    zone_type=z.zone_type,
                    current_temp_c=z.current_temp_c,
                    predicted_temp_c=p_temp,
                    humidity_pct=z.humidity_pct,
                    occupancy=z.occupancy,
                    max_occupancy=z.max_occupancy,
                    energy_kwh=z.energy_kwh,
                    hvac_power_kw=z.hvac_power_kw,
                    hvac_mode=z.hvac_mode,
                    setpoint_c=z.setpoint_c,
                    comfort_status=comfort_status,  # type: ignore[arg-type]
                    ai_recommendation=rec_text,
                    waste_detected=z.waste_detected,
                )
            )

        # Save representative control decisions (top 6 active zones) to avoid huge DB bloat
        decisions_out: List[ControlActionOut] = []
        for idx, (code, dec) in enumerate(self._latest_decisions.items()):
            out = ControlActionOut(
                zone_code=code,
                controller_type=dec.controller_type,
                recommended_setpoint_c=dec.action.setpoint_c,
                hvac_mode=dec.action.hvac_mode,
                expected_energy_kwh=dec.expected_energy_kwh,
                expected_savings_pct=dec.expected_savings_pct,
                expected_comfort_impact=dec.expected_comfort_impact,
                explanation=dec.explanation,
            )
            decisions_out.append(out)
            if idx < 6:
                db.add(
                    ControlDecisionRecord(
                        run_id=self._run_id,
                        step_index=state.step_index,
                        sim_time_iso=state.sim_time_iso,
                        zone_code=code,
                        controller_type=dec.controller_type,
                        recommended_setpoint_c=dec.action.setpoint_c,
                        hvac_mode=dec.action.hvac_mode,
                        expected_energy_kwh=dec.expected_energy_kwh,
                        expected_savings_pct=dec.expected_savings_pct,
                        expected_comfort_impact=dec.expected_comfort_impact,
                        explanation_json=dec.explanation,
                    )
                )

        run = db.query(SimulationRun).filter(SimulationRun.id == self._run_id).first()
        if run:
            run.step_count = state.step_index
            run.status = self._status

        db.commit()

        savings_pct = None
        if base_state.total_energy_kwh > 0:
            savings_pct = round(
                ((base_state.total_energy_kwh - state.total_energy_kwh) / base_state.total_energy_kwh) * 100.0, 2
            )

        active_cooling = sum(1 for z in state.zones.values() if z.hvac_mode == "cooling")
        active_heating = sum(1 for z in state.zones.values() if z.hvac_mode == "heating")
        hvac_status = f"{active_cooling} Cooling / {active_heating} Heating / {len(state.zones) - active_cooling - active_heating} Eco"

        from app.services.analytics import detect_anomalies
        tariff = state.electricity_price_per_kwh
        carbon_factor = self._settings.GRID_CARBON_KG_PER_KWH
        total_cost = round(state.total_energy_kwh * tariff, 4)
        total_carbon = round(state.total_energy_kwh * carbon_factor, 4)
        anomaly_alerts = detect_anomalies({
            "zones": [z.model_dump() for z in zones_out],
            "total_energy_kwh": state.total_energy_kwh,
        }, history=self._recent_building_history)

        out_state = SimulationStateOut(
            run_id=self._run_id,
            building_code=state.building_code,
            simulator_type=state.simulator_type,
            data_source_label=state.data_source_label,
            status=self._status,  # type: ignore[arg-type]
            speed=self._speed,
            scenario=self._scenario,
            controller_type=self._controller_type,
            step_index=state.step_index,
            sim_time_iso=state.sim_time_iso,
            outdoor_temp_c=state.outdoor_temp_c,
            outdoor_humidity_pct=state.outdoor_humidity_pct,
            solar_irradiance_w_m2=state.solar_irradiance_w_m2,
            electricity_price_per_kwh=tariff,
            grid_carbon_kg_per_kwh=carbon_factor,
            total_energy_kwh=state.total_energy_kwh,
            total_cost_usd=total_cost,
            total_carbon_kg=total_carbon,
            predicted_next_energy_kwh=predicted_energy,
            baseline_energy_kwh=base_state.total_energy_kwh,
            energy_savings_pct=savings_pct,
            avg_indoor_temp_c=state.avg_indoor_temp_c,
            total_occupancy=state.total_occupancy,
            hvac_operational_status=hvac_status,
            comfort_violations_count=violations,
            waste_alerts=waste_alerts[:5],
            anomaly_alerts=anomaly_alerts,
            zones=zones_out,
            latest_decisions=decisions_out,
        )
        self._latest_state_out = out_state
        return out_state

    async def get_current_state(self) -> SimulationStateOut:
        async with self._lock:
            if self._latest_state_out is None:
                return self.initialize()
            return self._latest_state_out

    async def step_once(self) -> SimulationStateOut:
        async with self._lock:
            db = SessionLocal()
            try:
                out = self._execute_one_step_sync(db)
            finally:
                db.close()
        await ws_manager.broadcast_json(out.model_dump())
        return out

    async def start(self) -> SimulationStateOut:
        async with self._lock:
            self._status = "running"
            if self._latest_state_out:
                self._latest_state_out.status = "running"
            if self._task is None or self._task.done():
                self._task = asyncio.create_task(self._run_loop())
            state = self._latest_state_out or self.initialize()
        await ws_manager.broadcast_json(state.model_dump())
        return state

    async def pause(self) -> SimulationStateOut:
        async with self._lock:
            self._status = "paused"
            if self._latest_state_out:
                self._latest_state_out.status = "paused"
            state = self._latest_state_out or self.initialize()
        await ws_manager.broadcast_json(state.model_dump())
        return state

    async def resume(self) -> SimulationStateOut:
        return await self.start()

    async def reset(self, warmup_steps: int = 8) -> SimulationStateOut:
        async with self._lock:
            self._status = "paused"
            db = SessionLocal()
            try:
                self._create_or_reset_run(db, warmup_steps=warmup_steps)
                state = self._latest_state_out
            finally:
                db.close()
        assert state is not None
        await ws_manager.broadcast_json(state.model_dump())
        return state

    async def update_config(
        self,
        building_code: Optional[str] = None,
        simulator_type: Optional[str] = None,
        scenario: Optional[str] = None,
        controller_type: Optional[str] = None,
        speed: Optional[int] = None,
        occupancy_multiplier: Optional[float] = None,
        manual_setpoint_c: Optional[float] = None,
        seed: Optional[int] = None,
        tariff_per_kwh: Optional[float] = None,
        carbon_factor_kg_per_kwh: Optional[float] = None,
        comfort_min_c: Optional[float] = None,
        comfort_max_c: Optional[float] = None,
    ) -> SimulationStateOut:
        needs_reset = False
        async with self._lock:
            if building_code and building_code != self._building_code:
                self._building_code = building_code
                needs_reset = True
            if simulator_type and simulator_type != self._simulator_type:
                self._simulator_type = simulator_type
                needs_reset = True
            if scenario and scenario != self._scenario:
                self._scenario = scenario
                if isinstance(self._sim, LocalThermalSimulator):
                    self._sim._scenario = scenario  # noqa: SLF001
                    self._baseline_sim._scenario = scenario  # noqa: SLF001
            if controller_type:
                self._controller_type = controller_type
            if speed is not None:
                self._speed = speed
            if occupancy_multiplier is not None:
                self._occupancy_multiplier = occupancy_multiplier
                if isinstance(self._sim, LocalThermalSimulator):
                    self._sim._occupancy_multiplier = occupancy_multiplier  # noqa: SLF001
                    self._baseline_sim._occupancy_multiplier = occupancy_multiplier  # noqa: SLF001
            if manual_setpoint_c is not None:
                self._manual_setpoint_c = manual_setpoint_c
            if tariff_per_kwh is not None:
                self._settings.DEFAULT_TARIFF_PER_KWH = float(tariff_per_kwh)
            if carbon_factor_kg_per_kwh is not None:
                self._settings.GRID_CARBON_KG_PER_KWH = float(carbon_factor_kg_per_kwh)
            if comfort_min_c is not None and comfort_max_c is not None and comfort_min_c < comfort_max_c:
                self._settings.COMFORT_MIN_C = float(comfort_min_c)
                self._settings.COMFORT_MAX_C = float(comfort_max_c)
            if seed is not None and seed != self._seed:
                self._seed = seed
                needs_reset = True

            if needs_reset:
                db = SessionLocal()
                try:
                    self._create_or_reset_run(db, warmup_steps=8)
                finally:
                    db.close()
            elif self._latest_state_out:
                self._latest_state_out.scenario = self._scenario
                self._latest_state_out.controller_type = self._controller_type
                self._latest_state_out.speed = self._speed
                self._latest_state_out.status = self._status  # type: ignore[assignment]

            state = self._latest_state_out
        assert state is not None
        await ws_manager.broadcast_json(state.model_dump())
        return state

    async def _run_loop(self) -> None:
        logger.info("Live simulation background loop started.")
        try:
            while True:
                if self._status == "running":
                    await self.step_once()
                    interval = max(0.25, 2.5 / max(1, self._speed))
                    await asyncio.sleep(interval)
                else:
                    await asyncio.sleep(0.4)
        except asyncio.CancelledError:
            logger.info("Live simulation background loop cancelled.")

    async def shutdown(self) -> None:
        if self._task and not self._task.done():
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass


orchestrator = SimulationOrchestrator()
