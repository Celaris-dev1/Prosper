"""Skills — markdown SKILL.md docs with a quarantine gate (assessment
2.8; design 15).

- Executable skills enter `quarantined` and require explicit promotion.
- Track last_used_at + success_rate per skill; unused-and-low-success get
  flagged for review — never auto-deleted.
- Dedup at write time: same normalized name supersedes the old version.
"""
from __future__ import annotations

import re
from datetime import timedelta

from .ids import iso, new_id, utcnow

_FRONT = re.compile(r"^---\s*\n(.*?)\n---\s*\n", re.S)


class Skills:
    FLAG_UNUSED_DAYS = 30
    FLAG_MIN_SUCCESS_RATE = 0.5

    def __init__(self, store, skills_dir):
        self.store = store
        self.skills_dir = skills_dir
        self.skills_dir.mkdir(parents=True, exist_ok=True)

    def create(self, md_text: str, domain: str = "general") -> dict:
        meta = self._parse(md_text)
        name = self._normalize(meta["name"])
        path = self.skills_dir / f"{name}.md"
        prev = self.store.one(
            "SELECT * FROM skills WHERE name=? AND active=1", (name,))
        row = self.store.insert("skills", {
            "id": new_id("skill"), "name": name,
            "path": str(path),
            "description": meta.get("description", "")[:500],
            "domain": domain or "general",
            "status": "quarantined",
            "supersedes": prev["id"] if prev else None,
            "created_at": iso(),
        })
        if prev:
            self.store.execute(
                "UPDATE skills SET active=0 WHERE id=?", (prev["id"],))
        path.write_text(md_text)
        return row

    @staticmethod
    def _parse(md_text: str) -> dict:
        m = _FRONT.match(md_text)
        meta = {}
        if m:
            for line in m.group(1).splitlines():
                if ":" in line:
                    k, _, v = line.partition(":")
                    meta[k.strip().lower()] = v.strip()
            md_text = md_text[m.end():]
        meta.setdefault("name", (md_text.strip().splitlines() or
                                 ["unnamed"])[0].lstrip("# ").strip())
        return meta

    @staticmethod
    def _normalize(name: str) -> str:
        n = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
        return n or "unnamed-skill"

    def promote(self, skill_id: str, operator: dict) -> dict:
        if operator["role"] != "admin":
            raise PermissionError("only admins promote skills")
        row = self.store.one("SELECT * FROM skills WHERE id=?",
                             (skill_id,))
        if not row or not row["active"]:
            raise ValueError("unknown skill")
        if row["status"] != "quarantined":
            raise ValueError(f"skill is {row['status']}, not quarantined")
        self.store.execute("UPDATE skills SET status='promoted' WHERE "
                           "id=?", (skill_id,))
        return self.store.one("SELECT * FROM skills WHERE id=?",
                              (skill_id,))

    def record_use(self, skill_id: str, success: bool) -> None:
        """Only a *successful* use proves the skill is still relevant —
        failures count toward success_rate but don't refresh
        last_used_at, so a never-succeeding skill still decays."""
        if success:
            self.store.execute(
                "UPDATE skills SET success_count=success_count+1, "
                "last_used_at=? WHERE id=?", (iso(), skill_id))
        else:
            self.store.execute(
                "UPDATE skills SET fail_count=fail_count+1 WHERE id=?",
                (skill_id,))

    def flag_for_review(self) -> list[dict]:
        """Unused-and-low-success => flagged. Never auto-deleted."""
        cutoff = iso(utcnow() - timedelta(days=self.FLAG_UNUSED_DAYS))
        rows = self.store.query(
            "SELECT * FROM skills WHERE active=1 AND status='promoted' "
            "AND flagged_at IS NULL")
        flagged = []
        for r in rows:
            total = r["success_count"] + r["fail_count"]
            rate = r["success_count"] / total if total else 0.0
            unused = (not r["last_used_at"]) or r["last_used_at"] < cutoff
            if unused and rate < self.FLAG_MIN_SUCCESS_RATE:
                self.store.execute(
                    "UPDATE skills SET status='flagged', flagged_at=? "
                    "WHERE id=?", (iso(), r["id"]))
                flagged.append(r["id"])
        return flagged

    def list(self, status: str | None = None) -> list[dict]:
        if status:
            return self.store.query(
                "SELECT * FROM skills WHERE active=1 AND status=? ORDER "
                "BY created_at DESC", (status,))
        return self.store.query(
            "SELECT * FROM skills WHERE active=1 ORDER BY created_at "
            "DESC")

    def read(self, skill_id: str) -> str | None:
        row = self.store.one("SELECT * FROM skills WHERE id=?",
                             (skill_id,))
        if not row:
            return None
        from pathlib import Path
        p = Path(row["path"])
        return p.read_text() if p.exists() else None
