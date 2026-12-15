from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.api.v1 import analytics, auth, interviews, processing, questions_answers, reports
from app.core.config import get_settings
from app.core.logging import configure_logging, get_logger
from app.database.base import Base
from app.database.seed import seed_demo_data
from app.database.session import SessionLocal, engine, get_db
import app.models  # noqa: F401
import app.workers.ml_worker  # noqa: F401 - register local event fallback handler

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    settings = get_settings()
    configure_logging(settings.log_level)
    logger.info("Starting %s in %s mode", settings.app_name, settings.app_env)
    # Create tables if running in local SQLite dev without explicit Alembic step
    if settings.database_url.startswith("sqlite"):
        Base.metadata.create_all(bind=engine)
    # Seed clearly labeled demo data when DB is reachable
    try:
        with SessionLocal() as db:
            seed_demo_data(db)
    except Exception as exc:
        logger.warning("Skipping demo seed on startup: %s", exc)
    yield
    logger.info("Shutting down %s", settings.app_name)


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title=settings.app_name,
        version="1.0.0",
        description="Event-driven AI Mock Interview & ML Evaluation Platform",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    prefix = settings.api_v1_prefix
    app.include_router(auth.router, prefix=prefix)
    app.include_router(interviews.router, prefix=prefix)
    app.include_router(questions_answers.router, prefix=prefix)
    app.include_router(processing.router, prefix=prefix)
    app.include_router(reports.router, prefix=prefix)
    app.include_router(analytics.router, prefix=prefix)

    @app.get("/health", tags=["Health"])
    def health_check() -> dict[str, str]:
        return {"status": "ok", "service": settings.app_name}

    @app.get("/ready", tags=["Health"])
    def readiness_check(db: Session = Depends(get_db)) -> dict[str, str]:
        db.execute(text("SELECT 1"))
        return {"status": "ready"}

    return app


app = create_app()
