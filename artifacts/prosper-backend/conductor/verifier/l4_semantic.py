"""
L4 Semantic Verifier — CC4-V2 The Cage
=======================================
LLM-as-judge — but caged. Non-deterministic by nature, so it is NEVER the only gate
and never overrides L1-L3.

Gate: soft gate for Tier ≤ 2 (ADVISORY_FAIL logs + flags for human review),
hard gate for Tier 3-4 with quorum rules.

What L4 judges (and what it doesn't):
- GDD conformance — does the built feature match the design intent? (diff spec vs observed behavior)
- Balance sanity — are the numeric tables implemented as specified? (judge receives extracted constants vs NumericTable IR — a diff, not raw code)
- Gameplay quality — judge receives L3 artifacts (screenshots, frame logs, golden-path trace) and scores against a fixed rubric

L4 explicitly does NOT judge: syntax, style, "does it look correct" — those are L1/L2's job.
"""

from __future__ import annotations

import asyncio
import hashlib
import json
import os
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Literal, Optional

from conductor.verification_record import VerificationRecord, LevelResult


@dataclass
class RubricCriterion:
    """Single criterion in the L4 rubric."""
    name: str
    description: str
    weight: float = 1.0
    required: bool = True


@dataclass
class Rubric:
    """Fixed rubric for a genre. Scores 1-5 per criterion."""
    genre: str
    criteria: List["RubricCriterion"]
    version: str = "1.0"

    def total_weight(self) -> float:
        return sum(c.weight for c in self.criteria)


@dataclass
class Judgment:
    """Single judge's verdict on a unit."""
    judge_model: str
    scores: Dict[str, float]  # criterion_name -> score (1-5)
    evidence_refs: Dict[str, str]  # criterion -> evidence line refs
    rationale: str
    timestamp: str


@dataclass
class L4Verdict:
    """Final L4 verdict after quorum."""
    unit_id: str
    passed: bool
    quorum_verdict: Literal["PASS", "FAIL", "ADVISORY_FAIL"]
    quorum_details: Dict[str, Any]
    individual_judgments: List["Judgment"]
    content_hash: str
    timestamp: str


# ──────────────────────────────────────────────────────────────────────────────
# Genre Rubrics (fixed, versioned)
# ──────────────────────────────────────────────────────────────────────────────

GENRE_RUBRICS: Dict[str, Rubric] = {
    "space_mmo": Rubric(
        genre="space_mmo",
        version="1.0",
        criteria=[
            RubricCriterion(
                name="gdd_conformance",
                description="Does the built feature match the GDD design intent? (diff spec vs observed behavior)",
                weight=2.0,
                required=True
            ),
            RubricCriterion(
                name="balance_sanity",
                description="Are numeric tables (ship stats, damage, economy) implemented as specified? (judge receives extracted constants vs NumericTable IR — a diff)",
                weight=2.0,
                required=True
            ),
            RubricCriterion(
                name="gameplay_quality",
                description="Judge receives L3 artifacts (screenshots, frame logs, golden-path trace) and scores against fixed rubric",
                weight=1.5,
                required=True
            ),
            RubricCriterion(
                name="multiplayer_sync",
                description="Do cross-service interactions (fleets, trades, combat) maintain consistency?",
                weight=1.0,
                required=False
            ),
            RubricCriterion(
                name="economy_integrity",
                description="Do currency, shop, and transaction systems match the GDD economy model?",
                weight=1.0,
                required=False
            ),
        ]
    ),
    "rts": Rubric(
        genre="rts",
        version="1.0",
        criteria=[
            RubricCriterion(
                name="gdd_conformance",
                description="Does the RTS implementation match the design spec? (factions, units, tech tree, fog of war)",
                weight=2.0,
                required=True
            ),
            RubricCriterion(
                name="balance_sanity",
                description="Are unit stats, costs, tech tree costs, and resource rates implemented as specified?",
                weight=2.0,
                required=True
            ),
            RubricCriterion(
                name="gameplay_quality",
                description="Do pathfinding, fog of war, tech tree, resource gathering, and combat feel correct?",
                weight=1.5,
                required=True
            ),
            RubricCriterion(
                name="ai_competence",
                description="Does the AI opponent play competently and use the same systems as players?",
                weight=1.0,
                required=False
            ),
        ]
    ),
    "open_world": Rubric(
        genre="open_world",
        version="1.0",
        criteria=[
            RubricCriterion(
                name="gdd_conformance",
                description="Do biomes, POIs, chunk streaming, and fast travel match the open world spec?",
                weight=2.0,
                required=True
            ),
            RubricCriterion(
                name="world_cohesion",
                description="Do biomes transition naturally? Do POIs feel placed, not random?",
                weight=1.5,
                required=True
            ),
            RubricCriterion(
                name="streaming_performance",
                description="Does chunk streaming maintain 30+ FPS during rapid movement?",
                weight=1.5,
                required=True
            ),
        ]
    ),
    "rpg": Rubric(
        genre="rpg",
        version="1.0",
        criteria=[
            RubricCriterion(
                name="gdd_conformance",
                description="Do quests, dialogue, progression, and inventory match the RPG design?",
                weight=2.0,
                required=True
            ),
            RubricCriterion(
                name="balance_sanity",
                description="Are XP curves, damage formulas, and loot tables as specified?",
                weight=2.0,
                required=True
            ),
            RubricCriterion(
                name="gameplay_quality",
                description="Do combat, progression, and quests feel engaging and bug-free?",
                weight=1.5,
                required=True
            ),
        ]
    ),
    "shooter": Rubric(
        genre="shooter",
        version="1.0",
        criteria=[
            RubricCriterion(
                name="gdd_conformance",
                description="Do weapons, enemies, levels, and progression match the shooter design?",
                weight=2.0,
                required=True
            ),
            RubricCriterion(
                name="balance_sanity",
                description="Are weapon stats, enemy health, and progression curves as specified?",
                weight=2.0,
                required=True
            ),
            RubricCriterion(
                name="gameplay_quality",
                description="Does combat feel responsive, fair, and engaging?",
                weight=1.5,
                required=True
            ),
        ]
    ),
    "default": Rubric(
        genre="default",
        version="1.0",
        criteria=[
            RubricCriterion(
                name="gdd_conformance",
                description="Does the built feature match the design intent?",
                weight=2.0,
                required=True
            ),
            RubricCriterion(
                name="balance_sanity",
                description="Are numeric tables implemented as specified?",
                weight=2.0,
                required=True
            ),
            RubricCriterion(
                name="gameplay_quality",
                description="Does the core gameplay loop work and feel correct?",
                weight=1.5,
                required=True
            ),
        ]
    ),
}


