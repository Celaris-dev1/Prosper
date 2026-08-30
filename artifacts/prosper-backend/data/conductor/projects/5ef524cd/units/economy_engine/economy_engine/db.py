"""
Database access wrapper.
Assumes persistence_layer provides a Database class with get_connection().
We use parameterized queries to prevent SQL injection.
"""

import sqlite3
from typing import Any, Dict, List, Optional

class Database:
    """Thin wrapper around sqlite3 with connection management."""
    
    def __init__(self, db_path: str = ':memory:'):
        self.conn = sqlite3.connect(db_path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA foreign_keys = ON")
        self.conn.execute("PRAGMA journal_mode = WAL")
        self._init_tables()
    
    def _init_tables(self) -> None:
        """Create tables if they don't exist."""
        self.conn.executescript("""
            CREATE TABLE IF NOT EXISTS players (
                id INTEGER PRIMARY KEY,
                username TEXT UNIQUE NOT NULL,
                credits REAL NOT NULL DEFAULT 1000,
                location_system INTEGER NOT NULL DEFAULT 0
            );
            CREATE TABLE IF NOT EXISTS inventory (
                player_id INTEGER NOT NULL,
                item_id TEXT NOT NULL,
                quantity INTEGER NOT NULL DEFAULT 0,
                PRIMARY KEY (player_id, item_id),
                FOREIGN KEY (player_id) REFERENCES players(id)
            );
            CREATE TABLE IF NOT EXISTS market_orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                player_id INTEGER NOT NULL,
                item_id TEXT NOT NULL,
                quantity INTEGER NOT NULL,
                price REAL NOT NULL,
                order_type TEXT CHECK(order_type IN ('buy', 'sell')),
                status TEXT DEFAULT 'open',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (player_id) REFERENCES players(id)
            );
            CREATE TABLE IF NOT EXISTS price_history (
                item_id TEXT NOT NULL,
                price REAL NOT NULL,
                timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                PRIMARY KEY (item_id, timestamp)
            );
        """)
        self.conn.commit()
    
    def execute(self, query: str, params: tuple = ()) -> sqlite3.Cursor:
        """Execute a query with parameters."""
        try:
            cur = self.conn.execute(query, params)
            self.conn.commit()
            return cur
        except sqlite3.Error as e:
            raise RuntimeError(f"Database error: {e}") from e
    
    def query(self, query: str, params: tuple = ()) -> List[Dict[str, Any]]:
        """Execute a SELECT query and return list of dicts."""
        cur = self.execute(query, params)
        return [dict(row) for row in cur.fetchall()]
    
    def query_one(self, query: str, params: tuple = ()) -> Optional[Dict[str, Any]]:
        """Execute a SELECT query and return first row as dict."""
        rows = self.query(query, params)
        return rows[0] if rows else None
    
    def close(self) -> None:
        self.conn.close()