"""
Cognitive Checkpoint — Phase 2: PRE Stability
==============================================
Persists mid-phase sub-task results so an autonomous task can resume
from the last completed sub-task after a crash instead of restarting from scratch.
"""
from __future__ import annotations
import json
import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from threading import Lock
from typing import Any, Optional

_DB_PATH = Path(os.getenv("PROSPER_WORKSPACE_DIR", "/home/prosper/Desktop/Prosper/artifacts/prosper-backend/data")) / "autonomous_tasks.db"
_LOCK    = Lock()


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
            CREATE TABLE IF NOT EXISTS phase_checkpoints (
                task_id         TEXT NOT NULL,
                phase_index     INTEGER NOT NULL,
                subtask_index   INTEGER NOT NULL,
                subtask_goal    TEXT NOT NULL,
                result_json     TEXT NOT NULL,
                saved_at        TEXT NOT NULL DEFAULT (datetime('now')),
                PRIMARY KEY (task_id, phase_index, subtask_index)
            )
        """)


_ensure_table()


def save(task_id: str, phase_index: int, subtask_index: int, subtask_goal: str, result: Any) -> None:
    with _db() as c:
        c.execute(
            """INSERT OR REPLACE INTO phase_checkpoints
               (task_id, phase_index, subtask_index, subtask_goal, result_json)
               VALUES (?,?,?,?,?)""",
            (task_id, phase_index, subtask_index, subtask_goal, json.dumps(result, default=str)),
        )


def load(task_id: str, phase_index: int) -> dict[int, Any]:
    """Return {subtask_index: result} for a given task phase."""
    with _db() as c:
        rows = c.execute(
            "SELECT subtask_index, result_json FROM phase_checkpoints WHERE task_id=? AND phase_index=?",
            (task_id, phase_index),
        ).fetchall()
    return {r["subtask_index"]: json.loads(r["result_json"]) for r in rows}


def last_completed_subtask(task_id: str, phase_index: int) -> int:
    """Return the highest subtask_index that completed, or -1 if none."""
    with _db() as c:
        row = c.execute(
            "SELECT MAX(subtask_index) as mx FROM phase_checkpoints WHERE task_id=? AND phase_index=?",
            (task_id, phase_index),
        ).fetchone()
    return row["mx"] if row and row["mx"] is not None else -1


def clear_phase(task_id: str, phase_index: int) -> None:
    with _db() as c:
        c.execute(
            "DELETE FROM phase_checkpoints WHERE task_id=? AND phase_index=?",
            (task_id, phase_index),
        )


def clear_task(task_id: str) -> None:
    with _db() as c:
        c.execute("DELETE FROM phase_checkpoints WHERE task_id=?", (task_id,))
