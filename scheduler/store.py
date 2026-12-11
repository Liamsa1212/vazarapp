"""SQLite persistence layer for scheduled jobs."""

from __future__ import annotations

import json
import sqlite3
from contextlib import closing
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class StoredJob:
    """Persisted representation of a scheduled job."""

    job_id: str
    name: str
    run_at: datetime
    created_at: datetime
    kind: str
    payload: dict[str, Any]


class JobStore:
    """Thread-safe SQLite store for scheduled notification jobs."""

    def __init__(self, db_path: str | Path = "vazarapp.db") -> None:
        self.db_path = str(db_path)
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self) -> None:
        with closing(self._connect()) as conn, conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS scheduled_jobs (
                    job_id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    run_at TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    kind TEXT NOT NULL,
                    payload_json TEXT NOT NULL
                )
                """
            )

    @staticmethod
    def _row_to_job(row: sqlite3.Row) -> StoredJob:
        return StoredJob(
            job_id=row["job_id"],
            name=row["name"],
            run_at=datetime.fromisoformat(row["run_at"]),
            created_at=datetime.fromisoformat(row["created_at"]),
            kind=row["kind"],
            payload=json.loads(row["payload_json"]),
        )

    def save_job(self, job: StoredJob) -> None:
        """Insert or replace a scheduled job record."""
        with closing(self._connect()) as conn, conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO scheduled_jobs
                    (job_id, name, run_at, created_at, kind, payload_json)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    job.job_id,
                    job.name,
                    job.run_at.isoformat(),
                    job.created_at.isoformat(),
                    job.kind,
                    json.dumps(job.payload),
                ),
            )

    def get_job(self, job_id: str) -> StoredJob | None:
        """Fetch a single stored job by ID."""
        with closing(self._connect()) as conn:
            row = conn.execute(
                "SELECT * FROM scheduled_jobs WHERE job_id = ?",
                (job_id,),
            ).fetchone()
        return self._row_to_job(row) if row is not None else None

    def list_jobs(self) -> list[StoredJob]:
        """Return all stored jobs sorted chronologically by run_at."""
        with closing(self._connect()) as conn:
            rows = conn.execute(
                "SELECT * FROM scheduled_jobs ORDER BY run_at ASC"
            ).fetchall()
        return [self._row_to_job(row) for row in rows]

    def delete_job(self, job_id: str) -> bool:
        """Delete a job by ID; returns True if a row was removed."""
        with closing(self._connect()) as conn, conn:
            cursor = conn.execute(
                "DELETE FROM scheduled_jobs WHERE job_id = ?",
                (job_id,),
            )
            return cursor.rowcount > 0

    def clear_jobs(self) -> int:
        """Delete all stored jobs and return the number deleted."""
        with closing(self._connect()) as conn, conn:
            cursor = conn.execute("DELETE FROM scheduled_jobs")
            return cursor.rowcount

    def prune_past_jobs(self, now: datetime | None = None) -> int:
        """Remove jobs whose scheduled run time has already passed in a single batch."""
        cutoff = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
        expired_ids = [
            (job.job_id,)
            for job in self.list_jobs()
            if job.run_at.astimezone(timezone.utc) <= cutoff
        ]
        if not expired_ids:
            return 0
        with closing(self._connect()) as conn, conn:
            cursor = conn.executemany(
                "DELETE FROM scheduled_jobs WHERE job_id = ?",
                expired_ids,
            )
            return cursor.rowcount
