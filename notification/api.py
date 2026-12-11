"""FastAPI routes for notifications, popups, and timers."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException

from scheduler import Job
from .models import (
    ActiveTimerOut,
    NotificationRequest,
    PopupNotificationRequest,
    PopupResponse,
    StopTimerResponse,
    TimerRequest,
    TimerResponse,
)
from .notifications import (
    list_active_timers,
    schedule_notification,
    start_timer,
    stop_timer,
    trigger_popup,
)

router = APIRouter(tags=["notifications"])


@router.post("/add_notification", summary="Schedule a new notification")
def add_notification_endpoint(request: NotificationRequest) -> Job:
    try:
        return schedule_notification(request)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/popup_notification", summary="Show an immediate popup alert")
def popup_notification_endpoint(request: PopupNotificationRequest) -> PopupResponse:
    trigger_popup(request)
    return PopupResponse(status="ok", msg=request.msg, severity=request.severity)


@router.post("/timer", summary="Open a live countdown timer")
def timer_endpoint(request: TimerRequest) -> TimerResponse:
    return start_timer(request)


@router.get("/timers", summary="List active desktop countdown timers")
def list_timers_endpoint() -> list[ActiveTimerOut]:
    return list_active_timers()


@router.delete("/timers/{timer_id}", summary="Close an active countdown timer")
def stop_timer_endpoint(timer_id: str) -> StopTimerResponse:
    if not stop_timer(timer_id):
        raise HTTPException(status_code=404, detail=f"Timer '{timer_id}' not found")
    return StopTimerResponse(timer_id=timer_id, stopped=True)
