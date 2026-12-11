"""Scheduler package exports (lazy-loads FastAPI/APScheduler modules on demand)."""

from __future__ import annotations

from .store import JobStore, StoredJob

__all__ = [
    "CancelJobResponse",
    "ClearJobsResponse",
    "Job",
    "JobStore",
    "StoredJob",
    "cancel_job",
    "clear_jobs",
    "get_jobs",
    "schedule_job",
    "scheduler_router",
    "scheduler_service",
]


def __getattr__(name: str):
    if name == "scheduler_router":
        from .api import router

        return router
    if name in {"CancelJobResponse", "ClearJobsResponse", "Job"}:
        from . import models

        return getattr(models, name)
    if name in {"cancel_job", "clear_jobs", "get_jobs", "schedule_job", "scheduler_service"}:
        from . import scheduler

        return getattr(scheduler, name)
    raise AttributeError(f"module 'scheduler' has no attribute {name!r}")
