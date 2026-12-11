"""Single-thread Tkinter UI runner, popup/timer registries, taskbar flash, and sound."""

from __future__ import annotations

import ctypes
import logging
import queue
import sys
import threading
from ctypes import wintypes
from dataclasses import dataclass
from typing import Any, Callable

logger = logging.getLogger(__name__)

MAX_ACTIVE_POPUPS = 10


@dataclass(frozen=True)
class SeverityTheme:
    """Color palette and label for an alert severity level."""

    label: str
    accent: str
    flash_bg: str
    surface_bg: str
    text_fg: str
    muted_fg: str


@dataclass(frozen=True)
class ActiveTimerInfo:
    """Metadata and close callback for a live countdown timer."""

    timer_id: str
    title: str
    ends_at: str
    close_fn: Callable[[], None]


THEMES: dict[str, SeverityTheme] = {
    "urgent": SeverityTheme(
        label="URGENT ALERT",
        accent="#EF4444",
        flash_bg="#7F1D1D",
        surface_bg="#111827",
        text_fg="#F9FAFB",
        muted_fg="#9CA3AF",
    ),
    "warning": SeverityTheme(
        label="REMINDER",
        accent="#F59E0B",
        flash_bg="#78350F",
        surface_bg="#111827",
        text_fg="#F9FAFB",
        muted_fg="#9CA3AF",
    ),
    "info": SeverityTheme(
        label="NOTIFICATION",
        accent="#3B82F6",
        flash_bg="#1E3A8A",
        surface_bg="#111827",
        text_fg="#F9FAFB",
        muted_fg="#9CA3AF",
    ),
}


def get_theme(severity: str) -> SeverityTheme:
    """Return the theme matching a severity string, defaulting to urgent."""
    return THEMES.get(severity.lower(), THEMES["urgent"])


def flash_taskbar(hwnd: int | None = None, count: int = 5, timeout: int = 0) -> None:
    """Flash a Windows taskbar button to draw attention; safe no-op elsewhere."""
    if sys.platform != "win32":
        return
    try:
        user32 = ctypes.WinDLL("user32", use_last_error=True)

        class FLASHWINFO(ctypes.Structure):
            _fields_ = [
                ("cbSize", wintypes.UINT),
                ("hwnd", wintypes.HWND),
                ("dwFlags", wintypes.DWORD),
                ("uCount", wintypes.UINT),
                ("dwTimeout", wintypes.DWORD),
            ]

        flashw_all = 3
        flashw_timernofg = 12
        target_hwnd = hwnd or user32.GetForegroundWindow()
        if not target_hwnd:
            return

        info = FLASHWINFO(
            ctypes.sizeof(FLASHWINFO),
            target_hwnd,
            flashw_all | flashw_timernofg,
            count,
            timeout,
        )
        user32.FlashWindowEx(ctypes.byref(info))
    except Exception:
        logger.debug("flash_taskbar failed", exc_info=True)


def play_alert_sound(severity: str = "urgent") -> None:
    """Play a standard non-blocking Windows alert chime; safe no-op elsewhere."""
    if sys.platform != "win32":
        return
    try:
        import winsound

        sound_map = {
            "urgent": winsound.MB_ICONHAND,
            "warning": winsound.MB_ICONEXCLAMATION,
            "info": winsound.MB_ICONASTERISK,
        }
        flag = sound_map.get(severity.lower(), winsound.MB_ICONEXCLAMATION)
        winsound.MessageBeep(flag)
    except Exception:
        logger.debug("play_alert_sound failed", exc_info=True)


def format_countdown(seconds: int) -> str:
    """Format remaining seconds as MM:SS or HH:MM:SS."""
    seconds = max(0, int(seconds))
    hours, rem = divmod(seconds, 3600)
    minutes, secs = divmod(rem, 60)
    if hours > 0:
        return f"{hours:02d}:{minutes:02d}:{secs:02d}"
    return f"{minutes:02d}:{secs:02d}"


