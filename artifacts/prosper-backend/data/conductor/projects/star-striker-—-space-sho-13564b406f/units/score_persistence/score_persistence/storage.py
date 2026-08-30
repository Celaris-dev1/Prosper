"""Storage backends for score persistence."""

import os
import sqlite3
from abc import ABC, abstractmethod
from typing import List, Optional

from .models import ScoreEntry


class Storage(ABC):
    """Abstract base class for score storage."""

    @abstractmethod
    def add_score(self, entry: ScoreEntry) -> None:
        """Persist a score entry."""
        raise NotImplementedError

    @abstractmethod
    def get_top_scores(self, limit: int = 10) -> List[ScoreEntry]:
        """Return the top `limit` scores, highest first."""
        raise NotImplementedError


class SQLiteStorage(Storage):
    """SQLite-backed storage using parameterized queries."""

    def __init__(self, db_path: str = "scores.db") -> None:
        """Initialize storage and create table if needed.

        Args:
            db_path: Path to the SQLite database file.
        """
        self.db_path = db_path
        self._init_db()

    def _init_db(self) -> None:
        """Create the scores table if it does not exist."""
        with self._connect() as conn:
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

    def _connect(self) -> sqlite3.Connection:
        """Create a new database connection."""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def add_score(self, entry: ScoreEntry) -> None:
        """Insert a score entry."""
        with self._connect() as conn:
            conn.execute(
                "INSERT INTO scores (player_name, score, timestamp) VALUES (?, ?, ?)",
                (entry.player_name.strip(), entry.score, entry.timestamp.isoformat()),
            )

    def get_top_scores(self, limit: int = 10) -> List[ScoreEntry]:
        """Fetch top scores ordered by score descending, then timestamp ascending."""
        if limit <= 0:
            raise ValueError("limit must be positive")
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT player_name, score, timestamp
                FROM scores
                ORDER BY score DESC, timestamp ASC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
        return [
            ScoreEntry(
                player_name=row["player_name"],
                score=row["score"],
                timestamp=datetime.fromisoformat(row["timestamp"]),
            )
            for row in rows
        ]


def create_default_storage(db_path: Optional[str] = None) -> Storage:
    """Create a storage instance using a default path or environment override.

    Args:
        db_path: Optional explicit path. If not provided, uses the
            SCORE_DB_PATH environment variable or 'scores.db'.
    """
    if db_path is None:
        db_path = os.getenv("SCORE_DB_PATH", "scores.db")
    return SQLiteStorage(db_path)