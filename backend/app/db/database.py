from __future__ import annotations

import os
from threading import Lock

from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.config import settings

# Handle SQLite vs PostgreSQL differently
if settings.DATABASE_URL.startswith("sqlite"):
    database_url = settings.DATABASE_URL
    if os.getenv("VERCEL"):
        database_url = "sqlite:////tmp/cycl.db"
    engine = create_engine(
        database_url,
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
        echo=False,
    )
else:
    engine = create_engine(settings.DATABASE_URL, echo=False)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()
_initialization_lock = Lock()
_initialized = False


def get_db():
    """Dependency for database sessions."""
    ensure_db_initialized()
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    """Initialize database tables using SQLAlchemy ORM.
    
    This function creates all tables defined in models.py if they don't exist.
    Should be called during application startup.
    """
    # Import models to register them with Base
    from app.db import models  # noqa: F401
    
    Base.metadata.create_all(bind=engine)

    # Ephemeral deployments may start with an empty SQLite database.
    # Seed the canonical reviewed template artifact once on startup.
    from app.db.models import WorkoutTemplate

    db = SessionLocal()
    try:
        has_hiit_60 = (
            db.query(WorkoutTemplate)
            .filter(
                WorkoutTemplate.workout_type == "HIIT",
                WorkoutTemplate.duration_minutes == 60,
            )
            .count()
            > 0
        )
        if not has_hiit_60:
            from app.scripts.seed_templates import seed_templates

            seed_templates()
    finally:
        db.close()


def ensure_db_initialized() -> None:
    """Initialize and seed the database on the first request if needed."""
    global _initialized

    if _initialized:
        return

    with _initialization_lock:
        if _initialized:
            return
        init_db()
        _initialized = True
