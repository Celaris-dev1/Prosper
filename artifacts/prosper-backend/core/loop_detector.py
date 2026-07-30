"""
Loop Detector — Phase 2: PRE Stability
=======================================
Detects when an autonomous task is cycling through the same phase repeatedly.
Uses a fingerprint (task_id + phase_index + sub_task_hash) stored in SQLite.
If the same fingerprint appears ≥ LOOP_THRESHOLD times, the task is STUCK.
"""
from __future__ import annotations
import hashlib
import json
import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from threading import Lock

_DB_PATH  = Path(os.getenv("PROSPER_WORKSPACE_DIR", "/home/prosper/Desktop/Prosper/artifacts/prosper-backend/data")) / "autonomous_tasks.db"
_LOCK     = Lock()
LOOP_THRESHOLD = int(os.getenv("PROSPER_LOOP_DETECT_THRESHOLD", "3"))


@contextmanager
def _db():
    with _LOCK:
        conn = sqlite3.connect(str(_DB_PATH), timeout=10, check_same_thread=False)
        conn.execute("PRAGMA journal_mode=WAL")
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()


def _ensure_table() -> None:
    with _db() as c:
        c.execute("""
            CREATE TABLE IF NOT EXISTS phase_fingerprints (
                fingerprint TEXT NOT NULL,
                task_id     TEXT NOT NULL,
                phase_index INTEGER NOT NULL,
                count       INTEGER NOT NULL DEFAULT 1,
                last_seen   TEXT NOT NULL DEFAULT (datetime('now')),
                PRIMARY KEY (fingerprint)
            )
        """)


_ensure_table()


def _make_fingerprint(task_id: str, phase_index: int, sub_task_goals: list[str]) -> str:
    payload = json.dumps({"t": task_id, "p": phase_index, "g": sorted(sub_task_goals)})
    return hashlib.sha256(payload.encode()).hexdigest()[:32]


def check_and_record(task_id: str, phase_index: int, sub_task_goals: list[str]) -> bool:
    """
    Record this phase attempt and return True if a loop is detected.
    A loop is detected when the same fingerprint has been seen ≥ LOOP_THRESHOLD times.
    """
    fp = _make_fingerprint(task_id, phase_index, sub_task_goals)
    with _db() as c:
        row = c.execute("SELECT count FROM phase_fingerprints WHERE fingerprint=?", (fp,)).fetchone()
        if row:
            new_count = row["count"] + 1
            c.execute(
                "UPDATE phase_fingerprints SET count=?, last_seen=datetime('now') WHERE fingerprint=?",
                (new_count, fp),
            )
            return new_count >= LOOP_THRESHOLD
        else:
            c.execute(
                "INSERT INTO phase_fingerprints (fingerprint, task_id, phase_index) VALUES (?,?,?)",
                (fp, task_id, phase_index),
            )
            return False


def clear_for_task(task_id: str) -> None:
    with _db() as c:
        c.execute("DELETE FROM phase_fingerprints WHERE task_id=?", (task_id,))
