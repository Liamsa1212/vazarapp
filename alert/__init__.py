"""Desktop alert and countdown timer UI components."""

from .alert import set_snooze_handler, show_flashing_window
from .timer import show_timer_window
from .ui_manager import (
    ActiveTimerInfo,
    MAX_ACTIVE_POPUPS,
    WindowRegistry,
    format_countdown,
    get_theme,
    ui_runner,
    window_registry,
)

__all__ = [
    "ActiveTimerInfo",
    "MAX_ACTIVE_POPUPS",
    "WindowRegistry",
    "format_countdown",
    "get_theme",
    "set_snooze_handler",
    "show_flashing_window",
    "show_timer_window",
    "ui_runner",
    "window_registry",
]
