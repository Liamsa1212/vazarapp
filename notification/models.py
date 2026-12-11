"""Pydantic schemas for notification, popup, and timer endpoints."""

from __future__ import annotations

from typing import Literal
from pydantic import BaseModel, Field

Severity = Literal["info", "warning", "urgent"]


class NotificationRequest(BaseModel):
    """Request body for scheduling a desktop notification."""

    title: str = Field(min_length=1, max_length=300)
    time: str = Field(min_length=1)
    tz: str | None = None
    severity: Severity = "warning"
    subtitle: str | None = Field(default="Scheduled Reminder", max_length=80)
    author: str | None = Field(default=None, max_length=80)
    duration_seconds: int = Field(default=300, ge=5, le=3600)
    sound: bool = True
    flash: bool = True


class PopupNotificationRequest(BaseModel):
    """Request body for triggering an immediate popup alert."""

    msg: str = Field(min_length=1, max_length=500)
    title: str | None = Field(default=None, max_length=80)
    severity: Severity = "urgent"
    duration_seconds: int = Field(default=300, ge=5, le=3600)
    sound: bool = True
    flash: bool = True


class PopupResponse(BaseModel):
    """Response returned after dispatching a popup alert."""

    status: str = "ok"
    msg: str
    severity: Severity


class TimerRequest(BaseModel):
    """Request body for starting a live desktop countdown timer."""

    title: str = Field(default="Timer", min_length=1, max_length=120)
    duration_seconds: int = Field(gt=0, le=86400)
    alert_on_complete: bool = True
    sound: bool = True


class TimerResponse(BaseModel):
    """Response returned after starting a desktop timer."""

    status: str = "ok"
    timer_id: str
    title: str
    duration_seconds: int
    ends_at: str


class ActiveTimerOut(BaseModel):
    """Public metadata for a currently open countdown timer."""

    timer_id: str
    title: str
    ends_at: str


class StopTimerResponse(BaseModel):
    """Response returned after closing an active timer."""

    timer_id: str
    stopped: bool