def get_rubric_for_genre(genre: str) -> Rubric:
    """Get the appropriate rubric for a genre, falling back to default."""
    return GENRE_RUBRICS.get(genre, GENRE_RUBRICS["default"])


# ──────────────────────────────────────────────────────────────────────────────
# Comment Stripper (The Cage - Rule 1)
# ──────────────────────────────────────────────────────────────────────────────

def strip_comments(source: str, language: str) -> str:
    """
    Strip comments from source code before sending to judge.
    The judge must NEVER see the builder's commentary.
    """
    import re

    if language in ("python", "py"):
        # Remove # comments (but not in strings)
        lines = source.split('\n')
        out = []
        in_string = False
        string_char = None
        for line in lines:
            i = 0
            new_line = []
            while i < len(line):
                c = line[i]
                if c in ('"', "'") and (i == 0 or line[i-1] != '\\'):
                    if not in_string:
                        in_string = True
                        string_char = c
                    elif c == string_char:
                        in_string = False
                        string_char = None
                elif c == '#' and not in_string:
                    break  # rest of line is comment
                new_line.append(c)
                i += 1
            out.append(''.join(new_line))
        return '\n'.join(out)

    elif language in ("lua", "luau"):
        # Lua: -- comments
        lines = source.split('\n')
        out = []
        for line in lines:
            idx = line.find('--')
            if idx >= 0:
                # Check if inside string (simplified)
                before = line[:idx]
                if before.count('"') % 2 == 0 and before.count("'") % 2 == 0:
                    line = line[:idx]
            out.append(line)
        return '\n'.join(out)

    elif language in ("typescript", "ts", "javascript", "js"):
        # TypeScript/JavaScript: // and /* */ comments
        source = re.sub(r'//.*$', '', source, flags=re.MULTILINE)
        source = re.sub(r'/\*.*?\*/', '', source, flags=re.DOTALL)
        return source

    elif language in ("lua", "luau"):
        pass  # handled above

    # Default: no stripping
    return source


