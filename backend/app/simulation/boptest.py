"""BOPTEST REST simulator adapter implementing BaseBuildingSimulator.

Connects to an external BOPTEST service (https://ibpsa.github.io/project1-boptest/)
when available at settings.BOPTEST_URL. Falls back gracefully if the external
container/server is not running.
"""

from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional
import httpx

from app.core.config import get_settings
from app.core.logging import logger
from app.simulation.base import (
    BaseBuildingSimulator,
    BuildingSimState,
    HVACAction,
    SimulatorMetadata,
    ZoneSimState,
)


class BOPTESTAdapter(BaseBuildingSimulator):
    """HTTP adapter for IBPSA Project 1 BOPTEST building testcases."""

    DATA_SOURCE_LABEL = "BOPTEST Physics Engine (External REST)"

    _RETRYABLE = (httpx.TimeoutException, httpx.TransportError)

    def __init__(self, base_url: Optional[str] = None, testcase: Optional[str] = None) -> None:
        settings = get_settings()
        self.base_url = (base_url or settings.BOPTEST_URL).rstrip("/")
        self.testcase = testcase or settings.BOPTEST_TESTCASE
        self.timeout_seconds = float(settings.BOPTEST_TIMEOUT_SECONDS)
        self._testid: Optional[str] = None
        self._building_config: Dict[str, Any] = {}
        self._step_index = 0
        self._sim_time = datetime(2026, 6, 15, 7, 0, tzinfo=timezone.utc)
        self._state: Optional[BuildingSimState] = None
        self._dt_hours = 0.25

    def _request(
        self,
        method: str,
        path: str,
        retries: int = 2,
        **kwargs: Any,
    ) -> httpx.Response:
        """Send a BOPTEST request with bounded retries for slow/remote services."""
        last_error: Optional[Exception] = None
        for attempt in range(retries + 1):
            try:
                with httpx.Client(timeout=self.timeout_seconds) as client:
                    response = client.request(method, f"{self.base_url}{path}", **kwargs)
                    response.raise_for_status()
                    return response
            except self._RETRYABLE as exc:
                last_error = exc
                if attempt < retries:
                    logger.warning(
                        "BOPTEST %s %s failed (%s); retry %d/%d",
                        method,
                        path,
                        exc,
                        attempt + 1,
                        retries,
                    )
        assert last_error is not None
        raise last_error

    def check_health(self) -> bool:
        """Check whether an external BOPTEST service is reachable."""
        try:
            with httpx.Client(timeout=min(self.timeout_seconds, 5.0)) as client:
                resp = client.get(f"{self.base_url}/testcases")
                return resp.status_code == 200
        except Exception:
            return False

    def get_metadata(self) -> SimulatorMetadata:
        available = self.check_health()
        return SimulatorMetadata(
            simulator_type="boptest",
            display_name=self.DATA_SOURCE_LABEL,
            is_validated_physics=True,
            description=(
                "IBPSA Project 1 BOPTEST Modelica/FMU benchmark simulation interface. "
                "Requires an external BOPTEST REST server."
            ),
            available=available,
            details={"url": self.base_url, "testcase": self.testcase},
        )

    def reset(
        self,
        building_config: Dict[str, Any],
        scenario: str = "normal_weather",
        seed: int = 42,
        occupancy_multiplier: float = 1.0,
    ) -> BuildingSimState:
        self._building_config = building_config
        self._step_index = 0
        self._dt_hours = 0.25
        # BOPTEST start_time=0 corresponds to January 1 00:00 (winter heating season)
        self._sim_time = datetime(2026, 1, 1, 0, 0, tzinfo=timezone.utc)

        if self._testid is None:
            sel = self._request("POST", f"/testcases/{self.testcase}/select", retries=2)
            self._testid = sel.json()["testid"]
        init_resp = self._request(
            "PUT",
            f"/initialize/{self._testid}",
            retries=2,
            json={"start_time": 0, "warmup_period": 0},
        )
        payload = init_resp.json().get("payload", {})
        if "time" in payload:
            self._sim_time = datetime(2026, 1, 1, 0, 0, tzinfo=timezone.utc) + timedelta(seconds=float(payload["time"]))

        self._state = self._map_payload_to_state(payload)
        return self._state

    def step(
        self,
        actions: Optional[Dict[str, HVACAction]] = None,
        dt_seconds: int = 900,
    ) -> BuildingSimState:
        if not self._testid:
            raise RuntimeError("BOPTEST adapter not initialized. Call reset() first.")

        self._step_index += 1
        self._dt_hours = dt_seconds / 3600.0
        self._sim_time += timedelta(seconds=dt_seconds)

        # Map average requested setpoint to the active BOPTEST zone temperature
        # override. Only one override is used per testcase so that the
        # controller decision (the setpoint) actually drives the physics.
        avg_sp = 22.0
        if actions:
            avg_sp = sum(a.setpoint_c for a in actions.values()) / len(actions)
        setpoint_k = avg_sp + 273.15

        if self.testcase == "bestest_air":
            # Electric FCU: override both heating and cooling setpoints with a 2K deadband
            # so the zone tracks the controller target without fighting the default band.
            u = {
                "con_oveTSetHea_u": setpoint_k,
                "con_oveTSetHea_activate": 1,
                "con_oveTSetCoo_u": setpoint_k + 2.5,
                "con_oveTSetCoo_activate": 1,
            }
        else:
            # Heat-pump testcase: zone setpoint override; leave the compressor
            # and auxiliary actuators under BOPTEST's embedded control.
            u = {
                "oveTSet_u": setpoint_k,
                "oveTSet_activate": 1,
                "oveHeaPumY_activate": 0,
                "oveFan_activate": 0,
                "ovePum_activate": 0,
            }
        self._request(
            "PUT",
            f"/step/{self._testid}",
            retries=1,
            json={"step": dt_seconds},
        )
        adv = self._request("POST", f"/advance/{self._testid}", retries=2, json=u)
        payload = adv.json().get("payload", {})

        self._state = self._map_payload_to_state(payload)
        return self._state

    def get_state(self) -> BuildingSimState:
        if self._state is None:
            raise RuntimeError("BOPTEST adapter has no state yet.")
        return self._state

    def close(self) -> None:
        """Release the BOPTEST worker/test when the experiment is finished."""
        if not self._testid:
            return
        try:
            self._request("PUT", f"/stop/{self._testid}", retries=0)
            logger.debug("BOPTEST test %s stopped", self._testid)
        except Exception as exc:
            logger.debug("Could not stop BOPTEST test %s: %s", self._testid, exc)
        finally:
            self._testid = None

    def _map_payload_to_state(self, payload: Dict[str, Any]) -> BuildingSimState:
        """Map BOPTEST Kelvin/Watt measurements onto Smart E3mar building/zone state."""
        if self.testcase == "bestest_air":
            t_zone_k = float(payload.get("zon_reaTRooAir_y", 293.15))
            t_out_k = float(payload.get("zon_weaSta_reaWeaTDryBul_y", 293.15))
            solar = float(payload.get("zon_weaSta_reaWeaHGloHor_y", 320.0))
            power_w = sum(
                float(payload.get(key, 0.0))
                for key in ("fcu_reaPHea_y", "fcu_reaPCoo_y", "fcu_reaPFan_y")
            )
        else:
            t_zone_k = float(payload.get("reaTZon_y", 295.15))
            t_out_k = float(payload.get("weaSta_reaWeaTDryBul_y", 293.15))
            solar = float(payload.get("weaSta_reaWeaHGloHor_y", 320.0))
            power_w = sum(
                float(payload.get(key, 0.0))
                for key in ("reaPHeaPum_y", "reaPPumEmi_y", "reaPFan_y")
            )
        t_zone_c = round(t_zone_k - 273.15, 2)
        t_out_c = round(t_out_k - 273.15, 2)
        power_w = max(0.0, power_w)
        energy_kwh = round((power_w / 1000.0) * self._dt_hours, 3)

        zones: Dict[str, ZoneSimState] = {}
        all_zones = self._building_config.get("zones", [])
        per_zone_kwh = energy_kwh / max(1, len(all_zones))
        for idx, z in enumerate(all_zones):
            zones[z["code"]] = ZoneSimState(
                zone_code=z["code"],
                name=z["name"],
                floor=int(z["floor"]),
                zone_type=z["zone_type"],
                area_m2=float(z["area_m2"]),
                max_occupancy=int(z["max_occupancy"]),
                current_temp_c=round(t_zone_c + (idx % 3 - 1) * 0.15, 2),
                humidity_pct=46.0,
                occupancy=max(0, int(z["max_occupancy"] * 0.5)),
                energy_kwh=round(per_zone_kwh, 3),
                hvac_power_kw=round(power_w / 1000.0 / max(1, len(all_zones)), 2),
                hvac_mode="auto",
                setpoint_c=22.0,
                waste_detected=False,
            )

        logger.debug("BOPTEST payload mapped: T_zone=%.2fC, P=%.1fW", t_zone_c, power_w)
        return BuildingSimState(
            building_code=self._building_config.get("code", "nexus_hq"),
            simulator_type="boptest",
            data_source_label=self.DATA_SOURCE_LABEL,
            step_index=self._step_index,
            sim_time_iso=self._sim_time.isoformat(),
            outdoor_temp_c=t_out_c,
            outdoor_humidity_pct=50.0,
            solar_irradiance_w_m2=solar,
            electricity_price_per_kwh=0.18,
            total_energy_kwh=energy_kwh,
            avg_indoor_temp_c=t_zone_c,
            total_occupancy=sum(zs.occupancy for zs in zones.values()),
            zones=zones,
        )
