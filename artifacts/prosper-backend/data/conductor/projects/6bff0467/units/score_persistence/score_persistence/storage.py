import sqlite3
from contextlib import contextmanager
from typing import List
from datetime import datetime

from .models import ScoreCreate, ScoreEntry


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

    def _init_db(self) -> None:
        with self._get_conn() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS scores (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    player_name TEXT NOT NULL,
                    score INTEGER NOT NULL,
                    timestamp TEXT NOT NULL
                )
                """
            )

    def add_score(self, score: ScoreCreate) -> ScoreEntry:
        timestamp = datetime.utcnow().isoformat()
        with self._get_conn() as conn:
            cur = conn.execute(
                "INSERT INTO scores (player_name, score, timestamp) VALUES (?, ?, ?)",
                (score.player_name, score.score, timestamp),
            )
            new_id = cur.lastrowid
        return ScoreEntry(
            id=new_id,
            player_name=score.player_name,
            score=score.score,
            timestamp=datetime.fromisoformat(timestamp),
        )

    def get_top_scores(self, limit: int = 10) -> List[ScoreEntry]:
        with self._get_conn() as conn:
            rows = conn.execute(
                """
                SELECT id, player_name, score, timestamp
                FROM scores
                ORDER BY score DESC, timestamp ASC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
        return [self._row_to_entry(row) for row in rows]

    def get_all_scores(self) -> List[ScoreEntry]:
        with self._get_conn() as conn:
            rows = conn.execute(
                """
                SELECT id, player_name, score, timestamp
                FROM scores
                ORDER BY score DESC, timestamp ASC
                """
            ).fetchall()
        return [self._row_to_entry(row) for row in rows]

    def clear_scores(self) -> None:
        with self._get_conn() as conn:
            conn.execute("DELETE FROM scores")

    @staticmethod
    def _row_to_entry(row) -> ScoreEntry:
        return ScoreEntry(
            id=row["id"],
            player_name=row["player_name"],
            score=row["score"],
            timestamp=datetime.fromisoformat(row["timestamp"]),
        )