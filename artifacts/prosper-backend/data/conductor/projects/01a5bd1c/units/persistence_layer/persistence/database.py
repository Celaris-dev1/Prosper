import sqlite3
from pathlib import Path
from typing import Any, Optional, Union

class DatabaseManager:
    """Manages SQLite connection with WAL mode and foreign keys."""

    def __init__(self, db_path: Union[str, Path] = "mmo.db"):
        self.db_path = str(db_path)
        self.connection: Optional[sqlite3.Connection] = None

    def connect(self) -> sqlite3.Connection:
        """Open a connection and configure PRAGMAs."""
        if self.connection is not None:
            return self.connection
        self.connection = sqlite3.connect(self.db_path)
        self.connection.row_factory = sqlite3.Row
        self.connection.execute("PRAGMA foreign_keys = ON")
        self.connection.execute("PRAGMA journal_mode = WAL")
        return self.connection

    def close(self) -> None:
        """Close the connection if open."""
        if self.connection is not None:
            self.connection.close()
            self.connection = None

    def execute(self, query: str, params: tuple = ()) -> sqlite3.Cursor:
        """Execute a query with parameters."""
        conn = self.connect()
        cursor = conn.execute(query, params)
        return cursor

    def executemany(self, query: str, params_list: list[tuple]) -> sqlite3.Cursor:
        """Execute a query for many parameter sets."""
        conn = self.connect()
        cursor = conn.executemany(query, params_list)
        return cursor

    def commit(self) -> None:
        """Commit the current transaction."""
        if self.connection:
            self.connection.commit()

    def rollback(self) -> None:
        """Rollback the current transaction."""
        if self.connection:
            self.connection.rollback()

    def initialize_schema(self, schema_path: Union[str, Path] = "schema.sql") -> None:
        """Execute the schema SQL file to create tables if they don't exist."""
        schema_path = Path(schema_path)
        if not schema_path.is_absolute():
            schema_path = Path(__file__).parent / schema_path
        with open(schema_path, "r") as f:
            schema_sql = f.read()
        self.connect().executescript(schema_sql)
        self.commit()

    def __enter__(self) -> "DatabaseManager":
        self.connect()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        if exc_type is None:
            self.commit()
        else:
            self.rollback()
        self.close()