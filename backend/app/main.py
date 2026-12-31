"""FastAPI application entry point for Smart E3mar."""

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import health_check, router
from app.core.config import get_settings
from app.core.logging import logger
from app.database.session import SessionLocal, init_db
from app.services.seed_db import seed_buildings
from app.services.simulation_service import orchestrator

settings = get_settings()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Initialize DB, seed configurable buildings, and warm up initial simulation state."""
    logger.info("Starting %s backend...", settings.APP_NAME)
    init_db()
    db = SessionLocal()
    try:
        seed_buildings(db)
    finally:
        db.close()

    orchestrator.initialize(warmup_steps=16)
    yield
    await orchestrator.shutdown()
    logger.info("%s backend shut down cleanly.", settings.APP_NAME)


app = FastAPI(
    title=settings.APP_NAME,
    version="1.0.0",
    description="Intelligent, Explainable and Adaptive Smart Building Energy Optimization Platform",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router, prefix=settings.API_PREFIX)


@app.get("/health", include_in_schema=False)
def root_health_check():
    """Root-level health alias so direct checks on port 8000 work without the API prefix."""
    return health_check()


# Mount WebSocket route at root /ws/simulation as well as /api/v1/ws/simulation for convenience
from app.api.routes import simulation_websocket  # noqa: E402
app.add_api_websocket_route("/ws/simulation", simulation_websocket)
