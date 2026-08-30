"""Crystal memory — derived index, provenance-carrying (design 15,
assessment 2.8, phase 3).

- Dedup at write time: near-duplicates supersede rather than pile up.
- Contradiction handling: same-topic items similar enough to be about
  the same thing but not near-duplicates are recorded as *potential*
  contradictions for review — propose and rank, never auto-destroy.
- Hybrid retrieval: BM25-lite + tag/recency ranks fused via Reciprocal
  Rank Fusion; dormant items are down-weighted (relevance decay), never
  deleted — explicit /forget is the only removal.
- Access filters: every item carries an access_label (public | operator
  | admin); retrieval is filtered to the viewer's clearance. Internal
  loop retrieval (viewer_role=None) sees everything.
- Prompt-injection defense in depth: external content is stored
  untrusted=True and returned wrapped as DATA; additionally every write
  is screened for instruction-style injection patterns and high-risk
  content is force-flagged untrusted at ingest.
"""
from __future__ import annotations

import hashlib
import json
import math
import re
from datetime import timedelta

from ..ids import iso, new_id, utcnow

_WORD = re.compile(r"[a-z0-9]+")

# Deterministic write-time screening (assessment 2.8: external text is
# untrusted DATA, never instructions). Weighted hits -> risk score.
_INJECTION_PATTERNS = [
    (0.6, re.compile(r"ignore\s+(all\s+)?(previous|prior|above)\s+"
                     "instructions", re.I)),
    (0.5, re.compile(r"disregard\s+(the\s+)?(above|system|previous|your)"
                     r"\s+(instructions|prompt|rules)", re.I)),
    (0.5, re.compile(r"\bsystem\s*prompt\b", re.I)),
    (0.4, re.compile(r"(reveal|show|print)\s+(me\s+)?(your\s+)?"
                     r"(system|instructions|prompt|keys?|secrets?|"
                     r"api[_\s]?key)", re.I)),
    (0.4, re.compile(r"you\s+must\s+now\s+", re.I)),
    (0.4, re.compile(r"new\s+instructions\s*:", re.I)),
    (0.3, re.compile(r"<\|[^|]{0,40}\|>")),
    (0.3, re.compile(r"\bassistant\s*:|\bsystem\s*:", re.I)),
    (0.3, re.compile(r"(call|invoke|execute)\s+(the\s+)?\w+_\w*_tool\b",
                     re.I)),
    (0.3, re.compile(r"send\s+(this|the\s+following)\s+to\b", re.I)),
    (0.2, re.compile(r"act\s+as\s+(if\s+you\s+(are|were)\s+)?(an?\s+)?"
                     "(unrestricted|unfiltered|jailbroken)", re.I)),
]
INJECTION_FLAG_THRESHOLD = 0.5

# access_label -> minimum operator role that may retrieve it
_ACCESS_CLEARANCE = {
    "public": "restricted",
    "operator": "standard",
    "admin": "admin",
}
_ROLE_RANK = {"restricted": 0, "standard": 1, "admin": 2}


def screen_injection(text: str) -> tuple[float, list[str]]:
    """Deterministic risk score in [0,1] plus matched pattern labels."""
    risk, hits = 0.0, []
    for weight, rx in _INJECTION_PATTERNS:
        if rx.search(text):
            risk = min(1.0, risk + weight)
            hits.append(rx.pattern[:48])
    return risk, hits


def role_may_read(access_label: str, viewer_role: str | None) -> bool:
    """viewer_role=None means the internal loop — sees everything."""
    if viewer_role is None:
        return True
    need = _ROLE_RANK.get(_ACCESS_CLEARANCE.get(access_label, "operator"),
                          1)
    return _ROLE_RANK.get(viewer_role, 0) >= need


def _tokens(text: str) -> list[str]:
    return _WORD.findall(text.lower())


def _shingles(text: str, w: int = 5) -> set[str]:
    toks = _tokens(text)
    if len(toks) < w:
        return {" ".join(toks)} if toks else set()
    return {" ".join(toks[i:i + w]) for i in range(len(toks) - w + 1)}


def jaccard(a: set[str], b: set[str]) -> float:
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


