import logging
from typing import Generator

from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings

logger = logging.getLogger(__name__)


def _build_engine() -> tuple[Engine, str]:
    settings = get_settings()
    primary_url = settings.DATABASE_URL

    if primary_url.startswith("postgresql"):
        try:
            engine = create_engine(
                primary_url,
                pool_pre_ping=True,
                connect_args={"connect_timeout": 3},
            )
            with engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            logger.info("Connected to primary PostgreSQL database.")
            return engine, "postgresql"
        except Exception as exc:
            if settings.APP_ENV == "production":
                logger.error("PostgreSQL connection failed in production: %s", exc)
                raise
            logger.warning(
                "PostgreSQL unavailable locally (%s). Falling back to SQLite development store at %s",
                exc,
                settings.SQLITE_FALLBACK_URL,
            )

    fallback_url = settings.SQLITE_FALLBACK_URL if primary_url.startswith("postgresql") else primary_url
    connect_args = {"check_same_thread": False} if fallback_url.startswith("sqlite") else {}
    engine = create_engine(fallback_url, connect_args=connect_args, pool_pre_ping=True)
    dialect = "sqlite" if fallback_url.startswith("sqlite") else "postgresql"
    return engine, dialect


engine, active_db_dialect = _build_engine()
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db() -> Generator[Session, None, None]:
    """Yield a database session and ensure closure after request."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
