"""APScheduler-backed job scheduling with SQLite persistence."""

from __future__ import annotations

import logging
import uuid
from datetime import datetime, timezone
from typing import Any, Callable
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from apscheduler.jobstores.memory import MemoryJobStore
from apscheduler.schedulers.background import BackgroundScheduler

from app.config import config
from .models import Job
from .store import JobStore, StoredJob

logger = logging.getLogger(__name__)

JobHandler = Callable[..., Any]


def resolve_job_datetime(job_time: datetime, tz: str | None = None) -> datetime:
    """Attach timezone info to a datetime and ensure it is in the future."""
    if job_time.tzinfo is None:
        if tz:
            if tz.strip().upper() == "UTC":
                zone = timezone.utc
            else:
                try:
                    zone = ZoneInfo(tz)
                except ZoneInfoNotFoundError as exc:
                    raise ValueError(f"Unknown timezone: {tz}") from exc
            localized = job_time.replace(tzinfo=zone)
        else:
            local_tz = datetime.now().astimezone().tzinfo
            localized = job_time.replace(tzinfo=local_tz)
    else:
        localized = job_time

    if localized.astimezone(timezone.utc) <= datetime.now(timezone.utc):
        raise ValueError("Scheduled time must be in the future")

    return localized


class SchedulerService:
    """Coordinates APScheduler execution with persistent SQLite storage."""

    def __init__(self, db_path: str | None = None) -> None:
        self._store = JobStore(db_path or config.db_path)
        self._scheduler = BackgroundScheduler(
            jobstores={"default": MemoryJobStore()},
            timezone=timezone.utc,
        )
        self._handlers: dict[str, JobHandler] = {}
        self._started = False

    def register_handler(self, kind: str, handler: JobHandler) -> None:
        """Register a callable handler used when restoring persisted jobs."""
        self._handlers[kind] = handler

    def start(self) -> None:
        """Start the background scheduler and restore future persisted jobs."""
        if not self._started:
            self._scheduler.start()
            self._started = True
        self.restore_jobs()

    def shutdown(self) -> None:
        """Stop the background scheduler cleanly."""
        if self._started:
            self._scheduler.shutdown(wait=False)
            self._started = False

    def _run_and_cleanup(self, job_id: str, handler: JobHandler, kwargs: dict[str, Any]) -> None:
        try:
            handler(**kwargs)
        finally:
            self._store.delete_job(job_id)

    def _add_to_apscheduler(self, stored: StoredJob, handler: JobHandler) -> None:
        self._scheduler.add_job(
            self._run_and_cleanup,
            trigger="date",
            run_date=stored.run_at.astimezone(timezone.utc),
            args=[stored.job_id, handler, stored.payload],
            id=stored.job_id,
            name=stored.name,
            misfire_grace_time=300,
            replace_existing=True,
        )

    def restore_jobs(self) -> int:
        """Reload future persisted jobs into APScheduler and prune expired ones."""
        self._store.prune_past_jobs()
        restored = 0
        for stored in self._store.list_jobs():
            handler = self._handlers.get(stored.kind)
            if handler is None:
                logger.warning("Skipping persisted job %s with unregistered kind '%s'", stored.job_id, stored.kind)
                continue
            self._add_to_apscheduler(stored, handler)
            restored += 1
        return restored

    def schedule_job(
        self,
        handler: JobHandler,
        job_name: str,
        job_time: datetime,
        tz: str | None = None,
        kind: str = "notification",
        **kwargs: Any,
    ) -> Job:
        """Validate, persist, and schedule a one-shot job."""
        if not self._started:
            self.start()

        resolved_time = resolve_job_datetime(job_time, tz)
        created_at = datetime.now(timezone.utc)
        job_id = uuid.uuid4().hex[:8]

        stored = StoredJob(
            job_id=job_id,
            name=job_name,
            run_at=resolved_time,
            created_at=created_at,
            kind=kind,
            payload=kwargs,
        )
        self._store.save_job(stored)
        self._add_to_apscheduler(stored, handler)

        return Job(
            job_id=job_id,
            name=job_name,
            job_time=resolved_time.isoformat(),
            created_at=created_at.isoformat(),
            kind=kind,
            metadata=kwargs,
        )

    def get_jobs(self) -> list[Job]:
        """Return all pending scheduled jobs sorted by run time."""
        self._store.prune_past_jobs()
        return [
            Job(
                job_id=stored.job_id,
                name=stored.name,
                job_time=stored.run_at.isoformat(),
                created_at=stored.created_at.isoformat(),
                kind=stored.kind,
                metadata=stored.payload,
            )
            for stored in self._store.list_jobs()
        ]

    def cancel_job(self, job_id: str) -> bool:
        """Cancel a scheduled job by ID from both APScheduler and SQLite."""
        if self._scheduler.get_job(job_id) is not None:
            self._scheduler.remove_job(job_id)
        return self._store.delete_job(job_id)

    def clear_jobs(self) -> int:
        """Remove all scheduled jobs."""
        for job in self._scheduler.get_jobs():
            self._scheduler.remove_job(job.id)
        return self._store.clear_jobs()


scheduler_service = SchedulerService()


def schedule_job(
    job: JobHandler,
    job_name: str,
    job_time: datetime,
    tz: str | None = None,
    kind: str = "notification",
    **kwargs: Any,
) -> Job:
    """Schedule a job on the default SchedulerService."""
    return scheduler_service.schedule_job(
        handler=job,
        job_name=job_name,
        job_time=job_time,
        tz=tz,
        kind=kind,
        **kwargs,
    )


def get_jobs() -> list[Job]:
    """List pending jobs on the default SchedulerService."""
    return scheduler_service.get_jobs()


def cancel_job(job_id: str) -> bool:
    """Cancel a pending job by ID on the default SchedulerService."""
    return scheduler_service.cancel_job(job_id)


def clear_jobs() -> int:
    """Clear all pending jobs on the default SchedulerService."""
    return scheduler_service.clear_jobs()
