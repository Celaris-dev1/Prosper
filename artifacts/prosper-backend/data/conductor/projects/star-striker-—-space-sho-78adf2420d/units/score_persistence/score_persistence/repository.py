import sqlite3
from datetime import datetime
from typing import List, Optional
from .models import Score, ScoreCreate

class ScoreRepository:
    def __init__(self, db_path: str = "scores.db"):
        self.db_path = db_path
        self.conn = sqlite3.connect(self.db_path)
        self.conn.row_factory = sqlite3.Row
        self.create_table()

    def create_table(self):
        with self.conn:
            self.conn.execute("""
                CREATE TABLE IF NOT EXISTS scores (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    player_name TEXT NOT NULL,
                    score INTEGER NOT NULL,
                    created_at TEXT NOT NULL
                )
            """)

    def save_score(self, score_create: ScoreCreate) -> Score:
        created_at = datetime.now().isoformat()
        with self.conn:
            cursor = self.conn.execute(
                "INSERT INTO scores (player_name, score, created_at) VALUES (?, ?, ?)",
                (score_create.player_name, score_create.score, created_at)
            )
            score_id = cursor.lastrowid
        row = self.conn.execute("SELECT * FROM scores WHERE id = ?", (score_id,)).fetchone()
        return self._row_to_score(row)

    def get_top_scores(self, limit: int = 10) -> List[Score]:
        rows = self.conn.execute(
            "SELECT * FROM scores ORDER BY score DESC, created_at ASC LIMIT ?",
            (limit,)
        ).fetchall()
        return [self._row_to_score(row) for row in rows]

    def get_player_best(self, player_name: str) -> Optional[Score]:
        row = self.conn.execute(
            "SELECT * FROM scores WHERE player_name = ? ORDER BY score DESC LIMIT 1",
            (player_name,)
        ).fetchone()
        return self._row_to_score(row) if row else None

    def close(self):
        self.conn.close()

    def _row_to_score(self, row: sqlite3.Row) -> Score:
        return Score(
            id=row["id"],
            player_name=row["player_name"],
            score=row["score"],
            created_at=datetime.fromisoformat(row["created_at"])
        )