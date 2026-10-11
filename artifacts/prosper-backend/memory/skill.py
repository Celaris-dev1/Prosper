"""
Phase 2 — Skill Memory Layer
=============================
Persistent skill registry — stores code patterns, problem-solution
pairs, and workflow templates that Prosper has successfully used.
Skills are indexed, scored, and retrieved for re-use in builds.

Storage: JSON-Lines on disk (SKILLS_DB_PATH) + in-memory index.
"""
from __future__ import annotations

import asyncio
import json
import os
from core.paths import DATA_ROOT
import time
import uuid
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from memory.scorer import rank_entries

SKILLS_DB_PATH = Path(os.getenv("PROSPER_SKILLS_DB", f"{DATA_ROOT}/prosper_skills.jsonl"))


# ── Skill model ────────────────────────────────────────────────────

@dataclass
class Skill:
    id: str
    name: str
    description: str
    code_snippet: str = ""
    language: str = "any"          # python | typescript | javascript | bash | any
    tags: List[str] = field(default_factory=list)
    source: str = "conductor"      # "build" | "manual" | "learn" | "conductor"
    success_count: int = 0
    fail_count: int = 0
    created_at_s: float = field(default_factory=time.time)
    last_used_s: Optional[float] = None
    last_used_iso: Optional[str] = None
    quality_hints: Dict[str, Any] = field(default_factory=dict)
    metadata: Dict[str, Any] = field(default_factory=dict)
    # Keys owned by core/skill_registry.GameSkill (platform/genre/scale/
    # template_dir/...), which shares this JSONL file. Round-tripped so a
    # flush here never strips conductor template skills.
    extra: Dict[str, Any] = field(default_factory=dict, repr=False)

    def to_dict(self) -> Dict[str, Any]:
        d = asdict(self)
        extra = d.pop("extra", None) or {}
        return {**extra, **d}

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "Skill":
        own = set(cls.__dataclass_fields__) - {"extra"}
        return cls(**{k: v for k, v in d.items() if k in own},
                   extra={k: v for k, v in d.items() if k not in own})

    @property
    def success_rate(self) -> float:
        total = self.success_count + self.fail_count
        return self.success_count / total if total > 0 else 0.5

    def record_use(self, success: bool) -> None:
        now = time.time()
        self.last_used_s   = now
        self.last_used_iso = datetime.fromtimestamp(now, tz=timezone.utc).isoformat()
        if success:
            self.success_count += 1
        else:
            self.fail_count += 1

    def as_memory_entry(self) -> Dict[str, Any]:
        """Return dict compatible with memory scorer's entry format."""
        return {
            "created_at_s":    self.created_at_s,
            "last_accessed_s": self.last_used_s,
            "access_count":    self.success_count + self.fail_count,
            "quality_hints": {
                "has_code":     bool(self.code_snippet),
                "has_examples": len(self.code_snippet) > 200,
                "source_count": 1,
                "verified":     self.success_count > 2,
                "char_count":   len(self.code_snippet),
            },
        }


# ── Skill registry ─────────────────────────────────────────────────

