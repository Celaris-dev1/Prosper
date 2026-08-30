"""Identity / user-modeling layer (design section 13).

Explicit-confirmation-only. Two write paths, both requiring the operator:
direct statement (immediate), or confirmed inference (proposed -> surfaced
on identity screen -> written only on tap-yes). Contradictions supersede;
nothing silently overwrites. Active facts are pulled wholesale into every
planner context — never similarity-ranked.
"""
from __future__ import annotations

from ..ids import iso, new_id

CATEGORIES = ("preference", "constraint", "relationship", "context",
              "routine")


class IdentityModel:
    def __init__(self, store):
        self.store = store

    def state_fact(self, category: str, content: str,
                   operator_id: str) -> dict:
        """Direct statement in conversation — immediate confirmed write."""
        return self._write(category, content,
                           source="explicit_statement",
                           confidence=1.0, supersedes=None)

    def propose_inference(self, category: str, content: str,
                          evidence: str = "") -> dict:
        """Loop noticed a pattern; surfaces a prompt; NOT active."""
        import json
        row = self.store.insert("identity_facts", {
            "category": category, "content": content[:1000],
            "source": "confirmed_inference", "confirmed_at": None,
            "confidence": 0.0, "active": 0,
            "proposed_inference_json": json.dumps(
                {"evidence": evidence[:500]}),
            "created_at": iso(),
        })
        return row

    def confirm(self, fact_id: str, operator_id: str) -> dict | None:
        row = self.store.one("SELECT * FROM identity_facts WHERE id=?",
                             (fact_id,))
        if not row or row["active"]:
            return None
        if row["source"] != "confirmed_inference":
            return None
        self.store.execute(
            "UPDATE identity_facts SET active=1, confirmed_at=?, "
            "confidence=1.0 WHERE id=?", (iso(), fact_id))
        self._supersede_conflicts(row)
        return self.store.one("SELECT * FROM identity_facts WHERE id=?",
                              (fact_id,))

    def reject_proposal(self, fact_id: str) -> bool:
        row = self.store.one("SELECT * FROM identity_facts WHERE id=?",
                             (fact_id,))
        if not row or row["active"]:
            return False
        self.store.execute("DELETE FROM identity_facts WHERE id=?",
                           (fact_id,))
        return True

    def _write(self, category: str, content: str, source: str,
               confidence: float, supersedes: str | None) -> dict:
        row = self.store.insert("identity_facts", {
            "id": new_id("idf"), "category": category,
            "content": content[:1000], "source": source,
            "confirmed_at": iso(), "confidence": confidence,
            "supersedes": supersedes, "active": 1,
            "created_at": iso(),
        })
        self._supersede_conflicts(row)
        return row

    def _supersede_conflicts(self, new_row: dict) -> None:
        """Same category + same subject marker => old marked inactive
        (kept for history), never silent overwrite/duplication."""
        rows = self.store.query(
            "SELECT * FROM identity_facts WHERE active=1 AND id!=?",
            (new_row["id"],))
        subj = self._subject(new_row["content"])
        for r in rows:
            if r["category"] == new_row["category"] and \
                    self._subject(r["content"]) == subj:
                self.store.execute(
                    "UPDATE identity_facts SET active=0, supersedes=? "
                    "WHERE id=?", (new_row["id"], r["id"]))

    @staticmethod
    def _subject(content: str) -> str:
        import re
        m = re.match(r"\s*(my|i|the)\s+([\w'-]+)", content.strip().lower())
        return m.group(2) if m else content.strip().lower()[:40]

    def all_active(self) -> list[dict]:
        """Pulled wholesale into planner context — no top-k ranking."""
        return self.store.query(
            "SELECT * FROM identity_facts WHERE active=1 ORDER BY "
            "category, created_at")

    def proposals(self) -> list[dict]:
        return self.store.query(
            "SELECT * FROM identity_facts WHERE active=0 ORDER BY "
            "created_at DESC")
