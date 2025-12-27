# notification/alert.py
import threading
import time
import ctypes
from ctypes import wintypes

DEFAULT_ALERT_TIME = 60 * 5

def flash_taskbar(hwnd=None, count=5, timeout=0):
    """
    Flash the Windows taskbar icon to draw attention.
    Safe no-op on non-Windows systems.
    """
    try:
        user32 = ctypes.WinDLL('user32', use_last_error=True)

        class FLASHWINFO(ctypes.Structure):
            _fields_ = [
                ('cbSize', wintypes.UINT),
                ('hwnd', wintypes.HWND),
                ('dwFlags', wintypes.DWORD),
                ('uCount', wintypes.UINT),
                ('dwTimeout', wintypes.DWORD)
            ]

        FLASHW_ALL = 3
        FLASHW_TIMERNOFG = 12

        if hwnd is None:
            hwnd = user32.GetForegroundWindow()

        fi = FLASHWINFO(
            ctypes.sizeof(FLASHWINFO),
            hwnd,
            FLASHW_ALL | FLASHW_TIMERNOFG,
            count,
            timeout
        )
        user32.FlashWindowEx(ctypes.byref(fi))
    except Exception:
        pass

def show_flashing_window(title, duration_seconds=DEFAULT_ALERT_TIME):
    def run_window():
        try:
            import tkinter as tk

            root = tk.Tk()
            root.title(title)
            root.attributes("-topmost", True)
            root.geometry("1300x1300+200+200")

            label = tk.Label(root, text=title, font=("Arial", 48))
            label.pack(expand=True, fill="both")

            colors = ["red", "white"]
            idx = 0
            start = time.time()

            def toggle():
                nonlocal idx
                if time.time() - start > duration_seconds:
                    root.destroy()
                    return

                bg = colors[idx % 2]
                root.configure(bg=bg)
                label.configure(bg=bg)

                idx += 1

                # flash taskbar
                flash_taskbar(count=1)

                root.after(500, toggle)

            toggle()
            root.mainloop()

        except Exception as e:
            print("Failed to show alert:", e)

    threading.Thread(target=run_window, daemon=True).start()
