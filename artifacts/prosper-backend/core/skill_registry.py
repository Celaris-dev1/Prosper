"""
core/skill_registry.py — Prosper Game-Native Skill Registry v3
==============================================================
Extends the base skill harvester with:
  - Game-specific schema fields (genre, platform, mechanic, verifier_level,
    vision_score, patch_round, token_cost_usd)
  - Composite search: keyword pre-filter + semantic reranking if FAISS available
  - Skill versioning: one canonical skill per (platform, mechanic, genre) triple
    that self-improves when a better implementation is found
  - Partial-success harvesting: fires after each verifier level, not just full pass
  - Cross-skill dependency graph: "combat skill requires physics skill"
  - V3: Skill composition engine for creating complex skills from primitives
"""
from __future__ import annotations
import asyncio, json, os, time, uuid
from core.paths import DATA_ROOT
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Set, Set, Tuple

REGISTRY_DB = Path(os.getenv("PROSPER_SKILLS_DB", f"{DATA_ROOT}/prosper_skills.jsonl"))
REGISTRY_DB.parent.mkdir(parents=True, exist_ok=True)

# V3: Stage definitions for skill composition
STAGE_ORDER = {
    'research': 0,
    'think': 1,
    'code': 2,
    'build': 3,
    'write': 4,
    'analyze': 5,
    'remember': 6,
    # Add more stages as needed
}

STAGE_KEYWORDS = {
    'research': ['research', 'investigate', 'survey', 'explore', 'analyze', 'study', 'examine'],
    'think': ['think', 'think', 'plan', 'design', 'strategize', 'consider', 'reflect'],
    'code': ['code', 'implement', 'build', 'develop', 'program', 'script', 'engineer'],
    'write': ['write', 'document', 'describe', 'explain', 'compose', 'author', 'report'],
    'build': ['build', 'assemble', 'construct', 'fabricate', 'manufacture', 'produce'],
    'analyze': ['analyze', 'evaluate', 'assess', 'review', 'examine', 'inspect'],
    'remember': ['remember', 'recall', 'retain', 'memorize', 'retain', 'store']
}

# Default stage for unknown skills
UNKNOWN_STAGE = 999


@dataclass
class GameSkill:
    id:               str   = field(default_factory=lambda: uuid.uuid4().hex[:12])
    name:             str   = ""
    description:      str   = ""
    code_snippet:     str   = ""
    task_type:        str   = ""
    success_rate:     float = 0.0
    use_count:        int   = 0
    created_at:       float = field(default_factory=time.time)
    updated_at:       float = field(default_factory=time.time)
    version:          int   = 1
    # Game-specific
    genre:            Optional[str]   = None   # platformer | shooter | rpg | ...
    platform:         Optional[str]   = None   # godot | phaser | roblox | pygame
    mechanic:         Optional[str]   = None   # jump | combat | inventory | dialogue
    patch_round:      Optional[int]   = None
    verifier_level:   Optional[str]   = None   # L1 | L2 | L3 | L4
    vision_score:     Optional[float] = None   # 0–10 from Gemini Vision
    test_steps_passed:Optional[int]   = None
    build_time_s:     Optional[float] = None
    token_cost_usd:   Optional[float] = None
    # Conductor build templates (conductor/build_skills.py)
    scale:            Optional[str]   = None   # small | medium | large | mmo
    template_dir:     Optional[str]   = None   # on-disk snapshot of the playable game
    quality_score:    Optional[float] = None   # 0–10, picks the canonical template per slot
    project_id:       Optional[str]   = None   # conductor project the template came from
    # Dependency graph
    depends_on:       List[str] = field(default_factory=list)  # skill ids
    archived_versions:List[str] = field(default_factory=list)  # old code_snippets
    # Keys this schema doesn't own. prosper_skills.jsonl is shared with
    # memory/skill.py's SkillRegistry (language/tags/source/...); both rewrite
    # the whole file, so unknown keys must round-trip or the other registry's
    # records get silently corrupted on the next flush.
    extra:            Dict[str, Any] = field(default_factory=dict, repr=False)

    def to_dict(self) -> dict:
        d = asdict(self)
        d.pop("archived_versions", None)  # keep DB lean
        extra = d.pop("extra", None) or {}
        return {**extra, **d}

    @classmethod
    def from_dict(cls, d: dict) -> "GameSkill":
        # Handle missing fields gracefully for backward compatibility
        field_names = set(cls.__dataclass_fields__.keys()) - {"extra"}
        filtered_d = {k: d[k] for k in d if k in field_names}
        return cls(**filtered_d, extra={k: v for k, v in d.items() if k not in field_names})


# ── Persistence helpers ─────────────────────────────────────

