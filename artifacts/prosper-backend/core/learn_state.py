"""
LearningState (v2 — T2-F upgrade) — durable, disk-canonical store of what
Prosper has learned.

Upgrade T2-F: SQLite replaces the flat JSON file.

  Problem:  learning_state.json was loaded entirely on every /learn call.
            At scale (10k+ seen URLs) this becomes a slow full-file parse.
            URL dedup was O(n) list scan after deserialization.

  Fix:      sqlite3 with two indexed tables:
              seen_urls      — O(1) lookup by url_hash (SHA256[:32])
              produced_crystals — O(1) lookup by crystal_id

            The public API is unchanged — same method signatures.
            Existing learn_state.json is auto-migrated on first startup.

  Redis mirror:  retained as best-effort cache for hot reads. Disk/SQLite
                 is always the source of truth.
"""
from __future__ import annotations

import asyncio
import hashlib
import json
import os
import sqlite3
from pathlib import Path
from typing import Iterable


PERSISTENT_TTL = 10 * 365 * 24 * 60 * 60


def _url_hash(url: str) -> str:
    return hashlib.sha256(url.encode("utf-8")).hexdigest()[:32]


class LearningState:
    """Per-topic durable index of learned URLs and crystals (SQLite backend)."""

    def __init__(self, root: str | os.PathLike, working_memory=None):
        self.root    = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)
        self.db_path = self.root / "learning_state.db"
        self.working = working_memory
        self._lock   = asyncio.Lock()
        self._init_db()
        self._migrate_json_if_needed()

    # ── DB bootstrap ──────────────────────────────────────
    def _connect(self) -> sqlite3.Connection:
        # WARNING: check_same_thread=False enables multi-threaded access
        # This is intentional for asyncio.to_thread() usage but requires careful locking
        # All public methods use self._lock (asyncio.Lock) to serialize access
        conn = sqlite3.connect(self.db_path, check_same_thread=False, timeout=5.0)
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA synchronous=NORMAL")
        conn.execute("PRAGMA busy_timeout=5000")  # 5s timeout on lock contention
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.executescript("""
                CREATE TABLE IF NOT EXISTS seen_urls (
                    url_hash    TEXT PRIMARY KEY,
                    url         TEXT NOT NULL,
                    topic       TEXT NOT NULL,
                    first_seen  TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_seen_urls_topic
                    ON seen_urls(topic);

                CREATE TABLE IF NOT EXISTS produced_crystals (
                    crystal_id   TEXT PRIMARY KEY,
                    topic        TEXT NOT NULL,
                    created_at   TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_crystals_topic
                    ON produced_crystals(topic);

                CREATE TABLE IF NOT EXISTS topic_meta (
                    topic       TEXT PRIMARY KEY,
                    first_seen  TEXT,
                    last_run    TEXT
                );
            """)

    def _migrate_json_if_needed(self) -> None:
        """One-time migration: import legacy learning_state.json into SQLite."""
        json_path = self.root / "learning_state.json"
        if not json_path.exists():
            return
        done_flag = self.root / "learning_state.migrated"
        if done_flag.exists():
            return
        try:
            data = json.loads(json_path.read_text())
            topics: dict = data.get("topics", {})
            with self._connect() as conn:
                for topic, info in topics.items():
                    conn.execute(
                        "INSERT OR IGNORE INTO topic_meta(topic, first_seen, last_run) "
                        "VALUES (?, ?, ?)",
                        (topic, info.get("first_seen"), info.get("last_run")),
                    )
                    for url in info.get("urls", []):
                        conn.execute(
                            "INSERT OR IGNORE INTO seen_urls(url_hash, url, topic, first_seen) "
                            "VALUES (?, ?, ?, ?)",
                            (_url_hash(url), url, topic, info.get("first_seen") or ""),
                        )
                    for cid in info.get("crystals", []):
                        conn.execute(
                            "INSERT OR IGNORE INTO produced_crystals(crystal_id, topic, created_at) "
                            "VALUES (?, ?, ?)",
                            (cid, topic, info.get("first_seen") or ""),
                        )
            done_flag.touch()
            print(
                f"✅ LearningState: migrated {len(topics)} topics from JSON → SQLite."
            )
        except Exception as e:
            print(f"⚠️  LearningState JSON migration failed (non-fatal): {e}")

    # ── public API ────────────────────────────────────────
    async def list_topics(self) -> list[str]:
        async with self._lock:
            return await asyncio.to_thread(self._list_topics_sync)

    def _list_topics_sync(self) -> list[str]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT DISTINCT topic FROM topic_meta ORDER BY topic"
            ).fetchall()
        return [r["topic"] for r in rows]

    async def get_urls(self, topic: str) -> set[str]:
        async with self._lock:
            return await asyncio.to_thread(self._get_urls_sync, topic)

    def _get_urls_sync(self, topic: str) -> set[str]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT url FROM seen_urls WHERE topic = ?", (topic,)
            ).fetchall()
        return {r["url"] for r in rows}

    async def get_crystals(self, topic: str) -> list[str]:
        async with self._lock:
            return await asyncio.to_thread(self._get_crystals_sync, topic)

    def _get_crystals_sync(self, topic: str) -> list[str]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT crystal_id FROM produced_crystals WHERE topic = ? "
                "ORDER BY rowid",
                (topic,),
            ).fetchall()
        return [r["crystal_id"] for r in rows]

    async def get_topic_summary(self, topic: str) -> dict:
        async with self._lock:
            return await asyncio.to_thread(self._get_topic_summary_sync, topic)

    def _get_topic_summary_sync(self, topic: str) -> dict:
        with self._connect() as conn:
            url_count = conn.execute(
                "SELECT COUNT(*) FROM seen_urls WHERE topic = ?", (topic,)
            ).fetchone()[0]
            crystal_count = conn.execute(
                "SELECT COUNT(*) FROM produced_crystals WHERE topic = ?", (topic,)
            ).fetchone()[0]
            meta = conn.execute(
                "SELECT first_seen, last_run FROM topic_meta WHERE topic = ?",
                (topic,),
            ).fetchone()
        return {
            "topic":      topic,
            "urls":       url_count,
            "crystals":   crystal_count,
            "first_seen": meta["first_seen"] if meta else None,
            "last_run":   meta["last_run"]   if meta else None,
        }

    async def record_run(
        self,
        topic: str,
        *,
        new_urls: Iterable[str],
        new_crystals: Iterable[str],
        timestamp: str,
    ) -> None:
        async with self._lock:
            await asyncio.to_thread(
                self._record_run_sync, topic, list(new_urls), list(new_crystals), timestamp
            )

        if self.working is not None:
            urls_set    = await self.get_urls(topic)
            crystals    = await self.get_crystals(topic)
            topics_list = await self.list_topics()
            for k, v in (
                (f"learn:urls:{topic}",     sorted(urls_set)),
                (f"learn:crystals:{topic}", crystals),
                ("learn:topics",            topics_list),
            ):
                try:
                    await self.working.set(k, v, ttl=PERSISTENT_TTL)
                except Exception:
                    pass

    def _record_run_sync(
        self,
        topic: str,
        new_urls: list[str],
        new_crystals: list[str],
        timestamp: str,
    ) -> None:
        with self._connect() as conn:
            conn.execute(
                "INSERT INTO topic_meta(topic, first_seen, last_run) VALUES (?, ?, ?) "
                "ON CONFLICT(topic) DO UPDATE SET "
                "  last_run   = excluded.last_run, "
                "  first_seen = COALESCE(topic_meta.first_seen, excluded.first_seen)",
                (topic, timestamp, timestamp),
            )
            for url in new_urls:
                conn.execute(
                    "INSERT OR IGNORE INTO seen_urls(url_hash, url, topic, first_seen) "
                    "VALUES (?, ?, ?, ?)",
                    (_url_hash(url), url, topic, timestamp),
                )
            for cid in new_crystals:
                conn.execute(
                    "INSERT OR IGNORE INTO produced_crystals(crystal_id, topic, created_at) "
                    "VALUES (?, ?, ?)",
                    (cid, topic, timestamp),
                )

    async def has_url(self, url: str) -> bool:
        """O(1) indexed URL dedup check — replaces the old set(t['urls'])."""
        async with self._lock:
            return await asyncio.to_thread(self._has_url_sync, url)

    def _has_url_sync(self, url: str) -> bool:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT 1 FROM seen_urls WHERE url_hash = ?", (_url_hash(url),)
            ).fetchone()
        return row is not None

    async def forget_urls(self, topic: str) -> int:
        async with self._lock:
            removed = await asyncio.to_thread(self._forget_urls_sync, topic)
        if self.working is not None:
            try:
                await self.working.delete(f"learn:urls:{topic}")
            except Exception:
                pass
        return removed

    def _forget_urls_sync(self, topic: str) -> int:
        with self._connect() as conn:
            cur = conn.execute(
                "DELETE FROM seen_urls WHERE topic = ?", (topic,)
            )
        return cur.rowcount

    def stats(self) -> dict:
        with self._connect() as conn:
            total_urls     = conn.execute("SELECT COUNT(*) FROM seen_urls").fetchone()[0]
            total_crystals = conn.execute("SELECT COUNT(*) FROM produced_crystals").fetchone()[0]
            total_topics   = conn.execute("SELECT COUNT(*) FROM topic_meta").fetchone()[0]
        return {
            "backend":       "sqlite",
            "db_path":       str(self.db_path),
            "total_urls":    total_urls,
            "total_crystals": total_crystals,
            "total_topics":  total_topics,
        }
