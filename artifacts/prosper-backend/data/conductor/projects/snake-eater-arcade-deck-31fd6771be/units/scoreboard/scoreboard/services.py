"""Business logic for the scoreboard service."""
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import List, Optional

from .models import ScoreCreate, ScoreEntry

DB_PATH = Path(__file__).resolve().parent.parent / "scoreboard.db"
DB_INIT_SQL = """
CREATE TABLE IF NOT EXISTS scores (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    player_name TEXT NOT NULL,
    score INTEGER NOT NULL,
    level INTEGER NOT NULL DEFAULT 1,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
"""


def _get_connection() -> sqlite3.Connection:
    """Create a database connection and ensure schema exists."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute(DB_INIT_SQL)
    conn.commit()
    return conn


class ScoreboardService:
    """Handles persistence and retrieval of high scores."""

    def submit_score(self, data: ScoreCreate) -> ScoreEntry:
        """Insert a new score and return the created entry."""
        with _get_connection() as conn:
            cursor = conn.execute(
                "INSERT INTO scores (player_name, score, level) VALUES (?, ?, ?)",
                (data.player_name, data.score, data.level),
            )
            conn.commit()
            row = conn.execute(
                "SELECT id, player_name, score, level, created_at FROM scores WHERE id = ?",
                (cursor.lastrowid,),
            ).fetchone()
        return self._row_to_entry(row)

    def get_top_scores(self, limit: int = 10, offset: int = 0) -> List[ScoreEntry]:
        """Return top scores ordered by score descending, then by date."""
        with _get_connection() as conn:
            rows = conn.execute(
                """
                SELECT id, player_name, score, level, created_at
                FROM scores
                ORDER BY score DESC, created_at ASC
                LIMIT ? OFFSET ?
                """,
                (limit, offset),
            ).fetchall()
        return [self._row_to_entry(row) for row in rows]

    def get_score(self, score_id: int) -> Optional[ScoreEntry]:
        """Fetch a single score by ID."""
        with _get_connection() as conn:
            row = conn.execute(
                "SELECT id, player_name, score, level, created_at FROM scores WHERE id = ?",
                (score_id,),
            ).fetchone()
        return self._row_to_entry(row) if row else None

    def delete_score(self, score_id: int) -> bool:
        """Delete a score by ID. Returns True if deleted, False if not found."""
        with _get_connection() as conn:
            cursor = conn.execute("DELETE FROM scores WHERE id = ?", (score_id,))
            conn.commit()
            return cursor.rowcount > 0

    @staticmethod
    def _row_to_entry(row: sqlite3.Row) -> ScoreEntry:
        """Convert a sqlite row to a ScoreEntry."""
        return ScoreEntry(
            id=row["id"],
            player_name=row["player_name"],
            score=row["score"],
            level=row["level"],
            created_at=datetime.fromisoformat(row["created_at"]),
        )