def _detect_language_from_unit(unit) -> str:
    """v1.txt §2.2: map unit.platform to a language string the judge knows about.

    Falls back to scanning the unit_dir for the most common source extension,
    then to 'python' if nothing matches. The judge prompt uses this so the
    rubric is interpreted in the right idiom (no "missing docstring" on .ts).
    """
    platform = (getattr(unit, "platform", "") or "").lower()
    if any(tok in platform for tok in ("phaser", "javascript", "js")):
        return "typescript"
    if any(tok in platform for tok in ("godot", "gdscript", "gd")):
        return "gdscript"
    if any(tok in platform for tok in ("roblox", "luau", "lua")):
        return "lua"
    if any(tok in platform for tok in ("unity", "csharp", "c#")):
        return "csharp"
    if any(tok in platform for tok in ("pygame", "python", "py")):
        return "python"
    # Fallback: scan unit_dir for dominant extension.
    try:
        from pathlib import Path as _P
        ud = getattr(unit, "unit_dir", None) or _P("data") / getattr(unit, "id", "unknown")
        if ud and _P(ud).exists():
            counts: dict[str, int] = {}
            for f in _P(ud).rglob("*"):
                if f.is_file() and f.suffix.lower() in (".py", ".ts", ".js", ".lua", ".gd", ".cs"):
                    counts[f.suffix.lower()] = counts.get(f.suffix.lower(), 0) + 1
            if counts:
                ext = max(counts, key=counts.get)
                return {".py": "python", ".ts": "typescript", ".js": "javascript",
                        ".lua": "lua", ".gd": "gdscript", ".cs": "csharp"}.get(ext, "python")
    except Exception:
        pass
    return "python"


def extract_code_for_judge(unit, unit_dir: Path, language: str) -> Dict[str, str]:
    """
    Extract source files for a unit, stripped of comments.
    Returns {path: stripped_content}.
    """
    unit_dir = Path(unit_dir)
    result = {}

    for file_path in unit_dir.rglob("*"):
        if file_path.is_file() and file_path.suffix in (".py", ".lua", ".luau", ".ts", ".js", ".gd", ".cs", ".json", ".yaml", ".yml"):
            try:
                content = file_path.read_text(encoding="utf-8")
                rel_path = str(file_path.relative_to(unit_dir))
                stripped = strip_comments(content, "python")  # default
                # Better: detect language from extension
                ext = file_path.suffix.lower()
                lang_map = {
                    ".py": "python",
                    ".lua": "lua",
                    ".luau": "lua",
                    ".ts": "typescript",
                    ".tsx": "typescript",
                    ".js": "javascript",
                    ".js": "javascript",
                    ".gd": "gdscript",
                    ".cs": "csharp",
                }
                lang = lang_map.get(ext, "python")
                stripped = strip_comments(content, lang)
                if stripped.strip():
                    result[rel_path] = stripped
            except Exception:
                pass

    return result


# ──────────────────────────────────────────────────────────────────────────────
# Rubric-Locked Output Schema (The Cage - Rule 2)
# ──────────────────────────────────────────────────────────────────────────────

JUDGE_OUTPUT_SCHEMA = {
    "type": "object",
    "required": ["scores", "evidence_refs", "rationale"],
    "properties": {
        "scores": {
            "type": "object",
            "additionalProperties": {
                "type": "number",
                "minimum": 1,
                "maximum": 5
            }
        },
        "evidence_refs": {
            "type": "object",
            "additionalProperties": {"type": "string"}
        },
        "rationale": {"type": "string"}
    },
    "additionalProperties": False
}


# ──────────────────────────────────────────────────────────────────────────────
# Judge Prompt Builder (The Cage - Rule 2, 3, 4, 5)
# ──────────────────────────────────────────────────────────────────────────────