class SkillRegistry:
    """
    Thread-safe async skill registry backed by JSON-Lines on disk.

    Usage:
        registry = SkillRegistry()
        await registry.load()
        skill_id = await registry.add(name=..., description=..., code_snippet=...)
        skills   = await registry.search("how to connect to postgres", language="python", top_k=5)
    """

    def __init__(self, db_path: Optional[Path] = None):
        self._path   = db_path or SKILLS_DB_PATH
        self._skills: Dict[str, Skill] = {}
        self._lock   = asyncio.Lock()
        self._loaded = False

    async def load(self) -> None:
        async with self._lock:
            if self._loaded:
                return
            self._path.parent.mkdir(parents=True, exist_ok=True)
            if self._path.exists():
                for line in self._path.read_text().splitlines():
                    line = line.strip()
                    if line:
                        try:
                            d = json.loads(line)
                            s = Skill.from_dict(d)
                            self._skills[s.id] = s
                        except Exception:
                            pass
            self._loaded = True

    async def _flush(self) -> None:
        """Rewrite the skills DB from in-memory state."""
        self._path.parent.mkdir(parents=True, exist_ok=True)
        lines = [json.dumps(s.to_dict()) for s in self._skills.values()]
        self._path.write_text("\n".join(lines) + ("\n" if lines else ""))

    async def add(
        self,
        name: str,
        description: str,
        code_snippet: str,
        *,
        language: str = "any",
        tags: Optional[List[str]] = None,
        source: str = "manual",
        metadata: Optional[Dict[str, Any]] = None,
    ) -> str:
        await self.load()
        async with self._lock:
            skill_id = uuid.uuid4().hex[:12]
            skill = Skill(
                id=skill_id,
                name=name,
                description=description,
                code_snippet=code_snippet,
                language=language,
                tags=tags or [],
                source=source,
                metadata=metadata or {},
            )
            skill.quality_hints = {
                "has_code": bool(code_snippet),
                "has_examples": len(code_snippet) > 200,
                "source_count": 1,
                "char_count": len(code_snippet),
            }
            self._skills[skill_id] = skill
            await self._flush()
        return skill_id

    async def get(self, skill_id: str) -> Optional[Skill]:
        await self.load()
        return self._skills.get(skill_id)

    async def record_use(self, skill_id: str, success: bool) -> bool:
        await self.load()
        async with self._lock:
            skill = self._skills.get(skill_id)
            if not skill:
                return False
            skill.record_use(success)
            await self._flush()
        return True

    async def search(
        self,
        query: str,
        *,
        language: Optional[str] = None,
        tags: Optional[List[str]] = None,
        source: Optional[str] = None,
        top_k: int = 10,
        min_score: float = 0.1,
    ) -> List[Dict[str, Any]]:
        """Keyword + tag search with composite scoring."""
        await self.load()

        query_lower = query.lower()
        query_terms = set(query_lower.split())

        skills = list(self._skills.values())
        if language and language != "any":
            skills = [s for s in skills if s.language in (language, "any")]
        if source:
            skills = [s for s in skills if s.source == source]
        if tags:
            tag_set = set(t.lower() for t in tags)
            skills = [s for s in skills if tag_set.intersection(set(t.lower() for t in s.tags))]

        if not skills:
            return []

        # Compute keyword relevance
        relevances = []
        for skill in skills:
            text = f"{skill.name} {skill.description} {' '.join(skill.tags)}".lower()
            text_terms = set(text.split())
            overlap = len(query_terms & text_terms)
            # Jaccard-like relevance
            union = len(query_terms | text_terms)
            relevance = overlap / union if union > 0 else 0.0
            # Boost exact substring matches
            if query_lower in text:
                relevance = min(1.0, relevance + 0.3)
            relevances.append(relevance)

        entries = [s.as_memory_entry() for s in skills]
        ranked  = rank_entries(entries, relevances, top_k=top_k, min_composite=min_score)

        results = []
        for item in ranked:
            idx      = entries.index(item["entry"])
            skill    = skills[idx]
            results.append({
                "id":           skill.id,
                "name":         skill.name,
                "description":  skill.description,
                "language":     skill.language,
                "tags":         skill.tags,
                "source":       skill.source,
                "success_rate": round(skill.success_rate, 3),
                "code_snippet": skill.code_snippet,
                "score":        item["score"],
                "rank":         item["rank"],
                "last_used":    skill.last_used_iso,
            })

        return results

    async def list_all(
        self,
        language: Optional[str] = None,
        source: Optional[str] = None,
        limit: int = 200,
    ) -> List[Dict[str, Any]]:
        await self.load()
        skills = list(self._skills.values())
        if language:
            skills = [s for s in skills if s.language == language]
        if source:
            skills = [s for s in skills if s.source == source]
        skills.sort(key=lambda s: s.success_count, reverse=True)
        return [
            {
                "id": s.id,
                "name": s.name,
                "description": s.description,
                "language": s.language,
                "tags": s.tags,
                "success_count": s.success_count,
                "fail_count": s.fail_count,
                "success_rate": round(s.success_rate, 3),
                "source": s.source,
                "last_used": s.last_used_iso,
            }
            for s in skills[:limit]
        ]

    async def delete(self, skill_id: str) -> bool:
        await self.load()
        async with self._lock:
            if skill_id not in self._skills:
                return False
            del self._skills[skill_id]
            await self._flush()
        return True

    async def stats(self) -> Dict[str, Any]:
        await self.load()
        skills = list(self._skills.values())
        langs  = {}
        for s in skills:
            langs[s.language] = langs.get(s.language, 0) + 1
        return {
            "total": len(skills),
            "by_language": langs,
            "total_uses": sum(s.success_count + s.fail_count for s in skills),
            "avg_success_rate": (
                sum(s.success_rate for s in skills) / len(skills) if skills else 0
            ),
        }


# ── Module-level singleton ─────────────────────────────────────────

_registry: Optional[SkillRegistry] = None


def get_skill_registry() -> SkillRegistry:
    global _registry
    if _registry is None:
        _registry = SkillRegistry()
    return _registry
