"""
API Capability Map — Phase 9: Universal API Layer
==================================================
Maps semantic capabilities (e.g. "send_email", "search_web") to registered
API name + endpoint. Allows LLM to invoke capabilities without knowing
which API is currently registered for that function.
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
from typing import Any, Optional

_DB_PATH = Path(os.getenv("PROSPER_WORKSPACE_DIR", DATA_ROOT)) / "api_trust.db"
_LOCK    = Lock()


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
        c.execute("""
            CREATE TABLE IF NOT EXISTS capability_map (
                capability  TEXT PRIMARY KEY,
                api_name    TEXT NOT NULL,
                endpoint    TEXT NOT NULL,
                method      TEXT NOT NULL DEFAULT 'POST',
                param_map   TEXT NOT NULL DEFAULT '{}',
                updated_at  REAL NOT NULL DEFAULT 0
            )
        """)


_ensure_tables()


def register(capability: str, api_name: str, endpoint: str, method: str = "POST", param_map: dict = None) -> None:
    with _db() as c:
        c.execute(
            """INSERT OR REPLACE INTO capability_map (capability, api_name, endpoint, method, param_map, updated_at)
               VALUES (?,?,?,?,?,?)""",
            (capability, api_name, endpoint, method.upper(), json.dumps(param_map or {}), time.time()),
        )


def resolve(capability: str) -> Optional[dict]:
    """Return the API routing config for a capability, or None."""
    with _db() as c:
        row = c.execute(
            "SELECT * FROM capability_map WHERE capability=?", (capability,)
        ).fetchone()
    if not row:
        return None
    return {
        "capability": row["capability"],
        "api_name":   row["api_name"],
        "endpoint":   row["endpoint"],
        "method":     row["method"],
        "param_map":  json.loads(row["param_map"] or "{}"),
    }


def all_capabilities() -> list[dict]:
    with _db() as c:
        rows = c.execute("SELECT * FROM capability_map ORDER BY capability").fetchall()
    return [dict(r) for r in rows]


def unregister(capability: str) -> None:
    with _db() as c:
        c.execute("DELETE FROM capability_map WHERE capability=?", (capability,))