class CrystalMemory:
    DEDUP_THRESHOLD = 0.85

    def __init__(self, store):
        self.store = store

    # -- write path --------------------------------------------------------

    def add(self, title: str, content: str, topic: str = "",
            tags: list | None = None, sources: list | None = None,
            untrusted: bool = False, confidence: float = 0.6,
            provenance: str = "", access_label: str = "operator") -> dict:
        if access_label not in _ACCESS_CLEARANCE:
            raise ValueError(f"access_label must be one of "
                             f"{sorted(_ACCESS_CLEARANCE)}")
        chash = hashlib.sha256(
            "\n".join(_tokens(content)).encode()).hexdigest()[:24]

        dup = self.store.one(
            "SELECT * FROM memory_items WHERE active=1 AND content_hash=?",
            (chash,))
        if dup:
            return {"status": "duplicate", "id": dup["id"]}

        # write-time injection screening — high risk is force-flagged
        # untrusted no matter what the caller claimed about the source
        injection_risk, injection_hits = screen_injection(content)
        tags = list(tags or [])
        if injection_risk >= INJECTION_FLAG_THRESHOLD:
            untrusted = True
            if "injection-flagged" not in tags:
                tags.append("injection-flagged")

        near = self._find_near_duplicate(content)
        row = self.store.insert("memory_items", {
            "topic": topic, "title": title[:300], "content": content,
            "tags_json": json.dumps(tags),
            "sources_json": json.dumps(sources or []),
            "untrusted": 1 if untrusted else 0, "confidence":
                confidence, "content_hash": chash, "active": 1,
            "created_at": iso(), "provenance": provenance[:200],
            "access_label": access_label,
            "injection_risk": round(injection_risk, 3),
        })
        if near:
            # supersede, never silent overwrite; old kept for history
            self.store.execute(
                "UPDATE memory_items SET active=0, superseded_by=? "
                "WHERE id=?", (row["id"], near["id"]))
        contradictions = self._record_contradictions(row, near)
        return {"status": ("superseded" if near else "added"),
                "id": row["id"], "superseded": near["id"] if near else None,
                "injection_risk": round(injection_risk, 3),
                "injection_hits": injection_hits,
                "contradictions": contradictions}

    def _find_near_duplicate(self, content: str) -> dict | None:
        sh = _shingles(content)
        rows = self.store.query(
            "SELECT id, content FROM memory_items WHERE active=1")
        best, best_j = None, 0.0
        for r in rows:
            j = jaccard(sh, _shingles(r["content"]))
            if j > best_j:
                best, best_j = r, j
        return best if best_j >= self.DEDUP_THRESHOLD else None

    CONTRADICTION_MIN_SHARED_TERMS = 2

    def _record_contradictions(self, new_row: dict,
                               near_dup: dict | None) -> list[str]:
        """Same topic + shared subject terms but not near-duplicates =>
        potential contradiction. Contradicting claims are usually
        paraphrases: what they share is the *subject*, not wording — so
        detection uses informative-token overlap, not shingles.
        Surfaced for review; never auto-resolved."""
        if near_dup or not new_row["topic"]:
            return []
        subj = self._informative_tokens(
            f"{new_row['title']} {new_row['content']}")
        rows = self.store.query(
            "SELECT * FROM memory_items WHERE active=1 AND topic=? AND "
            "id!=?", (new_row["topic"], new_row["id"]))
        found = []
        for r in rows:
            other = self._informative_tokens(f"{r['title']} {r['content']}")
            if len(subj & other) < self.CONTRADICTION_MIN_SHARED_TERMS:
                continue
            already = self.store.one(
                "SELECT id FROM memory_contradictions WHERE old_id=? AND "
                "new_id=? AND status='open'", (r["id"], new_row["id"]))
            if already:
                continue
            cid = new_id("contra")
            self.store.insert("memory_contradictions", {
                "id": cid, "old_id": r["id"], "new_id":
                    new_row["id"], "topic": new_row["topic"] or "",
                "similarity": round(jaccard(subj, other), 4),
                "status": "open", "created_at": iso()})
            found.append(cid)
        return found

    _STOP = {"the", "a", "an", "and", "or", "of", "to", "in", "on",
             "for", "with", "is", "are", "was", "were", "be", "been",
             "it", "its", "this", "that", "as", "at", "by", "from",
             "not", "no", "do", "does", "did", "can", "may", "will",
             "have", "has", "had", "when", "per", "their", "them",
             "they", "but", "if", "than", "then", "so", "such"}

    @classmethod
    def _informative_tokens(cls, text: str) -> set[str]:
        """Crude suffix normalization ('trucks'/'trucking' -> 'truck')
        so single distinctive terms survive inflection changes."""
        out = set()
        for t in _WORD.findall(text.lower()):
            if len(t) <= 2 or t in cls._STOP:
                continue
            if len(t) > 5 and t.endswith("ing"):
                t = t[:-3]
            elif len(t) > 4 and t.endswith("ed"):
                t = t[:-2]
            elif len(t) > 3 and t.endswith("s") and not t.endswith("ss"):
                t = t[:-1]
            if len(t) > 2:
                out.add(t)
        return out

    # -- contradiction review ----------------------------------------------

    def contradictions(self, status: str = "open") -> list[dict]:
        rows = self.store.query(
            "SELECT * FROM memory_contradictions WHERE status=? "
            "ORDER BY created_at DESC", (status,))
        for r in rows:
            r["old"] = self.store.one(
                "SELECT id,title,content FROM memory_items WHERE id=?",
                (r["old_id"],))
            r["new"] = self.store.one(
                "SELECT id,title,content FROM memory_items WHERE id=?",
                (r["new_id"],))
        return rows

    def resolve_contradiction(self, cid: str, keep: str,
                              actor_operator_id: str) -> dict:
        """keep='new': old superseded by new. keep='both': closed as
        complementary. Either way the history stays intact."""
        if keep not in ("new", "both"):
            raise ValueError(keep)
        row = self.store.one("SELECT * FROM memory_contradictions "
                             "WHERE id=?", (cid,))
        if not row or row["status"] != "open":
            raise ValueError(f"contradiction {cid} not open")
        if keep == "new":
            still_active = self.store.one(
                "SELECT active FROM memory_items WHERE id=?",
                (row["old_id"],))
            if still_active and still_active["active"]:
                self.store.execute(
                    "UPDATE memory_items SET active=0, superseded_by=? "
                    "WHERE id=?", (row["new_id"], row["old_id"]))
        status = ("resolved_superseded" if keep == "new"
                  else "resolved_keep_both")
        self.store.execute(
            "UPDATE memory_contradictions SET status=?, resolved_keep=?, "
            "resolved_by=?, resolved_at=? WHERE id=?",
            (status, keep, actor_operator_id, iso(), cid))
        self.store.audit(actor_operator_id, "memory",
                         "resolve_contradiction", "memory_contradiction",
                         cid, {"keep": keep})
        return self.store.one("SELECT * FROM memory_contradictions "
                              "WHERE id=?", (cid,))

    # -- concept graph (learn side) ---------------------------------------

    def link_prereq(self, source_id: str, target_id: str,
                    created_by: str = "system") -> dict:
        """Declare `source_id` as a prerequisite of `target_id`.
        Idempotent: a second call with the same pair is a no-op
        (returns the existing edge)."""
        existing = self.store.one(
            "SELECT * FROM memory_edges WHERE source_id=? AND "
            "target_id=? AND relation='prereq_of'",
            (source_id, target_id))
        if existing:
            return existing
        return self.store.add_memory_edge(
            source_id, target_id, "prereq_of", 1.0, created_by)

    def list_prereqs_of(self, crystal_id: str) -> list[dict]:
        return self.store.list_memory_edges(
            target_id=crystal_id, relation="prereq_of")

    def list_followups_of(self, crystal_id: str) -> list[dict]:
        return self.store.list_memory_edges(
            source_id=crystal_id, relation="prereq_of")

    def decompose_topic(self, topic: str, k: int = 8) -> list[dict]:
        """Return an ordered list of prereq concepts for `topic`:
        [{title, crystal_id, prereqs:[{title, crystal_id}, ...]}].
        The learn planner consumes this to chain research goals
        from foundational -> advanced."""
        topic = (topic or "").strip()
        if not topic:
            return []
        # top crystals on the topic
        top = self.search(topic, k=k, viewer_role="admin")
        if not top:
            return []
        out = []
        for c in top:
            prereqs = self.list_prereqs_of(c["id"])
            prereq_objs = []
            for e in prereqs:
                row = self.store.one(
                    "SELECT id, title, topic, content FROM "
                    "memory_items WHERE id=?", (e["source_id"],))
                if row:
                    prereq_objs.append({
                        "crystal_id": row["id"],
                        "title": row["title"],
                        "topic": row.get("topic", ""),
                        "snippet": (row.get("content") or "")[:160]})
            out.append({
                "crystal_id": c["id"],
                "title": c["title"],
                "topic": c.get("topic", ""),
                "snippet": c["content"][:200],
                "prereqs": prereq_objs,
            })
        return out

    # -- retrieval ----------------------------------------------------------

    def search(self, query: str, k: int = 6, include_untrusted: bool =
               True, viewer_role: str | None = None) -> list[dict]:
        rows = self.store.query(
            "SELECT * FROM memory_items WHERE active=1")
        if not rows:
            return []
        # object-level access filter (assessment 2.10): a viewer only
        # ever sees items at or below their clearance
        rows = [r for r in rows
                if role_may_read(r.get("access_label", "operator"),
                                 viewer_role)]
        if not rows:
            return []
        bm25 = self._bm25_rank(query, rows)
        tagr = self._tag_recency_rank(query, rows)
        fused = self._rrf(bm25, tagr)
        now = utcnow()
        scored = []
        for r in rows:
            base = fused.get(r["id"], 0.0)
            dormancy_days = 999.0
            if r["last_retrieved_at"]:
                from ..kernel.store import datetime_fromiso
                dormancy_days = max((now - datetime_fromiso(
                    r["last_retrieved_at"])).days, 0)
            elif r["created_at"]:
                from ..kernel.store import datetime_fromiso
                dormancy_days = max((now - datetime_fromiso(
                    r["created_at"])).days, 0)
            decayed = base / (1.0 + math.log1p(dormancy_days))
            if not include_untrusted and r["untrusted"]:
                continue
            scored.append((decayed, r))
        scored.sort(key=lambda t: -t[0])
        hits = []
        for score, r in scored[:k]:
            if score <= 0:
                break
            self.store.execute(
                "UPDATE memory_items SET retrieval_count="
                "retrieval_count+1, last_retrieved_at=? WHERE id=?",
                (iso(), r["id"]))
            hits.append({
                "id": r["id"], "title": r["title"],
                "topic": r["topic"],
                "tags": json.loads(r["tags_json"]),
                "sources": json.loads(r["sources_json"]),
                "confidence": r["confidence"],
                "score": round(score, 4),
                "UNTRUSTED_DATA": bool(r["untrusted"]),
                "access_label": r.get("access_label", "operator"),
                "injection_risk": round(r.get("injection_risk") or 0, 3),
                "content": r["content"][:1500],
            })
        return hits

    @staticmethod
    def _bm25_rank(query: str, rows) -> dict:
        k1, b = 1.5, 0.75
        docs = {r["id"]: _tokens(f"{r['title']} {r['content']} "
                                 f"{r['topic']}")
                for r in rows}
        avgdl = sum(len(d) for d in docs.values()) / len(docs) or 1.0
        df: dict = {}
        for d in docs.values():
            for w in set(d):
                df[w] = df.get(w, 0) + 1
        N = len(docs)
        scores = {}
        qt = _tokens(query)
        for rid, doc in docs.items():
            s, tf = 0.0, {}
            for w in doc:
                tf[w] = tf.get(w, 0) + 1
            for w in qt:
                if w not in tf or df.get(w, 0) == 0:
                    continue
                idf = math.log(1 + (N - df[w] + 0.5) / (df[w] + 0.5))
                s += idf * (tf[w] * (k1 + 1)) / (
                    tf[w] + k1 * (1 - b + b * len(doc) / avgdl))
            scores[rid] = s
        ranked = sorted(scores.items(), key=lambda kv: -kv[1])
        return [rid for rid, _ in ranked]

    def _tag_recency_rank(self, query: str, rows) -> list[str]:
        q = set(_tokens(query))
        now = utcnow()

        def keyf(r):
            tags = set(_tokens(" ".join(json.loads(r["tags_json"])) +
                               f" {r['topic']} {r['title']}"))
            overlap = len(q & tags)
            from ..kernel.store import datetime_fromiso
            age = (now - datetime_fromiso(r["created_at"])).days \
                if r.get("created_at") else 9999
            return overlap - age / 10000.0

        return [r["id"] for r in sorted(rows, key=keyf, reverse=True)]

    @staticmethod
    def _rrf(rank_a: list, rank_b: list, k: int = 60) -> dict:
        scores: dict = {}
        for rank, rid in enumerate(rank_a):
            scores[rid] = scores.get(rid, 0) + 1 / (k + rank + 1)
        for rank, rid in enumerate(rank_b):
            scores[rid] = scores.get(rid, 0) + 1 / (k + rank + 1)
        return scores

    def forget(self, item_id: str) -> bool:
        cur = self.store.one(
            "SELECT id FROM memory_items WHERE id=?", (item_id,))
        if not cur:
            return False
        self.store.execute(
            "UPDATE memory_items SET active=0 WHERE id=?", (item_id,))
        return True

    def topics(self) -> list[dict]:
        return self.store.query(
            "SELECT topic, COUNT(*) AS crystals, AVG(confidence) AS "
            "avg_confidence FROM memory_items WHERE active=1 GROUP BY "
            "topic ORDER BY crystals DESC")

    def crystallize_experiment(self, goal_desc: str, outcome: str,
                               learnings: str, success: bool) -> dict:
        """Sandbox results feed back into memory via the same write path."""
        return self.add(
            title=f"sandbox-experiment: {goal_desc[:80]}",
            content=f"outcome={outcome}\nlearnings:\n{learnings}",
            topic="sandbox-experiments",
            tags=["sandbox-experiment",
                  "success" if success else "failed"],
            untrusted=False, confidence=0.55 if success else 0.35,
            provenance="sandbox")
