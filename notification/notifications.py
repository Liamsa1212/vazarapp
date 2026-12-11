"""Business logic for notifications, popups, snoozing, and timers."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from dateutil import parser as dtparser

from alert import set_snooze_handler, show_flashing_window, show_timer_window, window_registry
from scheduler import Job, schedule_job, scheduler_service
from .models import (
    ActiveTimerOut,
    NotificationRequest,
    PopupNotificationRequest,
    TimerRequest,
    TimerResponse,
)


def snooze_notification(title: str, minutes: int, severity: str = "warning") -> Job:
    """Re-schedule a snoozed alert N minutes from now."""
    run_at = datetime.now(timezone.utc) + timedelta(minutes=minutes)
    return schedule_job(
        show_flashing_window,
        job_name=title,
        job_time=run_at,
        kind="notification",
        title=title,
        severity=severity,
        subtitle=f"Snoozed ({minutes}m)",
    )


def register_notification_handlers() -> None:
    """Register notification job handlers and snooze callbacks."""
    scheduler_service.register_handler("notification", show_flashing_window)
    set_snooze_handler(snooze_notification)


def schedule_notification(request: NotificationRequest) -> Job:
    """Parse an incoming schedule request and persist/schedule the alert."""
    try:
        dt = dtparser.parse(request.time)
    except Exception as exc:
        raise ValueError(f"Invalid datetime '{request.time}': {exc}") from exc

    return schedule_job(
        show_flashing_window,
        job_name=request.title,
        job_time=dt,
        tz=request.tz,
        kind="notification",
        title=request.title,
        duration_seconds=request.duration_seconds,
        severity=request.severity,
        subtitle=request.subtitle,
        author=request.author,
        sound=request.sound,
        flash=request.flash,
    )


def trigger_popup(request: PopupNotificationRequest) -> None:
    """Display an immediate desktop alert window."""
    show_flashing_window(
        title=request.msg,
        duration_seconds=request.duration_seconds,
        severity=request.severity,
        subtitle=request.title or "Instant Popup",
        sound=request.sound,
        flash=request.flash,
    )


def start_timer(request: TimerRequest) -> TimerResponse:
    """Open a live countdown timer window and optionally alert on completion."""
    on_complete = None
    if request.alert_on_complete:
        def notify_done(timer_title: str) -> None:
            show_flashing_window(
                title=f"Timer finished: {timer_title}",
                severity="urgent",
                subtitle="Timer Complete",
                sound=request.sound,
                flash=True,
            )

        on_complete = notify_done

    timer_id, ends_at = show_timer_window(
        title=request.title,
        duration_seconds=request.duration_seconds,
        sound=request.sound,
        on_complete=on_complete,
    )
    return TimerResponse(
        status="ok",
        timer_id=timer_id,
        title=request.title,
        duration_seconds=request.duration_seconds,
        ends_at=ends_at,
    )


def list_active_timers() -> list[ActiveTimerOut]:
    """Return currently open countdown timers."""
    return [ActiveTimerOut(**item) for item in window_registry.list_timers()]


def stop_timer(timer_id: str) -> bool:
    """Close an active countdown timer by ID."""
    return window_registry.close_timer(timer_id)
