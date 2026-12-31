"""Database engine and session management supporting SQLite and PostgreSQL."""

from typing import Generator
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker, Session

from app.core.config import get_settings

settings = get_settings()

connect_args = {}
if settings.DATABASE_URL.startswith("sqlite"):
    connect_args["check_same_thread"] = False

engine = create_engine(
    settings.DATABASE_URL,
    connect_args=connect_args,
    pool_pre_ping=True,
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency yielding a scoped SQLAlchemy session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    """Create database tables if they do not exist."""
    from sqlalchemy import text
    from app.models import entities  # noqa: F401

    Base.metadata.create_all(bind=engine)
    # Lightweight SQLite migration for new columns (no Alembic in this project).
    if settings.DATABASE_URL.startswith("sqlite"):
        with engine.begin() as conn:
            cols = {row[1] for row in conn.execute(text("PRAGMA table_info(trained_models)"))}
            if "is_promoted" not in cols:
                conn.execute(text("ALTER TABLE trained_models ADD COLUMN is_promoted BOOLEAN NOT NULL DEFAULT 0"))
            ecols = {row[1] for row in conn.execute(text("PRAGMA table_info(experiment_runs)"))}
            if "artifact_path" not in ecols:
                conn.execute(text("ALTER TABLE experiment_runs ADD COLUMN artifact_path VARCHAR(256)"))
