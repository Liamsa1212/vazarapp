# VazarApp

Local desktop notification, popup alert, and countdown timer service for **VazarBot**.

## Setup on a New Computer

1. **Clone & install dependencies:**
   ```bash
   git clone https://github.com/Liamsa1212/vazarapp.git
   cd vazarapp
   pip install -r requirements.txt
   ```
2. *(Optional)* Copy `.env.example` to `.env` if you want to customize host/port/API key:
   ```powershell
   Copy-Item .env.example .env
   ```
3. **Run the server:**
   ```bash
   python main.py
   ```
   By default it listens on `http://127.0.0.1:5000`.

## Features

- **Dismissible & Snoozable Popups**: Always-on-top dark alert card with pulsing severity accents (`info`, `warning`, `urgent`), auto-close countdown, **Dismiss (`Esc`)**, **Snooze 5m / 10m**, Windows taskbar flashing, and alert chimes.
- **Live Countdown Timer**: Always-on-top timer window with progress bar, **Pause / Resume**, **+1m**, **Reset**, and optional completion alert.
- **Persistent Scheduling**: Jobs are scheduled via `APScheduler` and stored in SQLite (`vazarapp.db`) so pending future notifications survive restarts.
- **Optional API Key Auth**: Set `VAZARAPP_API_KEY` to require an `X-API-Key` header on API calls.

## Environment Variables

| Variable | Default | Description |
|---|---|---|
| `VAZARAPP_HOST` | `127.0.0.1` | Bind host |
| `VAZARAPP_PORT` | `5000` | Bind port |
| `VAZARAPP_API_KEY` | *(unset)* | Optional `X-API-Key` shared secret |
| `VAZARAPP_DB_PATH` | `vazarapp.db` | SQLite database path |
| `VAZARAPP_ALERT_SECONDS` | `300` | Default auto-close duration for popups |
| `VAZARAPP_SOUND` | `true` | Enable/disable Windows alert chimes |

## Endpoints

| Method | Path | Description |
|---|---|---|
| `GET` | `/health` | Service status, uptime, and pending job count |
| `POST` | `/add_notification` | Schedule a future notification (`title`, `time`, optional `tz`, `severity`, `subtitle`, `author`) |
| `POST` | `/popup_notification` | Show an immediate alert popup (`msg`, optional `severity`, `title`, `duration_seconds`) |
| `POST` | `/timer` | Open a live countdown timer (`title`, `duration_seconds`, `alert_on_complete`) |
| `GET` | `/timers` | List active open countdown timers |
| `DELETE` | `/timers/{timer_id}` | Close an active countdown timer remotely |
| `GET` | `/list_jobs` | List all pending scheduled jobs |
| `DELETE` | `/jobs/prune` | Prune expired scheduled jobs |
| `DELETE` | `/jobs/{job_id}` | Cancel a scheduled job by ID |
| `DELETE` | `/jobs` | Clear all scheduled jobs |