class WindowRegistry:
    """Tracks active popup count, cascading offsets, and active timers."""

    def __init__(self, max_popups: int = MAX_ACTIVE_POPUPS) -> None:
        self._lock = threading.Lock()
        self.max_popups = max_popups
        self._active_popups: list[Callable[[], None]] = []
        self._timers: dict[str, ActiveTimerInfo] = {}

    def acquire_popup_slot(self, close_fn: Callable[[], None]) -> int:
        """Register a popup and return its cascade index, closing oldest if at cap."""
        evict_fn: Callable[[], None] | None = None
        with self._lock:
            if len(self._active_popups) >= self.max_popups:
                evict_fn = self._active_popups.pop(0)
            self._active_popups.append(close_fn)
            index = len(self._active_popups) - 1
        if evict_fn is not None:
            try:
                evict_fn()
            except Exception:
                logger.debug("Failed to evict oldest popup", exc_info=True)
        return index

    def release_popup_slot(self, close_fn: Callable[[], None]) -> None:
        with self._lock:
            self._active_popups = [fn for fn in self._active_popups if fn is not close_fn]

    def active_popup_count(self) -> int:
        with self._lock:
            return len(self._active_popups)

    def register_timer(self, info: ActiveTimerInfo) -> None:
        with self._lock:
            self._timers[info.timer_id] = info

    def unregister_timer(self, timer_id: str) -> None:
        with self._lock:
            self._timers.pop(timer_id, None)

    def list_timers(self) -> list[dict[str, Any]]:
        with self._lock:
            return [
                {"timer_id": t.timer_id, "title": t.title, "ends_at": t.ends_at}
                for t in self._timers.values()
            ]

    def close_timer(self, timer_id: str) -> bool:
        with self._lock:
            info = self._timers.pop(timer_id, None)
        if info is None:
            return False
        info.close_fn()
        return True


class TkUiRunner:
    """Dedicated single-thread Tkinter event loop for thread-safe Toplevel windows."""

    def __init__(self) -> None:
        self._queue: queue.Queue[Callable[[object], None] | None] = queue.Queue()
        self._lock = threading.Lock()
        self._thread: threading.Thread | None = None
        self._ready = threading.Event()
        self._shutting_down = False

    def _ensure_started(self) -> None:
        with self._lock:
            if self._shutting_down:
                # Wait briefly if a previous shutdown is finishing, then start fresh.
                old_thread = self._thread
            else:
                old_thread = None

        if old_thread is not None:
            old_thread.join(timeout=1.5)

        with self._lock:
            if self._thread is not None and self._thread.is_alive() and not self._shutting_down:
                return
            self._shutting_down = False
            self._queue = queue.Queue()
            self._ready.clear()
            self._thread = threading.Thread(target=self._run_loop, name="vazarapp-tk", daemon=True)
            self._thread.start()
        self._ready.wait(timeout=3.0)

    def _run_loop(self) -> None:
        try:
            import tkinter as tk

            root = tk.Tk()
            root.withdraw()
            self._ready.set()

            def poll_queue() -> None:
                while True:
                    try:
                        task = self._queue.get_nowait()
                    except queue.Empty:
                        break
                    if task is None:
                        root.destroy()
                        return
                    try:
                        task(root)
                    except Exception:
                        logger.exception("Error while running UI task")
                root.after(75, poll_queue)

            root.after(75, poll_queue)
            root.mainloop()
        except Exception:
            self._ready.set()
            logger.exception("Failed to run Tkinter UI loop")
        finally:
            with self._lock:
                self._shutting_down = False
                self._thread = None

    def dispatch(self, task: Callable[[object], None]) -> None:
        """Schedule a callable to run on the Tkinter GUI thread."""
        self._ensure_started()
        self._queue.put(task)

    def shutdown(self) -> None:
        """Stop the Tkinter GUI thread cleanly and wait briefly for exit."""
        with self._lock:
            if self._thread is None or not self._thread.is_alive():
                self._thread = None
                self._shutting_down = False
                return
            self._shutting_down = True
            thread = self._thread
            self._queue.put(None)
        thread.join(timeout=1.5)


ui_runner = TkUiRunner()
window_registry = WindowRegistry()


def center_window(win: object, width: int, height: int, cascade_index: int = 0) -> None:
    """Position a Tkinter window near screen center with optional cascade offset."""
    screen_w = win.winfo_screenwidth()
    screen_h = win.winfo_screenheight()
    offset = (cascade_index % 6) * 28
    x = min(max(0, (screen_w - width) // 2 + offset), max(0, screen_w - width))
    y = min(max(0, (screen_h - height) // 2 + offset), max(0, screen_h - height))
    win.geometry(f"{width}x{height}+{x}+{y}")
