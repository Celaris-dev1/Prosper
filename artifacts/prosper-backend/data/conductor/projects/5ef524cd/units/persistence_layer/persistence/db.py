import sqlite3
from pathlib import Path

def get_connection(db_path: str = "space_mmo.db") -> sqlite3.Connection:
    """Create a connection to the SQLite database and enable WAL mode."""
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA foreign_keys=ON;")
    return conn

def init_db(conn: sqlite3.Connection) -> None:
    """Initialize the database schema from schema.sql."""
    schema_path = Path(__file__).parent / "schema.sql"
    with open(schema_path, "r") as f:
        schema_sql = f.read()
    conn.executescript(schema_sql)
    conn.commit()

def close_connection(conn: sqlite3.Connection) -> None:
    """Close the database connection."""
    if conn:
        conn.close()