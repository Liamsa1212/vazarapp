"""App package exports (lazy-loads FastAPI app to keep lightweight imports clean)."""

from __future__ import annotations

from .config import AppConfig, config, load_config

__all__ = ["AppConfig", "bis_app", "config", "create_app", "load_config"]


def __getattr__(name: str):
    if name in {"bis_app", "create_app"}:
        from . import app as _app

        return getattr(_app, name)
    raise AttributeError(f"module 'app' has no attribute {name!r}")
