"""FastAPI endpoints for viewing and managing scheduled jobs."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException

from .models import CancelJobResponse, ClearJobsResponse, Job
from .scheduler import cancel_job, clear_jobs, get_jobs, scheduler_service

router = APIRouter(tags=["scheduler"])


@router.get("/list_jobs", summary="List all scheduled jobs")
def list_notifications_endpoint() -> list[Job]:
    return get_jobs()


@router.delete("/jobs/prune", summary="Prune expired scheduled jobs")
def prune_jobs_endpoint() -> ClearJobsResponse:
    return ClearJobsResponse(cleared=scheduler_service._store.prune_past_jobs())


@router.delete("/jobs/{job_id}", summary="Cancel a scheduled job")
def cancel_job_endpoint(job_id: str) -> CancelJobResponse:
    removed = cancel_job(job_id)
    if not removed:
        raise HTTPException(status_code=404, detail=f"Job '{job_id}' not found")
    return CancelJobResponse(
        job_id=job_id,
        cancelled=True,
        message=f"Cancelled job '{job_id}'",
    )


@router.delete("/jobs", summary="Clear all scheduled jobs")
def clear_jobs_endpoint() -> ClearJobsResponse:
    return ClearJobsResponse(cleared=clear_jobs())
