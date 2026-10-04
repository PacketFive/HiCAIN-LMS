"""PacketFive LMS - FastAPI backend application."""

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

import uvicorn
from alembic import command
from alembic.config import Config
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.core.database import engine
from app.routes import auth, courses, progress, quizzes
from app.routes.admin import router as admin_router
from app.utils.logger import configure_logging, get_logger

log = get_logger(__name__)


def _run_migrations() -> None:
    """Run Alembic migrations to head on every startup (idempotent)."""
    alembic_cfg = Config("/app/alembic.ini")
    alembic_cfg.set_main_option("sqlalchemy.url", settings.database_url)
    command.upgrade(alembic_cfg, "head")
    log.info("Database migrations applied.")


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    configure_logging(settings.log_level)
    import asyncio
    await asyncio.get_event_loop().run_in_executor(None, _run_migrations)
    log.info("PacketFive LMS backend started on %s:%d", settings.host, settings.port)
    yield
    await engine.dispose()
    log.info("PacketFive LMS backend shut down.")


app = FastAPI(
    title="PacketFive LMS API",
    description=(
        "PacketFive LMS - open-source MOOC platform for AI/HPC education.\n\n"
        "Covers CUDA, ROCm, InfiniBand, RDMA/RoCE, OFED, Open MPI, and DOCA.\n\n"
        "All endpoints (except /auth/*) require a valid Bearer JWT."
    ),
    version="0.1.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    openapi_url="/api/openapi.json",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_url, settings.site_url],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

API_PREFIX = "/api/v1"
app.include_router(auth.router, prefix=API_PREFIX)
app.include_router(courses.router, prefix=API_PREFIX)
app.include_router(quizzes.router, prefix=API_PREFIX)
app.include_router(progress.router, prefix=API_PREFIX)
app.include_router(admin_router, prefix=API_PREFIX)


@app.get("/health")
async def health() -> dict:
    return {"status": "ok", "service": "packetfive-lms-backend"}


@app.get("/", include_in_schema=False)
async def root():
    from fastapi.responses import RedirectResponse
    return RedirectResponse(url="/docs")


def run() -> None:
    uvicorn.run("app.main:app", host=settings.host, port=settings.port, reload=settings.reload, access_log=True)


if __name__ == "__main__":
    run()
