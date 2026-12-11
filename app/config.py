"""Runtime configuration for VazarApp."""

from __future__ import annotations

import os
from dataclasses import dataclass


def _parse_bool(value: str | None, default: bool) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class AppConfig:
    """Configuration settings loaded from environment variables."""

    host: str = "127.0.0.1"
    port: int = 5000
    api_key: str | None = None
    db_path: str = "vazarapp.db"
    default_alert_seconds: int = 300
    sound_enabled: bool = True


def load_config() -> AppConfig:
    """Load application configuration from environment variables."""
    port_raw = os.getenv("VAZARAPP_PORT", "5000")
    alert_raw = os.getenv("VAZARAPP_ALERT_SECONDS", "300")
    api_key = os.getenv("VAZARAPP_API_KEY") or None
    return AppConfig(
        host=os.getenv("VAZARAPP_HOST", "127.0.0.1"),
        port=int(port_raw),
        api_key=api_key,
        db_path=os.getenv("VAZARAPP_DB_PATH", "vazarapp.db"),
        default_alert_seconds=int(alert_raw),
        sound_enabled=_parse_bool(os.getenv("VAZARAPP_SOUND"), True),
    )


config = load_config()
