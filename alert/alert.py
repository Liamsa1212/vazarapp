"""Modern dismissible and snoozable popup alert windows."""

from __future__ import annotations

import logging
import time
from datetime import datetime
from typing import Callable

from app.config import config
from .ui_manager import (
    center_window,
    flash_taskbar,
    format_countdown,
    get_theme,
    play_alert_sound,
    ui_runner,
    window_registry,
)

logger = logging.getLogger(__name__)

SnoozeHandler = Callable[[str, int, str], None]
_snooze_handler: SnoozeHandler | None = None


def set_snooze_handler(handler: SnoozeHandler | None) -> None:
    """Register a callback invoked when the user snoozes an alert."""
    global _snooze_handler
    _snooze_handler = handler


def show_flashing_window(
    title: str,
    duration_seconds: int | None = None,
    severity: str = "urgent",
    subtitle: str | None = None,
    sound: bool | None = None,
    flash: bool = True,
    on_snooze: SnoozeHandler | None = None,
    **_extra: object,
) -> None:
    """Display an always-on-top alert window with dismiss and snooze controls."""
    duration = duration_seconds if duration_seconds is not None else config.default_alert_seconds
    use_sound = config.sound_enabled if sound is None else sound
    theme = get_theme(severity)
    snooze_cb = on_snooze or _snooze_handler
    created_label = datetime.now().strftime("%H:%M:%S")

    def build_window(root) -> None:
        import tkinter as tk

        win = tk.Toplevel(root)
        closed = False

        def close_window(_event=None) -> None:
            nonlocal closed
            if not closed:
                closed = True
                window_registry.release_popup_slot(close_window)
                win.destroy()

        cascade_idx = window_registry.acquire_popup_slot(close_window)

        win.title(f"Vazar Alert - {title}")
        win.attributes("-topmost", True)
        win.resizable(False, False)
        win.configure(bg=theme.accent)
        center_window(win, 560, 330, cascade_index=cascade_idx)

        card = tk.Frame(win, bg=theme.surface_bg, padx=22, pady=18)
        card.pack(expand=True, fill="both", padx=4, pady=4)

        header = tk.Frame(card, bg=theme.accent, padx=12, pady=8)
        header.pack(fill="x")

        badge_text = subtitle.upper() if subtitle else theme.label
        badge_lbl = tk.Label(
            header,
            text=badge_text,
            bg=theme.accent,
            fg="#FFFFFF",
            font=("Segoe UI", 10, "bold"),
        )
        badge_lbl.pack(side="left")

        time_lbl = tk.Label(
            header,
            text=created_label,
            bg=theme.accent,
            fg="#FFFFFF",
            font=("Segoe UI", 10),
        )
        time_lbl.pack(side="right")

        msg_lbl = tk.Label(
            card,
            text=title,
            bg=theme.surface_bg,
            fg=theme.text_fg,
            font=("Segoe UI", 20, "bold"),
            wraplength=500,
            justify="center",
        )
        msg_lbl.pack(expand=True, fill="both", pady=(18, 10))

        countdown_lbl = tk.Label(
            card,
            text=f"Auto-closes in {format_countdown(duration)}",
            bg=theme.surface_bg,
            fg=theme.muted_fg,
            font=("Segoe UI", 10),
        )
        countdown_lbl.pack(pady=(0, 12))

        btn_row = tk.Frame(card, bg=theme.surface_bg)
        btn_row.pack(fill="x")

        def handle_snooze(minutes: int) -> None:
            if snooze_cb is not None:
                try:
                    snooze_cb(title, minutes, severity)
                except Exception:
                    logger.exception("Failed to snooze alert")
            close_window()

        dismiss_btn = tk.Button(
            btn_row,
            text="Dismiss (Esc)",
            command=close_window,
            bg=theme.accent,
            fg="#FFFFFF",
            activebackground=theme.flash_bg,
            activeforeground="#FFFFFF",
            relief="flat",
            font=("Segoe UI", 10, "bold"),
            padx=16,
            pady=8,
            cursor="hand2",
        )
        dismiss_btn.pack(side="right")

        if snooze_cb is not None:
            for mins in (10, 5):
                snooze_btn = tk.Button(
                    btn_row,
                    text=f"Snooze {mins}m",
                    command=lambda m=mins: handle_snooze(m),
                    bg="#374151",
                    fg="#F9FAFB",
                    activebackground="#4B5563",
                    activeforeground="#FFFFFF",
                    relief="flat",
                    font=("Segoe UI", 10),
                    padx=12,
                    pady=8,
                    cursor="hand2",
                )
                snooze_btn.pack(side="left", padx=(0, 8))

        win.bind("<Escape>", close_window)
        win.bind("<Return>", close_window)
        win.protocol("WM_DELETE_WINDOW", close_window)
        win.lift()
        win.focus_force()

        if use_sound:
            play_alert_sound(severity)

        hwnd = None
        try:
            win.update_idletasks()
            hwnd = int(win.wm_frame(), 16)
        except Exception:
            hwnd = None
        flash_taskbar(hwnd=hwnd, count=4)

        start = time.monotonic()
        tick = 0

        def animate() -> None:
            nonlocal tick
            if closed:
                return
            remaining = duration - int(time.monotonic() - start)
            if remaining <= 0:
                close_window()
                return

            countdown_lbl.configure(text=f"Auto-closes in {format_countdown(remaining)}")

            if flash:
                is_highlight = tick % 2 == 0
                border_color = theme.accent if is_highlight else theme.flash_bg
                win.configure(bg=border_color)
                header.configure(bg=border_color)
                badge_lbl.configure(bg=border_color)
                time_lbl.configure(bg=border_color)
                if tick % 10 == 0 and tick > 0:
                    flash_taskbar(hwnd=hwnd, count=1)

            tick += 1
            win.after(500, animate)

        animate()

    ui_runner.dispatch(build_window)
