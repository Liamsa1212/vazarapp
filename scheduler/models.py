"""Pydantic schemas for scheduler endpoints."""

from __future__ import annotations

from typing import Any
from pydantic import BaseModel, Field


class Job(BaseModel):
    """Public representation of a scheduled job."""

    job_id: str
    name: str
    job_time: str
    created_at: str = ""
    kind: str = "notification"
    metadata: dict[str, Any] = Field(default_factory=dict)


class CancelJobResponse(BaseModel):
    """Response returned after cancelling a scheduled job."""

    job_id: str
    cancelled: bool
    message: str


class ClearJobsResponse(BaseModel):
    """Response returned after clearing all scheduled jobs."""

    cleared: int
