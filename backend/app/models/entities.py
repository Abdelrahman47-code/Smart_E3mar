"""SQLAlchemy ORM models for Smart E3mar."""

from datetime import datetime, timezone
from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    JSON,
    String,
    Text,
)
from sqlalchemy.orm import relationship

from app.database.session import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Building(Base):
    """Configurable commercial building entity."""

    __tablename__ = "buildings"

    id = Column(Integer, primary_key=True, index=True)
    code = Column(String(64), unique=True, nullable=False, index=True)
    name = Column(String(128), nullable=False)
    description = Column(Text, default="")
    floors = Column(Integer, nullable=False, default=3)
    total_area_m2 = Column(Float, nullable=False)
    climate_zone = Column(String(64), nullable=False, default="4A Mixed-Humid")
    is_unseen_test = Column(Boolean, default=False, nullable=False)
    config_json = Column(JSON, nullable=False, default=dict)
    created_at = Column(DateTime(timezone=True), default=utcnow)

    zones = relationship("Zone", back_populates="building", cascade="all, delete-orphan")
    simulation_runs = relationship("SimulationRun", back_populates="building")


class Zone(Base):
    """Individual building zone / room with thermal & 3D geometry parameters."""

    __tablename__ = "zones"

    id = Column(Integer, primary_key=True, index=True)
    building_id = Column(Integer, ForeignKey("buildings.id", ondelete="CASCADE"), nullable=False)
    code = Column(String(64), nullable=False, index=True)
    name = Column(String(128), nullable=False)
    floor = Column(Integer, nullable=False)
    zone_type = Column(String(64), nullable=False)  # office, meeting, hallway, reception, conference, hvac_plant
    area_m2 = Column(Float, nullable=False)
    max_occupancy = Column(Integer, nullable=False, default=10)
    thermal_capacitance_kj_k = Column(Float, nullable=False, default=1800.0)
    thermal_resistance_k_kw = Column(Float, nullable=False, default=6.5)
    geometry_json = Column(JSON, nullable=False, default=dict)

    building = relationship("Building", back_populates="zones")


class SimulationRun(Base):
    """Tracks a live or batch simulation session."""

    __tablename__ = "simulation_runs"

    id = Column(Integer, primary_key=True, index=True)
    building_id = Column(Integer, ForeignKey("buildings.id"), nullable=False)
    simulator_type = Column(String(64), nullable=False, default="local_rc_demo")
    scenario = Column(String(64), nullable=False, default="normal_weather")
    controller_type = Column(String(64), nullable=False, default="rule_based")
    speed = Column(Integer, nullable=False, default=1)
    status = Column(String(32), nullable=False, default="paused")
    seed = Column(Integer, nullable=False, default=42)
    step_count = Column(Integer, nullable=False, default=0)
    summary_metrics_json = Column(JSON, nullable=False, default=dict)
    started_at = Column(DateTime(timezone=True), default=utcnow)
    ended_at = Column(DateTime(timezone=True), nullable=True)

    building = relationship("Building", back_populates="simulation_runs")
    telemetry = relationship("TelemetryRecord", back_populates="run", cascade="all, delete-orphan")


class TelemetryRecord(Base):
    """Time-series telemetry recorded from simulator (building-wide or per-zone)."""

    __tablename__ = "telemetry_records"

    id = Column(Integer, primary_key=True, index=True)
    run_id = Column(Integer, ForeignKey("simulation_runs.id", ondelete="CASCADE"), nullable=False, index=True)
    zone_code = Column(String(64), nullable=True, index=True)  # None = building aggregate
    step_index = Column(Integer, nullable=False, index=True)
    sim_time_iso = Column(String(64), nullable=False)
    indoor_temp_c = Column(Float, nullable=False)
    outdoor_temp_c = Column(Float, nullable=False)
    humidity_pct = Column(Float, nullable=False)
    occupancy = Column(Integer, nullable=False, default=0)
    energy_kwh = Column(Float, nullable=False)
    hvac_power_kw = Column(Float, nullable=False)
    hvac_mode = Column(String(32), nullable=False)
    setpoint_c = Column(Float, nullable=False)
    predicted_temp_c = Column(Float, nullable=True)
    predicted_energy_kwh = Column(Float, nullable=True)
    data_source = Column(String(64), nullable=False, default="simulated_local_rc")

    run = relationship("SimulationRun", back_populates="telemetry")


class TrainedModelRecord(Base):
    """Persisted metadata and evaluation metrics for trained predictive models."""

    __tablename__ = "trained_models"

    id = Column(Integer, primary_key=True, index=True)
    building_code = Column(String(64), nullable=False, index=True)
    target = Column(String(64), nullable=False)  # energy_kwh | indoor_temp_c
    horizon_minutes = Column(Integer, nullable=False)
    model_type = Column(String(64), nullable=False)
    dataset_source = Column(String(128), nullable=False)
    seed = Column(Integer, nullable=False, default=42)
    train_samples = Column(Integer, nullable=False)
    val_samples = Column(Integer, nullable=False)
    test_samples = Column(Integer, nullable=False)
    metrics_json = Column(JSON, nullable=False)
    feature_names_json = Column(JSON, nullable=False)
    artifact_path = Column(String(256), nullable=False)
    is_promoted = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow)


class ControlDecisionRecord(Base):
    """Audit trail for prescriptive HVAC optimization decisions and explanations."""

    __tablename__ = "control_decisions"

    id = Column(Integer, primary_key=True, index=True)
    run_id = Column(Integer, ForeignKey("simulation_runs.id", ondelete="CASCADE"), nullable=False, index=True)
    step_index = Column(Integer, nullable=False)
    sim_time_iso = Column(String(64), nullable=False)
    zone_code = Column(String(64), nullable=False)
    controller_type = Column(String(64), nullable=False)
    recommended_setpoint_c = Column(Float, nullable=False)
    hvac_mode = Column(String(32), nullable=False)
    expected_energy_kwh = Column(Float, nullable=False)
    expected_savings_pct = Column(Float, nullable=True)
    expected_comfort_impact = Column(String(128), nullable=False)
    explanation_json = Column(JSON, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow)


class ExperimentRun(Base):
    """Persisted scientific experiment configurations and reproducible outcomes."""

    __tablename__ = "experiment_runs"

    id = Column(Integer, primary_key=True, index=True)
    experiment_code = Column(String(32), nullable=False, index=True)
    name = Column(String(128), nullable=False)
    building_code = Column(String(64), nullable=False)
    seed = Column(Integer, nullable=False, default=42)
    status = Column(String(32), nullable=False, default="completed")
    config_json = Column(JSON, nullable=False)
    results_json = Column(JSON, nullable=False)
    artifact_path = Column(String(256), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)
