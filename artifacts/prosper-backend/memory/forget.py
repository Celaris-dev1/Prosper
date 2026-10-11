"""
Forget Engine — Phase 3: Memory Coherence
==========================================
Maintains a crystal_access_log. When the store exceeds PROSPER_MEMORY_MAX_CRYSTALS,
scores each crystal by (access_count × recency_weight × quality_score) and marks
lowest-scoring unpinned crystals as 'archived' — removed from L2 hooks + vector store
but their Telegram file_id is retained for future recovery.
"""
from __future__ import annotations
import json
import math
import os
from core.paths import DATA_ROOT
import sqlite3
import time
from contextlib import contextmanager
from pathlib import Path
from threading import Lock
from typing import Optional

_DB_PATH = Path(os.getenv("PROSPER_WORKSPACE_DIR", DATA_ROOT)) / "memory_meta.db"
_LOCK    = Lock()
_MAX_CRYSTALS = int(os.getenv("PROSPER_MEMORY_MAX_CRYSTALS", "10000"))


@contextmanager
def _db():
    with _LOCK:
        conn = sqlite3.connect(str(_DB_PATH), timeout=10)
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


def _ensure_tables() -> None:
    with _db() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS crystal_access_log (
            crystal_id      TEXT PRIMARY KEY,
            quality_score   REAL NOT NULL DEFAULT 50,
            access_count    INTEGER NOT NULL DEFAULT 0,
            last_accessed   REAL NOT NULL DEFAULT 0,
            created_at      REAL NOT NULL DEFAULT 0,
            pinned          INTEGER NOT NULL DEFAULT 0,
            archived        INTEGER NOT NULL DEFAULT 0
        );
        """)


_ensure_tables()


def register(crystal_id: str, quality_score: float) -> None:
    with _db() as c:
        c.execute(
            """INSERT OR IGNORE INTO crystal_access_log
               (crystal_id, quality_score, created_at, last_accessed)
               VALUES (?,?,?,?)""",
            (crystal_id, quality_score, time.time(), time.time()),
        )


def record_access(crystal_id: str) -> None:
    with _db() as c:
        c.execute(
            """INSERT INTO crystal_access_log (crystal_id, access_count, last_accessed)
               VALUES (?,1,?)
               ON CONFLICT(crystal_id) DO UPDATE SET
                 access_count = access_count + 1,
                 last_accessed = excluded.last_accessed""",
            (crystal_id, time.time()),
        )


def pin(crystal_id: str) -> None:
    with _db() as c:
        c.execute("UPDATE crystal_access_log SET pinned=1 WHERE crystal_id=?", (crystal_id,))


def _importance(row) -> float:
    now = time.time()
    age_days = max(0, (now - (row["last_accessed"] or now)) / 86400)
    recency = math.exp(-0.01 * age_days)   # half-life ~70 days
    return (row["access_count"] + 1) * recency * (row["quality_score"] / 100)


async def maybe_evict(semantic, working) -> list[str]:
    """
    Check if crystal count exceeds the limit and evict the lowest-importance
    unpinned crystals. Returns list of evicted crystal_ids.
    """
    with _db() as c:
        total = c.execute(
            "SELECT COUNT(*) as n FROM crystal_access_log WHERE archived=0"
        ).fetchone()["n"]

    if total <= _MAX_CRYSTALS:
        return []

    evict_count = total - _MAX_CRYSTALS
    with _db() as c:
        rows = c.execute(
            "SELECT * FROM crystal_access_log WHERE archived=0 AND pinned=0"
        ).fetchall()

    scored = sorted(rows, key=_importance)
    to_evict = [r["crystal_id"] for r in scored[:evict_count]]

    for cid in to_evict:
        try:
            await semantic.remove_crystal(cid)
        except Exception:
            pass
        try:
            await working.remove_crystal_hook(cid)
        except Exception:
            pass
        with _db() as c:
            c.execute("UPDATE crystal_access_log SET archived=1 WHERE crystal_id=?", (cid,))

    return to_evict


def stats() -> dict:
    with _db() as c:
        row = c.execute(
            "SELECT COUNT(*) as total, "
            "SUM(CASE WHEN archived=0 THEN 1 ELSE 0 END) as live, "
            "SUM(CASE WHEN pinned=1 THEN 1 ELSE 0 END) as pinned, "
            "SUM(CASE WHEN archived=1 THEN 1 ELSE 0 END) as archived "
            "FROM crystal_access_log"
        ).fetchone()
    return {
        "total": row["total"] or 0,
        "live": row["live"] or 0,
        "pinned": row["pinned"] or 0,
        "archived": row["archived"] or 0,
        "max_crystals": _MAX_CRYSTALS,
    }
