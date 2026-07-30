"""
Source Ranker — Phase 6: Learning Validation
=============================================
Assigns a trust_score (0.0–1.0) to URLs at ingest time.
Factors: TLD weight, domain tier list, HTTPS presence, learnable corrections.
"""
from __future__ import annotations
import json
import os
import re
import sqlite3
import time
from contextlib import contextmanager
from pathlib import Path
from threading import Lock
from urllib.parse import urlparse

_DB_PATH = Path(os.getenv("PROSPER_WORKSPACE_DIR", "/home/prosper/Desktop/Prosper/artifacts/prosper-backend/data")) / "memory_meta.db"
_LOCK    = Lock()

# TLD base scores
_TLD_SCORES = {
    ".gov": 0.90, ".edu": 0.88, ".ac.uk": 0.85, ".ac": 0.82,
    ".org": 0.72, ".com": 0.60, ".net": 0.58, ".io": 0.55,
    ".info": 0.40, ".xyz": 0.30, ".click": 0.20, ".top": 0.20,
}

# Tier-1 trusted domains (add more via PROSPER_TRUSTED_DOMAINS comma list)
_TIER1 = {
    "wikipedia.org", "arxiv.org", "nature.com", "science.org",
    "pubmed.ncbi.nlm.nih.gov", "scholar.google.com", "github.com",
    "stackoverflow.com", "docs.python.org", "developer.mozilla.org",
    "w3.org", "ietf.org",
}

_extra = os.getenv("PROSPER_TRUSTED_DOMAINS", "")
if _extra:
    _TIER1.update(d.strip() for d in _extra.split(",") if d.strip())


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
        c.execute("""
            CREATE TABLE IF NOT EXISTS domain_trust_corrections (
                domain      TEXT PRIMARY KEY,
                adjustment  REAL NOT NULL DEFAULT 0,
                updated_at  REAL NOT NULL DEFAULT 0
            )
        """)


_ensure_tables()


def _base_score(url: str) -> float:
    try:
        parsed = urlparse(url)
    except Exception:
        return 0.4

    is_https = parsed.scheme == "https"
    host = parsed.netloc.lower().split(":")[0]

    # Remove www.
    if host.startswith("www."):
        host = host[4:]

    # Tier-1 domain check
    for t in _TIER1:
        if host == t or host.endswith("." + t):
            return min(1.0, 0.90 + (0.05 if is_https else 0))

    # TLD score
    tld_score = 0.5
    for tld, sc in sorted(_TLD_SCORES.items(), key=lambda x: -len(x[0])):
        if host.endswith(tld):
            tld_score = sc
            break

    https_bonus = 0.05 if is_https else -0.1
    return max(0.0, min(1.0, tld_score + https_bonus))


def score(url: str) -> float:
    base = _base_score(url)
    try:
        parsed = urlparse(url)
        host = parsed.netloc.lower().split(":")[0].lstrip("www.")
        with _db() as c:
            row = c.execute(
                "SELECT adjustment FROM domain_trust_corrections WHERE domain=?", (host,)
            ).fetchone()
        if row:
            base = max(0.0, min(1.0, base + row["adjustment"]))
    except Exception:
        pass
    return round(base, 3)


def penalise_domain(url: str, amount: float = -0.05) -> None:
    """Learnable correction: lower trust for domains that produce low-quality crystals."""
    try:
        parsed = urlparse(url)
        host = parsed.netloc.lower().split(":")[0].lstrip("www.")
    except Exception:
        return
    with _db() as c:
        c.execute(
            """INSERT INTO domain_trust_corrections (domain, adjustment, updated_at)
               VALUES (?,?,?)
               ON CONFLICT(domain) DO UPDATE SET
                 adjustment = MAX(-0.5, adjustment + excluded.adjustment),
                 updated_at = excluded.updated_at""",
            (host, amount, time.time()),
        )
