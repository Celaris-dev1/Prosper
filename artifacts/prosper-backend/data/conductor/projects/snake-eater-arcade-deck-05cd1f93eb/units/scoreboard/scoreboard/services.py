import sqlite3
from datetime import datetime
from .models import ScoreEntry


class ScoreboardService:
    def __init__(self, db_path: str = ":memory:"):
        self.db_path = db_path
        self._init_db()

    def _get_connection(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self) -> None:
        with self._get_connection() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS scores (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    player_name TEXT NOT NULL,
                    score INTEGER NOT NULL,
                    level INTEGER NOT NULL,
                    timestamp TEXT NOT NULL
                )
                """
            )
            conn.commit()

    def add_score(self, player_name: str, score: int, level: int) -> ScoreEntry:
        if not player_name or not player_name.strip():
            raise ValueError("Player name cannot be empty")
        if len(player_name) > 50:
            raise ValueError("Player name too long")
        if score < 0:
            raise ValueError("Score cannot be negative")
        if level < 1:
            raise ValueError("Level must be at least 1")

        timestamp = datetime.utcnow().isoformat()
        with self._get_connection() as conn:
            cursor = conn.execute(
                "INSERT INTO scores (player_name, score, level, timestamp) VALUES (?, ?, ?, ?)",
                (player_name.strip(), score, level, timestamp),
            )
            conn.commit()
            score_id = cursor.lastrowid
        return self.get_score(score_id)

    def get_score(self, score_id: int) -> ScoreEntry:
        with self._get_connection() as conn:
            row = conn.execute(
                "SELECT * FROM scores WHERE id = ?", (score_id,)
            ).fetchone()
        if row is None:
            raise KeyError(f"Score with id {score_id} not found")
        return self._row_to_entry(row)

    def get_top_scores(self, limit: int = 10) -> list[ScoreEntry]:
        if limit < 1:
            raise ValueError("Limit must be positive")
        with self._get_connection() as conn:
            rows = conn.execute(
                "SELECT * FROM scores ORDER BY score DESC, timestamp ASC LIMIT ?",
                (limit,),
            ).fetchall()
        return [self._row_to_entry(row) for row in rows]

    def delete_score(self, score_id: int) -> None:
        with self._get_connection() as conn:
            cursor = conn.execute("DELETE FROM scores WHERE id = ?", (score_id,))
            conn.commit()
        if cursor.rowcount == 0:
            raise KeyError(f"Score with id {score_id} not found")

    def _row_to_entry(self, row: sqlite3.Row) -> ScoreEntry:
        return ScoreEntry(
            id=row["id"],
            player_name=row["player_name"],
            score=row["score"],
            level=row["level"],
            timestamp=datetime.fromisoformat(row["timestamp"]),
        )