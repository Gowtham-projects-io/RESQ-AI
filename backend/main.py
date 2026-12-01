"""FastAPI entrypoint for RESQ-AI."""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from backend.api.routes import router as api_router
from backend.config import get_settings
from backend.database import init_db
from backend.geospatial import get_cma_service
from backend.models import get_model_manager


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger("resq-ai")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Initialize SQLite schema, CMA boundary check, and lazy model registry."""
    settings = get_settings()
    init_db(settings.sqlite_db_path)
    get_cma_service()
    get_model_manager()
    logger.info("RESQ-AI backend initialized (positioning=%s)", settings.positioning_system)
    yield


def create_app() -> FastAPI:
    """Create and configure the RESQ-AI FastAPI application."""
    settings = get_settings()
    app = FastAPI(
        title="RESQ-AI Disaster Assessment & Emergency Response API",
        description="Deep Learning + Chennai CMA GIS + NavIC-Only Positioning + 5-Agent LangGraph Decision Support",
        version="1.0.0",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list(),
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.exception_handler(Exception)
    async def safe_exception_handler(_request: Request, exc: Exception) -> JSONResponse:
        logger.exception("Unhandled error: %s", type(exc).__name__)
        return JSONResponse(
            status_code=500,
            content={"detail": "An internal processing error occurred."},
        )

    app.include_router(api_router)
    settings.output_dir.mkdir(parents=True, exist_ok=True)
    app.mount("/outputs", StaticFiles(directory=str(settings.output_dir)), name="outputs")
    return app


app = create_app()
