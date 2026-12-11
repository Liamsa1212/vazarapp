"""Live always-on-top countdown timer window with remote tracking."""

from __future__ import annotations

import time
import uuid
from datetime import datetime, timedelta, timezone
from typing import Callable

from app.config import config
from .ui_manager import (
    ActiveTimerInfo,
    center_window,
    flash_taskbar,
    format_countdown,
    get_theme,
    play_alert_sound,
    ui_runner,
    window_registry,
)

CompletionCallback = Callable[[str], None]


def show_timer_window(
    title: str = "Timer",
    duration_seconds: int = 60,
    sound: bool | None = None,
    on_complete: CompletionCallback | None = None,
    timer_id: str | None = None,
) -> tuple[str, str]:
    """Open a live countdown timer window and return (timer_id, ends_at_iso)."""
    total_seconds = max(1, int(duration_seconds))
    tid = timer_id or uuid.uuid4().hex[:8]
    ends_at_iso = (datetime.now(timezone.utc) + timedelta(seconds=total_seconds)).isoformat()
    use_sound = config.sound_enabled if sound is None else sound
    info_theme = get_theme("info")
    urgent_theme = get_theme("urgent")

    def build_window(root) -> None:
        import tkinter as tk

        win = tk.Toplevel(root)
        win.title(f"Vazar Timer - {title} [{tid}]")
        win.attributes("-topmost", True)
        win.resizable(False, False)
        win.configure(bg=info_theme.accent)
        center_window(win, 400, 235, cascade_index=len(window_registry.list_timers()))

        card = tk.Frame(win, bg=info_theme.surface_bg, padx=18, pady=14)
        card.pack(expand=True, fill="both", padx=3, pady=3)

        title_lbl = tk.Label(
            card,
            text=title,
            bg=info_theme.surface_bg,
            fg=info_theme.text_fg,
            font=("Segoe UI", 13, "bold"),
            wraplength=350,
        )
        title_lbl.pack(pady=(2, 6))

        clock_lbl = tk.Label(
            card,
            text=format_countdown(total_seconds),
            bg=info_theme.surface_bg,
            fg="#60A5FA",
            font=("Consolas", 34, "bold"),
        )
        clock_lbl.pack(pady=(2, 8))

        progress_canvas = tk.Canvas(card, height=8, bg="#1F2937", highlightthickness=0)
        progress_canvas.pack(fill="x", pady=(0, 14))
        progress_bar = progress_canvas.create_rectangle(0, 0, 360, 8, fill=info_theme.accent, width=0)

        controls = tk.Frame(card, bg=info_theme.surface_bg)
        controls.pack(fill="x")

        state = {
            "remaining": float(total_seconds),
            "total": float(total_seconds),
            "paused": False,
            "completed": False,
            "closed": False,
            "last_tick": time.monotonic(),
        }

        def close_window(_event=None) -> None:
            if not state["closed"]:
                state["closed"] = True
                window_registry.unregister_timer(tid)
                win.destroy()

        def request_remote_close() -> None:
            ui_runner.dispatch(lambda _r: close_window())

        window_registry.register_timer(
            ActiveTimerInfo(
                timer_id=tid,
                title=title,
                ends_at=ends_at_iso,
                close_fn=request_remote_close,
            )
        )

        def toggle_pause() -> None:
            if state["completed"]:
                return
            state["paused"] = not state["paused"]
            state["last_tick"] = time.monotonic()
            pause_btn.configure(text="Resume" if state["paused"] else "Pause")

        def add_minute() -> None:
            state["remaining"] += 60.0
            state["total"] = max(state["total"], state["remaining"])
            if state["completed"]:
                state["completed"] = False
                win.configure(bg=info_theme.accent)
                clock_lbl.configure(fg="#60A5FA")
                pause_btn.configure(state="normal", text="Pause")

        def reset_timer() -> None:
            state["remaining"] = float(total_seconds)
            state["total"] = float(total_seconds)
            state["paused"] = False
            state["completed"] = False
            state["last_tick"] = time.monotonic()
            win.configure(bg=info_theme.accent)
            clock_lbl.configure(fg="#60A5FA", text=format_countdown(total_seconds))
            pause_btn.configure(state="normal", text="Pause")

        pause_btn = tk.Button(
            controls,
            text="Pause",
            command=toggle_pause,
            bg="#374151",
            fg="#F9FAFB",
            relief="flat",
            font=("Segoe UI", 9, "bold"),
            padx=12,
            pady=6,
            cursor="hand2",
        )
        pause_btn.pack(side="left", padx=(0, 6))

        plus_btn = tk.Button(
            controls,
            text="+1m",
            command=add_minute,
            bg="#374151",
            fg="#F9FAFB",
            relief="flat",
            font=("Segoe UI", 9),
            padx=10,
            pady=6,
            cursor="hand2",
        )
        plus_btn.pack(side="left", padx=(0, 6))

        reset_btn = tk.Button(
            controls,
            text="Reset",
            command=reset_timer,
            bg="#374151",
            fg="#F9FAFB",
            relief="flat",
            font=("Segoe UI", 9),
            padx=10,
            pady=6,
            cursor="hand2",
        )
        reset_btn.pack(side="left")

        close_btn = tk.Button(
            controls,
            text="Close",
            command=close_window,
            bg=urgent_theme.accent,
            fg="#FFFFFF",
            relief="flat",
            font=("Segoe UI", 9, "bold"),
            padx=12,
            pady=6,
            cursor="hand2",
        )
        close_btn.pack(side="right")

        win.bind("<Escape>", close_window)
        win.protocol("WM_DELETE_WINDOW", close_window)

        def update_loop() -> None:
            if state["closed"]:
                return

            now = time.monotonic()
            elapsed = now - state["last_tick"]
            state["last_tick"] = now

            if not state["paused"] and not state["completed"]:
                state["remaining"] = max(0.0, state["remaining"] - elapsed)
                secs_left = int(state["remaining"] + 0.999) if state["remaining"] > 0 else 0
                clock_lbl.configure(text=format_countdown(secs_left))

                width = max(1, progress_canvas.winfo_width())
                ratio = state["remaining"] / state["total"] if state["total"] > 0 else 0.0
                progress_canvas.coords(progress_bar, 0, 0, int(width * ratio), 8)

                if state["remaining"] <= 0:
                    state["completed"] = True
                    clock_lbl.configure(text="00:00", fg=urgent_theme.accent)
                    win.configure(bg=urgent_theme.accent)
                    pause_btn.configure(state="disabled")
                    if use_sound:
                        play_alert_sound("urgent")
                    flash_taskbar(count=5)
                    if on_complete is not None:
                        on_complete(title)

            win.after(200, update_loop)

        update_loop()

    ui_runner.dispatch(build_window)
    return tid, ends_at_iso
