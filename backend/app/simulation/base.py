"""Abstract building simulator interface and shared data structures."""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Dict, Optional


@dataclass
class HVACAction:
    """Control action applied to a single thermal zone."""
    setpoint_c: float = 22.0
    hvac_mode: str = "auto"  # auto | cooling | heating | eco_vent | off


@dataclass
class ZoneSimState:
    """Instantaneous physical state of one building zone."""
    zone_code: str
    name: str
    floor: int
    zone_type: str
    area_m2: float
    max_occupancy: int
    current_temp_c: float
    humidity_pct: float
    occupancy: int
    energy_kwh: float
    hvac_power_kw: float
    hvac_mode: str
    setpoint_c: float
    waste_detected: bool = False


@dataclass
class BuildingSimState:
    """Instantaneous physical state of the entire building."""
    building_code: str
    simulator_type: str
    data_source_label: str
    step_index: int
    sim_time_iso: str
    outdoor_temp_c: float
    outdoor_humidity_pct: float
    solar_irradiance_w_m2: float
    electricity_price_per_kwh: float
    total_energy_kwh: float
    avg_indoor_temp_c: float
    total_occupancy: int
    zones: Dict[str, ZoneSimState] = field(default_factory=dict)


@dataclass
class SimulatorMetadata:
    """Describes simulator capabilities, fidelity, and provenance."""
    simulator_type: str
    display_name: str
    is_validated_physics: bool
    description: str
    available: bool = True
    details: Dict[str, Any] = field(default_factory=dict)


class BaseBuildingSimulator(ABC):
    """Common interface implemented by LocalThermalSimulator and BOPTESTAdapter."""

    @abstractmethod
    def get_metadata(self) -> SimulatorMetadata:
        """Return simulator provenance and availability metadata."""

    @abstractmethod
    def reset(
        self,
        building_config: Dict[str, Any],
        scenario: str = "normal_weather",
        seed: int = 42,
        occupancy_multiplier: float = 1.0,
    ) -> BuildingSimState:
        """Reset simulation state to t=0 for the specified building and scenario."""

    @abstractmethod
    def step(
        self,
        actions: Optional[Dict[str, HVACAction]] = None,
        dt_seconds: int = 900,
    ) -> BuildingSimState:
        """Advance physical simulation by dt_seconds under the given HVAC actions."""

    @abstractmethod
    def get_state(self) -> BuildingSimState:
        """Return the current simulation state without advancing time."""
