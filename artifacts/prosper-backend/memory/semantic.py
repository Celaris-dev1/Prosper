"""
SemanticMemory — persistent keyword-based memory with optional embeddings.
Falls back to keyword search when embeddings are unavailable.
"""
from __future__ import annotations
import asyncio
import json
import os
import sqlite3
from pathlib import Path
from typing import Any, Dict, List, Optional


class SemanticMemory:
    """
    Persistent semantic memory that stores text entries with metadata.
    Uses SQLite for persistence by default, with optional vector embeddings.
    """

    def __init__(self, db_path: Optional[str] = None):
        """
        Initialize SemanticMemory.

        Args:
            db_path: Optional path to SQLite database. Defaults to data/semantic_memory.db
        """
        self.db_path = db_path or str(Path(__file__).parent.parent / "data" / "semantic_memory.db")
        self._store: List[Dict[str, Any]] = []  # In-memory cache
        self._initialized = False

        # Ensure directory exists
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)

        # Initialize database
        self._init_db()

    def _init_db(self) -> None:
        """Initialize the SQLite database with required tables."""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS memory_entries (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    text TEXT NOT NULL,
                    metadata TEXT NOT NULL,
                    topic TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_memory_text ON memory_entries(text)
            """)
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_memory_topic ON memory_entries(topic)
            """)
            conn.commit()

        # Load existing entries into memory cache
        self._load_cache()
        self._initialized = True

    def _load_cache(self) -> None:
        """Load all entries from database into in-memory cache."""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT text, metadata, topic FROM memory_entries")
                rows = cursor.fetchall()
                for text, metadata_str, topic in rows:
                    metadata = json.loads(metadata_str) if metadata_str else {}
                    entry = {"text": text, "meta": metadata}
                    if topic:
                        entry["topic"] = topic
                    self._store.append(entry)
        except Exception as e:
            print(f"Warning: Failed to load semantic memory cache: {e}")
            self._store = []

    async def add(self, text: str, metadata: Optional[Dict[str, Any]] = None) -> None:
        """
        Add a text entry to the memory.

        Args:
            text: The text content to store
            metadata: Optional metadata dictionary
        """
        entry = {"text": text, "meta": metadata or {}}
        self._store.append(entry)

        # Persist to database
        self._save_entry(text, metadata or {})

    def _save_entry(self, text: str, metadata: Dict[str, Any]) -> None:
        """Save a single entry to the database."""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                metadata_str = json.dumps(metadata)
                cursor.execute(
                    """INSERT INTO memory_entries (text, metadata, topic) VALUES (?, ?, ?)""",
                    (text, metadata_str, metadata.get("topic"))
                )
                conn.commit()
        except Exception as e:
            print(f"Warning: Failed to persist semantic memory entry: {e}")

    async def search(self, query: str, top_k: int = 5) -> List[Dict[str, Any]]:
        """
        Search for entries matching the query.

        Args:
            query: Search query string
            top_k: Maximum number of results to return

        Returns:
            List of matching entries with scores
        """
        q = query.lower()
        scored = []
        for item in self._store:
            score = sum(1 for w in q.split() if w in item["text"].lower())
            if score > 0:
                scored.append((score, item))
        scored.sort(key=lambda x: x[0], reverse=True)
        return [item for _, item in scored[:top_k]]

    async def delete(self, filter_fn=None) -> int:
        """
        Delete entries matching the filter function.

        Args:
            filter_fn: Function that takes an entry dict and returns True to delete

        Returns:
            Number of entries deleted
        """
        if filter_fn is None:
            return 0

        before = len(self._store)

        # Delete from database
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                # Get all entries and filter
                cursor.execute("SELECT id, text, metadata FROM memory_entries")
                rows = cursor.fetchall()
                to_delete = []
                for row_id, text, metadata_str in rows:
                    metadata = json.loads(metadata_str) if metadata_str else {}
                    entry = {"text": text, "meta": metadata}
                    if filter_fn(entry):
                        to_delete.append(row_id)

                for row_id in to_delete:
                    cursor.execute("DELETE FROM memory_entries WHERE id = ?", (row_id,))
                conn.commit()
        except Exception as e:
            print(f"Warning: Failed to delete from semantic memory database: {e}")

        # Update in-memory cache
        self._store = [i for i in self._store if not filter_fn(i)]
        return before - len(self._store)

    def count(self) -> int:
        """Return the number of entries in memory."""
        return len(self._store)

    async def flush(self) -> None:
        """
        Flush all in-memory entries to persistent storage.
        This ensures all entries are saved to disk.
        """
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()

                # Clear existing entries (we'll re-insert from cache)
                cursor.execute("DELETE FROM memory_entries")

                # Re-insert all entries from cache
                for entry in self._store:
                    text = entry.get("text", "")
                    metadata = entry.get("meta", {})
                    metadata_str = json.dumps(metadata)
                    topic = metadata.get("topic")
                    cursor.execute(
                        """INSERT INTO memory_entries (text, metadata, topic) VALUES (?, ?, ?)""",
                        (text, metadata_str, topic)
                    )

                conn.commit()
        except Exception as e:
            print(f"Error flushing semantic memory: {e}")
            raise

    async def read_back_check(self, topic: str) -> bool:
        """
        Perform a read-back verification to confirm data is persisted.

        Args:
            topic: Topic to check

        Returns:
            True if entries for this topic exist in persistent storage
        """
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute(
                    """SELECT COUNT(*) FROM memory_entries WHERE topic = ?""",
                    (topic,)
                )
                count = cursor.fetchone()[0]
                return count > 0
        except Exception as e:
            print(f"Error during read-back check: {e}")
            return False

    def get_all_entries(self) -> List[Dict[str, Any]]:
        """Get all entries from memory (for UI display)."""
        return [dict(entry) for entry in self._store]

    def get_entries_by_topic(self, topic: str) -> List[Dict[str, Any]]:
        """Get all entries for a specific topic."""
        return [
            dict(entry) for entry in self._store
            if entry.get("meta", {}).get("topic") == topic or entry.get("topic") == topic
        ]
