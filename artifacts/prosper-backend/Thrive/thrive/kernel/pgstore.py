"""PostgreSQL store — same narrow interface, durable source of truth at
scale (assessment 2.2). Implements only the primitives; every helper
lives on StoreBase verbatim, so callers never know the difference.

Schema is the SQLite SCHEMA with pragmas stripped; TEXT ids and ISO-8601
timestamps carry over unchanged. Parameter style translates ? -> %s.
"""
from __future__ import annotations

import re
from pathlib import Path

from .store import SCHEMA, StoreBase

_PG_SCHEMA = re.sub(r"^PRAGMA.*?;\s*$", "", SCHEMA,
                    flags=re.MULTILINE | re.IGNORECASE)

# sqlite AUTOINCREMENT/oddities don't appear in the schema; but INTEGER
# PRIMARY KEY semantics do not exist here either — all PKs are TEXT.
_PH_RE = re.compile(r"\?")


class PgStore(StoreBase):
    """Drop-in for Store when settings.db_backend == 'postgres'.

    Single connection + RLock mirrors the SQLite concurrency model;
    scale-out (pooling) can be layered later without interface changes.
    """

    def __init__(self, dsn: str, data_dir: Path | None = None):
        import psycopg2
        import psycopg2.extras
        import threading
        # compatibility shim: some helpers derive the workspace from
        # db_path's parent (SQLite habit)
        self.db_path = Path(data_dir) / "thrive.postgres" \
            if data_dir else Path("/tmp/thrive.postgres")
        self._lock = threading.RLock()
        self._conn = psycopg2.connect(dsn)
        self._conn.autocommit = False
        with self._lock:
            with self._conn.cursor() as cur:
                cur.execute(_PG_SCHEMA)
            self._conn.commit()

    # -- primitives ---------------------------------------------------------

    @staticmethod
    def _sql(sql: str) -> str:
        return _PH_RE.sub("%s", sql)

    def execute(self, sql: str, params: tuple = ()) -> None:
        with self._lock:
            with self._conn.cursor() as cur:
                cur.execute(self._sql(sql), params)
            self._conn.commit()

    def query(self, sql: str, params: tuple = ()) -> list[dict]:
        import psycopg2.extras
        with self._lock:
            with self._conn.cursor() as cur:
                cur.execute(self._sql(sql), params)
                cols = [d[0] for d in cur.description or ()]
                rows = cur.fetchall()
            self._conn.rollback()   # pure reads leave no state
        return [dict(zip(cols, r)) for r in rows]

    def insert(self, table: str, row: dict) -> dict:
        row = dict(row)
        cols = set(self._table_columns(table))
        if "id" in cols:
            from ..ids import new_id
            row.setdefault("id", new_id(table[:-1]))
        unknown = set(row) - cols
        if unknown:
            raise ValueError(f"{table}: unknown columns {unknown}")
        names = ", ".join(row.keys())
        ph = ", ".join(["%s"] * len(row))
        self.execute(f"INSERT INTO {table} ({names}) VALUES ({ph})",
                     tuple(row.values()))
        return row

    def update(self, table: str, row_id: str, changes: dict) -> None:
        sets = ", ".join(f"{k}=%s" for k in changes)
        self.execute(f"UPDATE {table} SET {sets} WHERE id=%s",
                     (*changes.values(), row_id))

    def _ph(self) -> str:
        return "%s"

    def _table_columns(self, table: str) -> set:
        rows = self.query(
            "SELECT column_name FROM information_schema.columns "
            "WHERE table_name=%s", (table,))
        return {r["column_name"] for r in rows}

    def close(self) -> None:
        with self._lock:
            self._conn.close()
