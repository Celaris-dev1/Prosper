"""
Contradiction Resolver — Phase 3: Memory Coherence
===================================================
When a new crystal is created, embeds its KEY FACTS and compares against
the 50 most similar existing crystals. If similarity > threshold AND the
LLM classifies the pair as contradictory, both crystals are flagged.
Does NOT auto-delete — surfaces for review via GET /memory/contradictions.
"""
from __future__ import annotations
import json
import math
import os
from core.paths import DATA_ROOT
import sqlite3
import time
from contextlib import contextmanager
from pathlib import Path
from threading import Lock
from typing import Optional

from core.llm import llm_call

_DB_PATH   = Path(os.getenv("PROSPER_WORKSPACE_DIR", DATA_ROOT)) / "memory_meta.db"
_LOCK      = Lock()
_SIM_THRESHOLD = float(os.getenv("PROSPER_CONTRADICTION_SIM", "0.82"))

_CLASSIFY_PROMPT = """You are a contradiction classifier. Given two sets of facts,
determine if they CONTRADICT each other on any key claim.

CRYSTAL A facts:
{facts_a}

CRYSTAL B facts:
{facts_b}

Reply with ONLY a JSON object:
{{"contradicts": true/false, "reason": "one sentence explanation"}}"""


@contextmanager
def _db():
    with _LOCK:
        conn = sqlite3.connect(str(_DB_PATH), timeout=10)
        conn.execute("PRAGMA journal_mode=WAL")
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()


def _ensure_tables() -> None:
    with _db() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS contradictions (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            crystal_a   TEXT NOT NULL,
            crystal_b   TEXT NOT NULL,
            reason      TEXT NOT NULL,
            resolved    INTEGER NOT NULL DEFAULT 0,
            detected_at REAL NOT NULL,
            UNIQUE(crystal_a, crystal_b)
        );
        """)


_ensure_tables()


def _extract_key_facts(markdown: str) -> str:
    if "🧠 KEY FACTS" not in markdown:
        return markdown[:500]
    section = markdown.split("🧠 KEY FACTS", 1)[1].split("\n## ")[0]
    return "\n".join(l for l in section.splitlines() if l.strip().startswith("-"))[:1500]


async def check_new_crystal(
    new_crystal_id: str,
    new_crystal_md: str,
    semantic,   # VectorStore
) -> list[dict]:
    """
    Check a newly created crystal for contradictions against similar existing ones.
    Returns list of contradiction records created.
    """
    facts_new = _extract_key_facts(new_crystal_md)
    if not facts_new.strip():
        return []

    try:
        candidates = await semantic.search_vectors(facts_new, top_k=50)
    except Exception:
        return []

    found = []
    for hit in candidates:
        cid = hit.get("crystal_id") or str(hit.get("faiss_id", ""))
        if not cid or cid == new_crystal_id:
            continue
        sim = float(hit.get("score", 0))
        if sim < _SIM_THRESHOLD:
            continue

        # Check if already evaluated
        with _db() as c:
            exists = c.execute(
                "SELECT id FROM contradictions WHERE (crystal_a=? AND crystal_b=?) OR (crystal_a=? AND crystal_b=?)",
                (new_crystal_id, cid, cid, new_crystal_id),
            ).fetchone()
        if exists:
            continue

        # Load candidate facts from metadata
        try:
            meta = await semantic.get_crystal_meta(cid)
            facts_other = _extract_key_facts(meta.get("summary_markdown", ""))
        except Exception:
            continue

        # LLM classification
        try:
            raw = await llm_call(
                _CLASSIFY_PROMPT.format(facts_a=facts_new[:800], facts_b=facts_other[:800]),
                mode="research",
                json_mode=True,
            )
            import re
            clean = re.sub(r"```[^\n]*\n?", "", raw).strip().strip("`").strip()
            data = json.loads(clean)
        except Exception:
            continue

        if data.get("contradicts"):
            reason = data.get("reason", "")[:500]
            with _db() as c:
                c.execute(
                    "INSERT OR IGNORE INTO contradictions (crystal_a, crystal_b, reason, detected_at) VALUES (?,?,?,?)",
                    (new_crystal_id, cid, reason, time.time()),
                )
            found.append({"crystal_a": new_crystal_id, "crystal_b": cid, "reason": reason})

    return found


def list_unresolved() -> list[dict]:
    with _db() as c:
        rows = c.execute(
            "SELECT * FROM contradictions WHERE resolved=0 ORDER BY detected_at DESC"
        ).fetchall()
    return [dict(r) for r in rows]


def resolve(contradiction_id: int, keep_crystal: Optional[str] = None) -> None:
    with _db() as c:
        c.execute("UPDATE contradictions SET resolved=1 WHERE id=?", (contradiction_id,))
