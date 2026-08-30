"""Business logic for score persistence using SQLite."""
import sqlite3
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from typing import Iterator, List, Optional

from .models import Score, ScoreCreate, ScoreUpdate

# Default database path (can be overridden via environment variable)
DB_PATH = Path(__file__).parent / "scores.db"


@contextmanager
def get_db_connection(db_path: Optional[Path] = None) -> Iterator[sqlite3.Connection]:
    """Context manager for a SQLite connection with row factory."""
    path = db_path or DB_PATH
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db(db_path: Optional[Path] = None) -> None:
    """Create the scores table if it doesn't exist."""
    with get_db_connection(db_path) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS scores (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                player_name TEXT NOT NULL,
                score INTEGER NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )


def _row_to_score(row: sqlite3.Row) -> Score:
    """Convert a sqlite3.Row to a Score model."""
    return Score(
        id=row["id"],
        player_name=row["player_name"],
        score=row["score"],
        created_at=datetime.fromisoformat(row["created_at"]),
    )


def create_score(score_data: ScoreCreate, db_path: Optional[Path] = None) -> Score:
    """Insert a new score and return the created record."""
    init_db(db_path)
    created_at = datetime.utcnow().isoformat()
    with get_db_connection(db_path) as conn:
        cursor = conn.execute(
            "INSERT INTO scores (player_name, score, created_at) VALUES (?, ?, ?)",
            (score_data.player_name, score_data.score, created_at),
        )
        row = conn.execute(
            "SELECT * FROM scores WHERE id = ?", (cursor.lastrowid,)
        ).fetchone()
    return _row_to_score(row)


def get_score(score_id: int, db_path: Optional[Path] = None) -> Optional[Score]:
    """Retrieve a score by ID."""
    init_db(db_path)
    with get_db_connection(db_path) as conn:
        row = conn.execute("SELECT * FROM scores WHERE id = ?", (score_id,)).fetchone()
    return _row_to_score(row) if row else None


def list_scores(
    limit: int = 100, offset: int = 0, db_path: Optional[Path] = None
) -> List[Score]:
    """List scores with pagination, ordered by score descending."""
    init_db(db_path)
    with get_db_connection(db_path) as conn:
        rows = conn.execute(
            "SELECT * FROM scores ORDER BY score DESC LIMIT ? OFFSET ?",
            (limit, offset),
        ).fetchall()
    return [_row_to_score(row) for row in rows]


def update_score(
    score_id: int, score_update: ScoreUpdate, db_path: Optional[Path] = None
) -> Optional[Score]:
    """Update an existing score. Returns None if not found."""
    init_db(db_path)
    existing = get_score(score_id, db_path)
    if not existing:
        return None

    new_player_name = score_update.player_name or existing.player_name
    new_score = score_update.score if score_update.score is not None else existing.score

    with get_db_connection(db_path) as conn:
        conn.execute(
            "UPDATE scores SET player_name = ?, score = ? WHERE id = ?",
            (new_player_name, new_score, score_id),
        )
        row = conn.execute(
            "SELECT * FROM scores WHERE id = ?", (score_id,)
        ).fetchone()
    return _row_to_score(row)


def delete_score(score_id: int, db_path: Optional[Path] = None) -> bool:
    """Delete a score by ID. Returns True if deleted, False if not found."""
    init_db(db_path)
    with get_db_connection(db_path) as conn:
        cursor = conn.execute("DELETE FROM scores WHERE id = ?", (score_id,))
        return cursor.rowcount > 0