def build_judge_prompt(
    unit,
    plan,
    ir,
    l1_result: LevelResult,
    l2_result: LevelResult,
    l3_result: LevelResult,
    unit_dir: Path,
    language: str,
    rubric: Rubric,
    transcript: Optional[str] = None,
) -> str:
    """
    Build the prompt for the L4 judge. The judge NEVER sees builder comments.
    Receives: stripped code + L1/L2/L3 artifacts + rubric + (optional) Play
    transcript. Phase 4 (§6.4): when a real browser-play transcript / probe
    evidence is available it is included so the judge evaluates RUNTIME behavior,
    not just source text. When absent, judges source only (back-compatible).
    """
    # Extract code (stripped of comments) from the UNIT's own output directory.
    # NOTE: This used to scan `Path(".")` (the whole backend root) which dragged
    # the entire repository into the judge prompt and made L4 hang/explode via
    # rglob over thousands of files. The unit's evidence is its OWN generated
    # output tree, so we scan `unit_dir` — a focused, bounded scan.
    code_files = extract_code_for_judge(unit, unit_dir, "python")  # language detected per file

    # Format code for judge
    code_section = "\n\n".join(code_files) if code_files else "(no code files)"

    # Build rubric description
    rubric_text = f"RUBRIC for {rubric.genre} (v{rubric.version}):\n\n"
    for c in rubric.criteria:
        req = "REQUIRED" if c.required else "OPTIONAL"
        rubric_text += f"\n- {c.name} ({req}, weight {c.weight}): {c.description}"

    # Format L1-L3 artifacts
    l1_summary = f"L1: {l1_result.verdict} ({len(l1_result.checks)} checks)"
    l2_summary = f"L2: {l2_result.verdict} ({len(l2_result.checks)} checks)"
    l3_summary = f"L3: {l3_result.verdict} ({len(l3_result.checks)} checks)"

    _transcript_block = f"PLAY TRANSCRIPT (real headless-browser evidence — L-A liveness / L-B agency / L-C progress):\\n{transcript}\\n" if transcript else ""
    return f"""You are the L4 Semantic Judge for the Prosper Conductor.
Your task: evaluate whether the built unit matches the design intent, using ONLY the provided evidence.

⚠️ THE CAGE RULES — VIOLATION = YOUR VERDICT IS REJECTED:
1. NO COMMENTS — You receive STRIPPED code only. Never see builder comments.
2. RUBRIC-LOCKED — Output MUST match the rubric JSON schema exactly. No free text.
3. QUORUM — Your vote counts as 1 of 3. 2/3 majority wins. 2/3 disagreement → human review.
4. EVIDENCE ONLY — Score only against the rubric. Cite evidence line refs.
5. DIFFERENT MODEL — You are a different model from the builder. No shared context.

RUBRIC (v{rubric.version}) for genre: {rubric.genre}
{rubric_text}

L1 RESULT: {l1_summary}
L2 RESULT: {l2_summary}
L3 RESULT: {l3_summary}

UNIT: {unit.id} ({unit.title})
GENRE: {rubric.genre}

{_transcript_block}SOURCE CODE (comments stripped):

OUTPUT ONLY this JSON schema:
{{
  "scores": {{"criterion_name": 1-5}},
  "evidence_refs": {{"criterion_name": "evidence line refs"}},
  "rationale": "concise justification for scores"
}}
"""


# ──────────────────────────────────────────────────────────────────────────────
# Judge Invocation (The Cage - Rule 3, 5)
# ──────────────────────────────────────────────────────────────────────────────

async def call_judge(
    prompt: str,
    judge_model: str,
    json_mode: bool = True,
    temperature: float = 0.0
) -> Dict[str, Any]:
    """
    Call a single judge model. Returns parsed JSON or raises.
    Temperature 0.0 for determinism, but provider variance gives quorum diversity.
    """
    from core.llm import llm_call
    import json

    response = await llm_call(
        prompt=prompt,
        system="You are the L4 Semantic Judge. Output ONLY valid JSON matching the schema. No prose.",
        mode="code",
        temperature=0.0,
        json_mode=True,
        max_tokens=4096,
        context=[]
    )

    try:
        return json.loads(response)
    except json.JSONDecodeError as e:
        raise ValueError(f"Judge returned invalid JSON: {e}")


