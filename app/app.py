"""FastAPI application factory, auth dependency, and health endpoint."""

from __future__ import annotations

import secrets
import time
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, Header, HTTPException

from alert import ui_runner
from notification import notification_router, register_notification_handlers
from scheduler import get_jobs, scheduler_router, scheduler_service
from .config import config

_START_TIME = time.monotonic()


def require_api_key(x_api_key: str | None = Header(default=None, alias="X-API-Key")) -> None:
    """Validate X-API-Key when VAZARAPP_API_KEY is configured."""
    if not config.api_key:
        return
    if not x_api_key or not secrets.compare_digest(x_api_key, config.api_key):
        raise HTTPException(status_code=401, detail="Invalid or missing X-API-Key")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Initialize handlers and scheduler on startup; clean up on shutdown."""
    register_notification_handlers()
    scheduler_service.start()
    try:
        yield
    finally:
        scheduler_service.shutdown()
        ui_runner.shutdown()


def create_app() -> FastAPI:
    """Create and configure the VazarApp FastAPI application."""
    app = FastAPI(
        title="VazarApp",
        description="Desktop notification, popup, and countdown timer service for VazarBot",
        version="2.0.0",
        lifespan=lifespan,
    )

    deps = [Depends(require_api_key)]
    app.include_router(notification_router, dependencies=deps)
    app.include_router(scheduler_router, dependencies=deps)

    @app.get("/health", tags=["system"], summary="Service health check")
    def health_check() -> dict[str, object]:
        return {
            "status": "ok",
            "app": "VazarApp",
            "version": "2.0.0",
            "pending_jobs": len(get_jobs()),
            "uptime_seconds": round(time.monotonic() - _START_TIME, 1),
        }

    return app


bis_app = create_app()
