"""
Asset Cache

SQLite-backed local cache for asset results.
Prevents re-downloading the same assets in repeated builds.
"""

import sqlite3
import pickle
from pathlib import Path
from datetime import datetime, timedelta
from typing import Optional

from .asset_result import AssetResult


class AssetCache:
    """SQLite-backed asset cache"""

    def __init__(self, db_path: str = "assets/.cache/asset_cache.db"):
        self.db_path = Path(db_path)
        self._initialize_database()

    def _initialize_database(self):
        """Initialize database and create tables if needed"""
        # Create cache directory
        self.db_path.parent.mkdir(parents=True, exist_ok=True)

        with self._connect() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS asset_cache (
                    entity_id TEXT NOT NULL,
                    source_url TEXT NOT NULL,
                    result_data BLOB NOT NULL,
                    timestamp DATETIME NOT NULL,
                    PRIMARY KEY (entity_id, source_url)
                )
            """)
            conn.commit()

    def _connect(self):
        """Create database connection"""
        return sqlite3.connect(str(self.db_path))

    def get(self, entity_id: str, source_url: str) -> Optional[AssetResult]:
        """Get cached result if available and not expired"""
        with self._connect() as conn:
            cursor = conn.cursor()

            # Get cached entry
            cursor.execute("""
                SELECT result_data, timestamp
                FROM asset_cache
                WHERE entity_id = ? AND source_url = ?
            """, (entity_id, source_url))

            result = cursor.fetchone()
            if not result:
                return None

            result_data, timestamp_str = result
            timestamp = datetime.fromisoformat(timestamp_str)

            # Check if expired (30 days)
            if datetime.now() - timestamp > timedelta(days=30):
                # Remove expired entry
                cursor.execute("""
                    DELETE FROM asset_cache
                    WHERE entity_id = ? AND source_url = ?
                """, (entity_id, source_url))
                conn.commit()
                return None

            # Deserialize result
            try:
                asset_result = pickle.loads(result_data)
            except Exception as e:
                print(f"❌ Failed to deserialize cached result: {e}")
                return None

            # Cache can point at STALE files: the router returns a cached
            # result that references a previous run's local_path (e.g. the
            # old craft_cargoA.glb). If the file no longer exists on disk,
            # treat the entry as invalid so the router re-routes dynamically
            # and the improved picker picks a fresh, distinct match.
            if asset_result.file_path and not Path(asset_result.file_path).exists():
                # Drop the stale entry entirely (transient poison).
                try:
                    with self._connect() as conn:
                        conn.cursor().execute(
                            "DELETE FROM asset_cache WHERE entity_id = ? AND source_url = ?",
                            (entity_id, source_url))
                        conn.commit()
                except Exception:
                    pass
                return None

            return asset_result

    def set(self, result: AssetResult):
        """Store result in cache"""
        with self._connect() as conn:
            cursor = conn.cursor()

            # Serialize result
            result_data = pickle.dumps(result)
            timestamp = datetime.now().isoformat()

            # Insert or replace
            cursor.execute("""
                INSERT OR REPLACE INTO asset_cache
                (entity_id, source_url, result_data, timestamp)
                VALUES (?, ?, ?, ?)
            """, (result.entity_id, result.source_url, result_data, timestamp))

            conn.commit()

    def clear(self):
        """Clear entire cache"""
        with self._connect() as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM asset_cache")
            conn.commit()

    def get_stats(self) -> dict:
        """Get cache statistics"""
        with self._connect() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM asset_cache")
            count = cursor.fetchone()[0]
            return {"entry_count": count}