def _load_all() -> List[GameSkill]:
    if not REGISTRY_DB.exists(): return []
    out = []
    with open(REGISTRY_DB) as f:
        for line in f:
            line = line.strip()
            if not line: continue
            try:
                d = json.loads(line)
                out.append(GameSkill.from_dict(d))
            except: pass
    return out


def _flush(skills: List[GameSkill]):
    with open(REGISTRY_DB, "w") as f:
        for s in skills: f.write(json.dumps(s.to_dict()) + "\n")


# ── Registry class ────────────────────────────────────────

class GameSkillRegistry:
    def __init__(self):
        self._skills: List[GameSkill] = []
        self._loaded = False

    def _ensure(self):
        if not self._loaded:
            self._skills = _load_all()
            self._loaded = True

    def add(self, skill: GameSkill) -> str:
        self._ensure()
        self._skills.append(skill)
        _flush(self._skills)
        return skill.id

    def upsert(self, skill: GameSkill) -> str:
        """Replace existing canonical skill if new vision_score is higher."""
        self._ensure()
        canon = self._find_canonical(skill.platform, skill.mechanic, skill.genre)
        if canon:
            current_score = canon.vision_score or 0.0
            new_score = skill.vision_score or 0.0
            if new_score > current_score:
                # Archive old, replace
                canon.archived_versions.append(canon.code_snippet)
                canon.code_snippet     = skill.code_snippet
                canon.version         += 1
                canon.updated_at       = time.time()
                canon.vision_score     = skill.vision_score
                canon.success_rate     = skill.success_rate
                canon.verifier_level   = skill.verifier_level
                canon.patch_round      = skill.patch_round
                _flush(self._skills)
                return canon.id
            return canon.id
        return self.add(skill)

    def _find_canonical(self, platform, mechanic, genre) -> Optional[GameSkill]:
        if not platform or not mechanic: return None
        for s in self._skills:
            if s.platform == platform and s.mechanic == mechanic:
                if genre is None or s.genre == genre:
                    return s
        return None

    def search(self, query: str, *, genre=None, platform=None,
               mechanic=None, top_k=5) -> List[Dict]:
        self._ensure()
        # 1. Filter by structured fields (cheap)
        candidates = [s for s in self._skills
                      if (not genre    or s.genre    == genre)
                      and (not platform or s.platform == platform)
                      and (not mechanic or s.mechanic == mechanic)]
        if not candidates: candidates = list(self._skills)

        # 2. Keyword scoring (Jaccard + exact field match boost)
        q_words = set(query.lower().split())
        def score(s: GameSkill) -> float:
            text = " ".join(filter(None, [s.name, s.description, s.task_type,
                                          s.genre, s.platform, s.mechanic])).lower()
            t_words = set(text.split())
            jaccard = len(q_words & t_words) / max(1, len(q_words | t_words))
            boost  = 1.0 + (s.success_rate or 0) + (min(s.use_count, 10) * 0.05)
            if s.vision_score: boost += s.vision_score / 20
            return jaccard * boost

        ranked = sorted(candidates, key=score, reverse=True)
        return [s.to_dict() for s in ranked[:top_k]]

    def get_skill_list(self) -> List[GameSkill]:
        """Return all skills as GameSkill objects (for internal use)."""
        self._ensure()
        return self._skills

    def _get_stage_from_skill(self, skill: GameSkill) -> int:
        """Estimate the stage of a skill based on keywords in name and description."""
        text = (skill.name + " " + skill.description).lower()
        for stage, keywords in STAGE_KEYWORDS.items():
            if any(keyword in text for keyword in keywords):
                return STAGE_ORDER[stage]
        return UNKNOWN_STAGE

    def compose_skills(self, goal: str, context: Dict = None) -> Optional[GameSkill]:
        """
        V3: Attempt to compose a new skill from two existing skills.
        Looks for pairs of skills that can be sequenced (e.g., research -> code)
        for the same genre/platform and combines them.

        Args:
            goal: The goal for which we want to compose a skill.
            context: Optional context (e.g., genre, platform) to constrain search.

        Returns:
            A new GameSkill representing the combination, or None if no suitable pair found.
        """
        self._ensure()
        all_skills = self.get_skill_list()
        if len(all_skills) < 2:
            return None

        # Filter skills by context (genre, platform) if provided
        genre_filter = context.get('genre') if context else None
        platform_filter = context.get('platform') if context else None
        mechanic_filter = context.get('mechanic') if context else None

        filtered_skills = []
        for skill in all_skills:
            if genre_filter and skill.genre != genre_filter:
                continue
            if platform_filter and skill.platform != platform_filter:
                continue
            if mechanic_filter and skill.mechanic != mechanic_filter:
                continue
            # Basic relevance to goal: at least one word in common
            goal_words = set(goal.lower().split())
            skill_words = set((skill.name + " " + skill.description).lower().split())
            if not (goal_words & skill_words):
                continue
            filtered_skills.append(skill)

        # Limit to top 30 by relevance to avoid O(n^2) explosion
        # We'll sort by a simple relevance score (word overlap) and take top 30
        def relevance_score(skill: GameSkill) -> float:
            text = (skill.name + " " + skill.description).lower()
            words = set(text.split())
            return len(goal_words & words) / max(1, len(goal_words))
        filtered_skills.sort(key=relevance_score, reverse=True)
        filtered_skills = filtered_skills[:30]

        if len(filtered_skills) < 2:
            return None

        best_combined = None
        best_score = -1.0

        # Consider all pairs (i, j) where i < j
        for i in range(len(filtered_skills)):
            for j in range(i + 1, len(filtered_skills)):
                skill_i = filtered_skills[i]
                skill_j = filtered_skills[j]

                # Check if they are compatible: stage_i < stage_j
                stage_i = self._get_stage_from_skill(skill_i)
                stage_j = self._get_stage_from_skill(skill_j)
                if stage_i >= stage_j:
                    continue

                # Create combined skill
                combined = self._create_combined_skill(skill_i, skill_j, goal)
                if combined is None:
                    continue

                # Score the combined skill (simple: sum of vision scores)
                score = (combined.vision_score or 0) + (getattr(skill_i, 'vision_score', 0) or 0) + (getattr(skill_j, 'vision_score', 0) or 0)
                if score > best_score:
                    best_score = score
                    best_combined = combined

        return best_combined

    def _create_combined_skill(self, skill_i: GameSkill, skill_j: GameSkill, goal: str) -> Optional[GameSkill]:
        """Create a new skill by combining two compatible skills."""
        try:
            # Combine basic fields
            name = f"Combined: {skill_i.name} + {skill_j.name}"
            description = f"A combined skill that first performs '{skill_i.name}' then '{skill_j.name}' to achieve '{goal}'."
            procedure = f"# Phase 1: {skill_i.name}\n{skill_i.code_snippet}\n\n# Phase 2: {skill_j.name}\n{skill_j.code_snippet}"
            pitfalls = f"## Pitfalls from {skill_i.name}\n{skill_i.code_snippet}\n\n## Pitfalls from {skill_j.name}\n{skill_j.code_snippet}"
            verification = f"## Verification for {skill_i.name}\n{skill_i.code_snippet}\n\n## Verification for {skill_j.name}\n{skill_j.code_snippet}"
            # Combine tags
            tags = list(set((skill_i.tags or []) + (skill_j.tags or [])))
            # Use the first skill's language, or 'any' if they differ
            language = skill_i.language if skill_i.language == skill_j.language else "any"
            # Combine genre/platform/mechanic: use the first non-None
            genre = skill_i.genre or skill_j.genre
            platform = skill_i.platform or skill_j.platform
            mechanic = skill_i.mechanic or skill_j.mechanic
            # Task type: we'll use the first one's task type (could be improved)
            task_type = skill_i.task_type
            # Version and timestamps
            version = 1
            now = time.time()
            created_at = now
            updated_at = now
            # Dependencies: union of both skills' dependencies
            depends_on = list(set((skill_i.depends_on or []) + (skill_j.depends_on or [])))
            # We could also add each other as dependencies, but that might create cycles.
            # For now, we'll just use the union of their existing dependencies.

            return GameSkill(
                id="",  # Will be set by add()
                name=name,
                description=description,
                code_snippet=procedure,
                task_type=task_type,
                vision_score=min((skill_i.vision_score or 0) + (skill_j.vision_score or 0), 10.0),  # Cap at 10.0
                success_rate=min((skill_i.success_rate or 0) + (skill_j.success_rate or 0), 1.0),  # Cap at 1.0
                use_count=0,
                version=version,
                created_at=created_at,
                updated_at=updated_at,
                genre=genre,
                platform=platform,
                mechanic=mechanic,
                depends_on=depends_on,
                # Other fields left as default/None
            )
        except Exception as e:
            print(f"[skill_registry] Failed to create combined skill: {e}")
            return None

    # ── Statistics ───────────────────────────────────────────
    def stats(self) -> Dict:
        self._ensure()
        by_platform: Dict[str, int] = {}
        by_genre:    Dict[str, int] = {}
        for s in self._skills:
            if s.platform: by_platform[s.platform] = by_platform.get(s.platform, 0) + 1
            if s.genre:    by_genre[s.genre]        = by_genre.get(s.genre, 0) + 1
        return {"total": len(self._skills), "by_platform": by_platform, "by_genre": by_genre}


# ── Singleton ────────────────────────────────────────────────

_registry: Optional[GameSkillRegistry] = None


def get_game_skill_registry() -> GameSkillRegistry:
    global _registry
    if _registry is None: _registry = GameSkillRegistry()
    return _registry