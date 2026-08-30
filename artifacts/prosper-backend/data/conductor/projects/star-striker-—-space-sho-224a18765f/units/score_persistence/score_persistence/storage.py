import sqlite3
from contextlib import contextmanager
from typing import List, Optional

from .models import ScoreEntry


class ScoreStorage:
    def __init__(self, db_path: str = "scores.db"):
        self.db_path = db_path
        self._init_db()

    @contextmanager
    def _get_conn(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        finally:
            conn.close()

    def _init_db(self):
        with self._get_conn() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS scores (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    player_name TEXT NOT NULL,
                    score INTEGER NOT NULL,
                    level INTEGER NOT NULL,
                    timestamp TEXT NOT NULL
                )
            """)
            conn.execute("CREATE INDEX IF NOT EXISTS idx_scores_score ON scores(score DESC)")

    def add_score(self, entry: ScoreEntry) -> int:
        with self._get_conn() as conn:
            cur = conn.execute(
                "INSERT INTO scores (player_name, score, level, timestamp) VALUES (?, ?, ?, ?)",
                (entry.player_name, entry.score, entry.level, entry.timestamp)
            )
            return cur.lastrowid

    def get_top_scores(self, limit: int = 10) -> List[ScoreEntry]:
        if limit < 1:
            raise ValueError("limit must be positive")
        with self._get_conn() as conn:
            rows = conn.execute(
                "SELECT player_name, score, level, timestamp FROM scores ORDER BY score DESC, timestamp ASC LIMIT ?",
                (limit,)
            ).fetchall()
        return [ScoreEntry(**dict(row)) for row in rows]

    def get_player_best(self, player_name: str) -> Optional[ScoreEntry]:
        with self._get_conn() as conn:
            row = conn.execute(
                "SELECT player_name, score, level, timestamp FROM scores WHERE player_name = ? ORDER BY score DESC LIMIT 1",
                (player_name,)
            ).fetchone()
        return ScoreEntry(**dict(row)) if row else None

    def get_player_scores(self, player_name: str, limit: int = 10) -> List[ScoreEntry]:
        if limit < 1:
            raise ValueError("limit must be positive")
        with self._get_conn() as conn:
            rows = conn.execute(
                "SELECT player_name, score, level, timestamp FROM scores WHERE player_name = ? ORDER BY timestamp DESC LIMIT ?",
                (player_name, limit)
            ).fetchall()
        return [ScoreEntry(**dict(row)) for row in rows]