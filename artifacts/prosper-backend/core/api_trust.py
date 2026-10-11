"""
API Trust — Phase 7: Security (also Phase 9: Universal API)
=============================================================
Tracks per-API success rate, response time variance, and schema conformance.
APIs below PROSPER_API_TRUST_MIN are rate-limited further and flagged in logs.
"""
from __future__ import annotations
import json
import os
from core.paths import DATA_ROOT
import sqlite3
import time
from contextlib import contextmanager
from pathlib import Path
from threading import Lock

_DB_PATH = Path(os.getenv("PROSPER_WORKSPACE_DIR", DATA_ROOT)) / "api_trust.db"
_LOCK    = Lock()
_MIN_TRUST = int(os.getenv("PROSPER_API_TRUST_MIN", "40"))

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
        CREATE TABLE IF NOT EXISTS api_trust (
            api_name        TEXT PRIMARY KEY,
            calls_total     INTEGER NOT NULL DEFAULT 0,
            calls_success   INTEGER NOT NULL DEFAULT 0,
            calls_schema_ok INTEGER NOT NULL DEFAULT 0,
            total_latency   REAL NOT NULL DEFAULT 0,
            last_call_at    REAL NOT NULL DEFAULT 0
        );
        """)


_ensure_tables()


def record_call(
    api_name: str,
    *,
    success: bool,
    schema_ok: bool = True,
    latency_ms: float = 0,
) -> None:
    with _db() as c:
        c.execute(
            """INSERT INTO api_trust (api_name, calls_total, calls_success, calls_schema_ok, total_latency, last_call_at)
               VALUES (?,1,?,?,?,?)
               ON CONFLICT(api_name) DO UPDATE SET
                 calls_total   = calls_total + 1,
                 calls_success = calls_success + excluded.calls_success,
                 calls_schema_ok = calls_schema_ok + excluded.calls_schema_ok,
                 total_latency = total_latency + excluded.total_latency,
                 last_call_at  = excluded.last_call_at""",
            (api_name, int(success), int(schema_ok), latency_ms, time.time()),
        )


def get_trust_score(api_name: str) -> int:
    """Returns 0–100 trust score. 100 = perfect."""
    with _db() as c:
        row = c.execute("SELECT * FROM api_trust WHERE api_name=?", (api_name,)).fetchone()
    if not row or row["calls_total"] == 0:
        return 75   # new API gets neutral trust
    success_rate  = row["calls_success"] / row["calls_total"]
    schema_rate   = row["calls_schema_ok"] / row["calls_total"]
    score = int((success_rate * 0.6 + schema_rate * 0.4) * 100)
    return max(0, min(100, score))


def is_trusted(api_name: str) -> bool:
    return get_trust_score(api_name) >= _MIN_TRUST


def all_scores() -> list[dict]:
    with _db() as c:
        rows = c.execute("SELECT * FROM api_trust ORDER BY last_call_at DESC").fetchall()
    result = []
    for r in rows:
        ct = r["calls_total"] or 1
        result.append({
            "api_name":       r["api_name"],
            "trust_score":    get_trust_score(r["api_name"]),
            "calls_total":    r["calls_total"],
            "success_rate":   round(r["calls_success"] / ct, 3),
            "schema_ok_rate": round(r["calls_schema_ok"] / ct, 3),
            "avg_latency_ms": round(r["total_latency"] / ct, 1),
            "last_call_at":   r["last_call_at"],
            "trusted":        is_trusted(r["api_name"]),
        })
    return result