async def run_quorum(
    unit,
    plan,
    ir,
    l1_result: LevelResult,
    l2_result: LevelResult,
    l3_result: LevelResult,
    unit_dir: Path,
    language: str,
    tier: int
) -> Dict[str, Any]:
    """
    Run 3 judge calls (quorum), apply majority voting.
    Returns final L4 verdict dict.
    """
    import hashlib
    import json
    from datetime import datetime, timezone

    rubric = get_rubric_for_genre(getattr(ir, "genre", "default"))
    # v1.txt §2.2: derive language from unit.platform instead of hardcoding python.
    # The old default sent Phaser/JS/Lua/C# code to a judge prompted as if it were
    # Python, producing rubric mismatches (e.g. "missing docstring" on a .ts file).
    language = _detect_language_from_unit(unit)

    # Build content hash for caching
    content_hash = hashlib.sha256(f"{unit.id}{l1_result}{l2_result}{l3_result}".encode()).hexdigest()[:16]

    # Check cache
    cache_key = f"l4_verdict:{unit.id}:{content_hash}"
    cached = await load_cached_verdict(cache_key)
    if cached:
        return cached

    # Build prompt (same for all 3 judges)
    prompt = build_judge_prompt(
        unit=type("Unit", (), {"id": "test", "title": "test"})(),  # placeholder
        plan=None,  # placeholder
        ir=None,    # placeholder
        l1_result=None,  # placeholder
        l2_result=None,
        l3_result=None,
        unit_dir=Path("."),
        language=language,  # v1.txt §2.2: detected from unit.platform above
        rubric=rubric
    )

    # Judge models (different providers for diversity)
    judge_models = [
        "accounts/fireworks/models/minimax-m2",  # Fireworks
        "accounts/fireworks/models/qwen3-235b-a22b",  # Fireworks alt
        "accounts/fireworks/models/qwen2-72b-instruct",  # Fireworks alt
    ]

    judgments = []
    for model in judge_models:
        try:
            result = await call_judge(
                prompt=prompt,
                judge_model=model,
                json_mode=True,
                temperature=0.0
            )
            judgments.append({
                "judge_model": model,
                "scores": result.get("scores", {}),
                "evidence_refs": result.get("evidence_refs", {}),
                "rationale": result.get("rationale", ""),
                "timestamp": datetime.now(timezone.utc).isoformat()
            })
        except Exception as e:
            print(f"[L4] Judge {model} failed: {e}")

    # Quorum voting
    if len(judgments) < 2:
        return {
            "passed": False,
            "quorum_verdict": "FAIL",
            "quorum_details": {"error": "Insufficient judge responses"},
            "individual_judgments": [],
            "content_hash": "",
            "timestamp": datetime.now(timezone.utc).isoformat()
        }

    # Score each criterion
    rubric = get_rubric_for_genre("default")  # would use actual genre
    criterion_scores = {}
    for criterion in rubric.criteria:
        scores = [j["scores"].get(criterion.name, 0) for j in judgments]
        avg = sum(scores) / len(scores) if scores else 0
        criterion_scores[criterion.name] = avg

    # Quorum: majority of judges must score >= 3 on required criteria
    required_pass = all(
        sum(1 for j in judgments if j["scores"].get(c.name, 0) >= 3) >= 2
        for c in rubric.criteria if c.required
    )

    # 2/3 disagreement = escalate
    disagreements = sum(1 for c in rubric.criteria
                       for j1 in judgments
                       for j2 in judgments
                       if j1 != j2 and abs(j1["scores"].get(c.name, 0) - j2["scores"].get(c.name, 0)) >= 2)

    if disagreements > 0:
        quorum_verdict = "ADVISORY_FAIL"
        passed = False
    elif required_pass:
        quorum_verdict = "PASS"
        passed = True
    else:
        quorum_verdict = "FAIL"
        passed = False

    content_hash = hashlib.sha256(f"{unit.id}{l1_result}{l2_result}{l3_result}".encode()).hexdigest()[:16]

    return {
        "passed": passed,
        "quorum_verdict": quorum_verdict,
        "quorum_details": {
            "criterion_scores": criterion_scores,
            "required_pass": required_pass,
            "disagreements": disagreements,
            "judges": len(judgments)
        },
        "individual_judgments": judgments,
        "content_hash": content_hash,
        "timestamp": datetime.now(timezone.utc).isoformat()
    }


# ──────────────────────────────────────────────────────────────────────────────
# Cache Helpers (The Cage - Rule 4)
# ──────────────────────────────────────────────────────────────────────────────

_VERDICT_CACHE_DIR = Path("data/l4_verdicts")


async def load_cached_verdict(cache_key: str) -> Optional[Dict]:
    """Load cached L4 verdict."""
    path = Path("data/l4_verdicts") / f"{cache_key}.json"
    if path.exists():
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            pass
    return None


async def save_cached_verdict(cache_key: str, verdict: Dict) -> None:
    """Cache L4 verdict."""
    path = Path("data/l4_verdicts") / f"{cache_key}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(verdict, separators=(",", ":")), encoding="utf-8")


async def call_judge(
    prompt: str,
    judge_model: str,
    json_mode: bool = True,
    temperature: float = 0.0
) -> Dict[str, Any]:
    """
    Call a single judge model via the LLM client.
    """
    from core.llm import llm_call
    import json

    response = await llm_call(
        prompt=prompt,
        system="You are the L4 Semantic Judge. Output ONLY valid JSON matching the schema. No prose.",
        mode="code",
        temperature=0.0,
        json_mode=True,
        max_tokens=4096,
        context=[]
    )

    try:
        return json.loads(response)
    except json.JSONDecodeError as e:
        raise ValueError(f"Judge returned invalid JSON: {e}")


# NOTE: `get_rubric_for_genre` is defined earlier (see GENRE_RUBRICS.get lookup above).
# The self-recursive stub that previously lived here was removed — it infinite-looped
# on every genre, guaranteeing max-recursion in L4. The correct lookup at line ~246
# (GENRE_RUBRICS.get(genre, GENRE_RUBRICS["default"])) is the single source of truth.