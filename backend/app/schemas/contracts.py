"""Pydantic v2 API contracts for Smart E3mar."""

from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, Field


SimulatorType = Literal["local_rc_demo", "boptest"]
ControllerType = Literal["rule_based", "mpc", "rl_ppo", "manual"]
ScenarioType = Literal[
    "normal_weather",
    "hot_weather",
    "cold_weather",
    "high_occupancy",
    "low_occupancy",
    "unexpected_temp_change",
    "high_energy_demand",
]
PredictionTarget = Literal["energy_kwh", "indoor_temp_c"]
ModelType = Literal["linear_regression", "random_forest", "xgboost", "lstm"]


class WindowSpec(BaseModel):
    wall: Literal["north", "south", "east", "west"]
    offset: float
    width: float
    height: float = 1.6


class DoorSpec(BaseModel):
    wall: Literal["north", "south", "east", "west"]
    offset: float
    width: float = 1.1


class SensorSpec(BaseModel):
    id: str
    kind: Literal["temp_humidity", "occupancy", "power_meter"]
    position: List[float]  # [x, y, z] relative to building origin


class ZoneGeometry(BaseModel):
    x: float
    y: float
    z: float
    width: float
    height: float
    depth: float
    windows: List[WindowSpec] = Field(default_factory=list)
    doors: List[DoorSpec] = Field(default_factory=list)
    sensors: List[SensorSpec] = Field(default_factory=list)
    adjacent_zones: List[str] = Field(default_factory=list)


class ZoneSummary(BaseModel):
    code: str
    name: str
    floor: int
    zone_type: str
    area_m2: float
    max_occupancy: int
    geometry: ZoneGeometry


class BuildingOut(BaseModel):
    id: int
    code: str
    name: str
    description: str
    floors: int
    total_area_m2: float
    climate_zone: str
    is_unseen_test: bool
    config_json: Dict[str, Any] = Field(default_factory=dict)
    zones: List[ZoneSummary] = Field(default_factory=list)


class ZoneLiveState(BaseModel):
    zone_code: str
    name: str
    floor: int
    zone_type: str
    current_temp_c: float
    predicted_temp_c: Optional[float] = None
    humidity_pct: float
    occupancy: int
    max_occupancy: int
    energy_kwh: float
    hvac_power_kw: float
    hvac_mode: str  # cooling | heating | eco_vent | off
    setpoint_c: float
    comfort_status: Literal["cool", "comfortable", "warning", "critical"]
    ai_recommendation: Optional[str] = None
    waste_detected: bool = False


class ControlActionOut(BaseModel):
    zone_code: str
    controller_type: str
    recommended_setpoint_c: float
    hvac_mode: str
    expected_energy_kwh: float
    expected_savings_pct: Optional[float] = None
    expected_comfort_impact: str
    explanation: Dict[str, Any]


class SimulationStateOut(BaseModel):
    run_id: int
    building_code: str
    simulator_type: str
    data_source_label: str
    status: Literal["running", "paused", "stopped"]
    speed: int
    scenario: str
    controller_type: str
    step_index: int
    sim_time_iso: str
    outdoor_temp_c: float
    outdoor_humidity_pct: float
    solar_irradiance_w_m2: float
    electricity_price_per_kwh: float
    grid_carbon_kg_per_kwh: float = 0.42
    total_energy_kwh: float
    total_cost_usd: float = 0.0
    total_carbon_kg: float = 0.0
    predicted_next_energy_kwh: Optional[float] = None
    baseline_energy_kwh: float
    energy_savings_pct: Optional[float] = None
    avg_indoor_temp_c: float
    total_occupancy: int
    hvac_operational_status: str
    comfort_violations_count: int
    waste_alerts: List[str] = Field(default_factory=list)
    anomaly_alerts: List[Dict[str, Any]] = Field(default_factory=list)
    zones: List[ZoneLiveState] = Field(default_factory=list)
    latest_decisions: List[ControlActionOut] = Field(default_factory=list)


