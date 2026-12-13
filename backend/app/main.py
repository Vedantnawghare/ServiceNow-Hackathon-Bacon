from contextlib import asynccontextmanager
import logging
import os

# Ensure pure-Python SQLAlchemy fallback when Windows App Control blocks Cython extensions
os.environ.setdefault("DISABLE_SQLALCHEMY_CEXT", "1")

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.router import api_router
from app.core.config import get_settings
from app.database.base import Base
from app.database.seed import seed_demo_database
from app.database.session import SessionLocal, engine
import app.models  # noqa: F401

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    settings = get_settings()
    Base.metadata.create_all(bind=engine)
    if settings.DEMO_MODE:
        db = SessionLocal()
        try:
            res = seed_demo_database(db, force=False)
            logger.info("BEACON startup seed check: %s", res)
        finally:
            db.close()
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="BEACON — Student Wellbeing Early Warning API",
        version="1.0.0",
        description=(
            "Explainable, consent-first early warning platform with ServiceNow wellbeing case workflow integration."
        ),
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(api_router)
    return app


app = create_app()
