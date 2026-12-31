"""Application configuration via environment variables."""

from functools import lru_cache
from pathlib import Path
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Central configuration for Smart E3mar."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "Smart E3mar"
    APP_ENV: str = "development"
    DEBUG: bool = True
    API_PREFIX: str = "/api/v1"

    DATABASE_URL: str = "sqlite:///./smart_e3mar.db"

    DEFAULT_SIMULATOR: str = "local_rc_demo"
    BOPTEST_URL: str = "http://127.0.0.1:5000"
    BOPTEST_TESTCASE: str = "bestest_air"
    BOPTEST_TIMEOUT_SECONDS: float = 60.0

    DEFAULT_RANDOM_SEED: int = 42
    ARTIFACTS_DIR: Path = Path("./artifacts")
    DATA_DIR: Path = Path("./data")

    CORS_ORIGINS: List[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
    ]

    # Thermal comfort & HVAC operating limits (ASHRAE 55 aligned office band)
    COMFORT_MIN_C: float = 20.5
    COMFORT_MAX_C: float = 24.5
    HVAC_SETPOINT_MIN_C: float = 17.0
    HVAC_SETPOINT_MAX_C: float = 28.0
    SIM_STEP_SECONDS: int = 900  # 15-minute physical simulation timestep

    # Cost/carbon reporting (configurable for what-if analysis)
    GRID_CARBON_KG_PER_KWH: float = 0.42
    DEFAULT_TARIFF_PER_KWH: float = 0.18


@lru_cache
def get_settings() -> Settings:
    """Return cached application settings and ensure directories exist."""
    settings = Settings()
    settings.ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
    settings.DATA_DIR.mkdir(parents=True, exist_ok=True)
    return settings