class SimulationControlRequest(BaseModel):
    building_code: Optional[str] = None
    simulator_type: Optional[SimulatorType] = None
    scenario: Optional[ScenarioType] = None
    controller_type: Optional[ControllerType] = None
    speed: Optional[int] = Field(default=None, ge=1, le=20)
    occupancy_multiplier: Optional[float] = Field(default=None, ge=0.0, le=2.5)
    manual_setpoint_c: Optional[float] = Field(default=None, ge=16.0, le=29.0)
    seed: Optional[int] = None
    tariff_per_kwh: Optional[float] = Field(default=None, ge=0.0, le=5.0)
    carbon_factor_kg_per_kwh: Optional[float] = Field(default=None, ge=0.0, le=5.0)
    comfort_min_c: Optional[float] = Field(default=None, ge=16.0, le=26.0)
    comfort_max_c: Optional[float] = Field(default=None, ge=18.0, le=30.0)


class TrainPredictionRequest(BaseModel):
    building_code: str = "nexus_hq"
    target: PredictionTarget = "energy_kwh"
    horizon_minutes: int = Field(default=60, pattern="^(15|60|360|1440)$") if False else 60
    model_types: List[ModelType] = Field(
        default_factory=lambda: ["linear_regression", "random_forest", "xgboost"]
    )
    days: int = Field(default=30, ge=7, le=90)
    seed: int = 42


class ForecastRequest(BaseModel):
    building_code: str = "nexus_hq"
    target: PredictionTarget = "energy_kwh"
    horizon_minutes: int = 60
    model_id: Optional[int] = None


class OptimizationRecommendRequest(BaseModel):
    building_code: str = "nexus_hq"
    controller_type: ControllerType = "mpc"
    zone_code: Optional[str] = None
    horizon_steps: int = Field(default=4, ge=1, le=12)


class ExperimentRunRequest(BaseModel):
    experiment_code: Literal[
        "EXP-1", "EXP-2", "EXP-3", "EXP-4", "EXP-5", "EXP-6", "EXP-7", "EXP-8", "EXP-9", "EXP-10", "EXP-11", "EXP-12", "EXP-13", "EXP-14", "EXP-15", "EXP-16"
    ]
    building_code: str = "nexus_hq"
    unseen_building_code: str = "meridian_annex"
    steps: int = Field(default=48, ge=12, le=288)
    horizon_hours: int = Field(default=1, ge=1, le=24)
    seed: int = 42
    seeds: Optional[List[int]] = None
    tariff_per_kwh: Optional[float] = Field(default=None, ge=0.0, le=5.0)
    carbon_factor_kg_per_kwh: Optional[float] = Field(default=None, ge=0.0, le=5.0)


class WhatIfRequest(BaseModel):
    building_code: str = "nexus_hq"
    controller_type: ControllerType = "mpc"
    scenario: ScenarioType = "normal_weather"
    steps: int = Field(default=48, ge=12, le=288)
    seed: int = 42
    occupancy_multiplier: float = Field(default=1.0, ge=0.0, le=2.5)
    tariff_per_kwh: float = Field(default=0.18, ge=0.0, le=5.0)
    carbon_factor_kg_per_kwh: float = Field(default=0.42, ge=0.0, le=5.0)
    comfort_min_c: float = Field(default=20.5, ge=16.0, le=26.0)
    comfort_max_c: float = Field(default=24.5, ge=18.0, le=30.0)


class BuildingGenerateRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=80)
    floors: int = Field(default=3, ge=1, le=10)
    rooms_per_floor: int = Field(default=6, ge=2, le=12)
    total_area_m2: float = Field(default=900.0, ge=80.0, le=50000.0)
    floor_height: float = Field(default=3.5, ge=2.8, le=6.0)
    climate_zone: str = Field(default="4A Mixed-Humid", max_length=40)
    glazing_u_value: float = Field(default=1.8, ge=0.8, le=4.5)
    occupancy_density_m2_per_person: float = Field(default=12.0, ge=4.0, le=50.0)
    is_unseen_test: bool = False
