"""Notification package exports (lazy-loads FastAPI modules on demand)."""

from __future__ import annotations

__all__ = [
    "list_active_timers",
    "notification_router",
    "register_notification_handlers",
    "schedule_notification",
    "snooze_notification",
    "start_timer",
    "stop_timer",
    "trigger_popup",
]


def __getattr__(name: str):
    if name == "notification_router":
        from .api import router

        return router
    if name in __all__:
        from . import notifications

        return getattr(notifications, name)
    raise AttributeError(f"module 'notification' has no attribute {name!r}")
