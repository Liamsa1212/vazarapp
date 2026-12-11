"""Unit tests for VazarApp SQLite job store and UI registry/helpers."""

from __future__ import annotations

import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from alert.ui_manager import ActiveTimerInfo, WindowRegistry, format_countdown, get_theme  # noqa: E402
from scheduler.store import JobStore, StoredJob  # noqa: E402


class StoreAndUiTests(unittest.TestCase):
    def test_job_store_crud_and_batch_pruning(self) -> None:
        now = datetime(2026, 12, 11, 12, 0, 0, tzinfo=timezone.utc)
        with tempfile.TemporaryDirectory() as tmpdir:
            store = JobStore(Path(tmpdir) / "test.db")
            past1 = StoredJob(
                job_id="past1",
                name="Old reminder 1",
                run_at=now - timedelta(minutes=5),
                created_at=now - timedelta(minutes=10),
                kind="notification",
                payload={"title": "Old reminder 1"},
            )
            past2 = StoredJob(
                job_id="past2",
                name="Old reminder 2",
                run_at=now - timedelta(minutes=1),
                created_at=now - timedelta(minutes=10),
                kind="notification",
                payload={"title": "Old reminder 2"},
            )
            future_later = StoredJob(
                job_id="fut2",
                name="Later",
                run_at=now + timedelta(minutes=30),
                created_at=now,
                kind="notification",
                payload={"title": "Later"},
            )
            future_sooner = StoredJob(
                job_id="fut1",
                name="Sooner",
                run_at=now + timedelta(minutes=10),
                created_at=now,
                kind="notification",
                payload={"title": "Sooner"},
            )
            for item in (past1, past2, future_later, future_sooner):
                store.save_job(item)

            pruned = store.prune_past_jobs(now=now)
            self.assertEqual(pruned, 2)

            jobs = store.list_jobs()
            self.assertEqual([j.job_id for j in jobs], ["fut1", "fut2"])
            self.assertIsNotNone(store.get_job("fut1"))

            self.assertTrue(store.delete_job("fut1"))
            self.assertFalse(store.delete_job("missing"))
            self.assertEqual(store.clear_jobs(), 1)
            self.assertEqual(store.list_jobs(), [])

    def test_ui_helpers_and_window_registry(self) -> None:
        self.assertEqual(format_countdown(65), "01:05")
        self.assertEqual(format_countdown(3661), "01:01:01")
        self.assertEqual(get_theme("info").label, "NOTIFICATION")
        self.assertEqual(get_theme("unknown").label, "URGENT ALERT")

        reg = WindowRegistry(max_popups=2)
        evicted: list[str] = []
        c1 = lambda: evicted.append("p1")
        c2 = lambda: evicted.append("p2")
        c3 = lambda: evicted.append("p3")

        self.assertEqual(reg.acquire_popup_slot(c1), 0)
        self.assertEqual(reg.acquire_popup_slot(c2), 1)
        self.assertEqual(reg.active_popup_count(), 2)
        # Adding a 3rd evicts oldest (c1)
        reg.acquire_popup_slot(c3)
        self.assertEqual(evicted, ["p1"])
        self.assertEqual(reg.active_popup_count(), 2)
        reg.release_popup_slot(c2)
        self.assertEqual(reg.active_popup_count(), 1)

        closed_timers: list[str] = []
        reg.register_timer(
            ActiveTimerInfo(
                timer_id="t1",
                title="Focus",
                ends_at="2026-12-11T15:00:00+00:00",
                close_fn=lambda: closed_timers.append("t1"),
            )
        )
        self.assertEqual(len(reg.list_timers()), 1)
        self.assertTrue(reg.close_timer("t1"))
        self.assertEqual(closed_timers, ["t1"])
        self.assertFalse(reg.close_timer("t1"))


if __name__ == "__main__":
    unittest.main()
