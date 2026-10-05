"""The milestone ladder: after a build works, climb structural steps that make the game more of a game.

Genex's planner gives each facet 3-5 ordered steps, each changing what the game IS (a system, a
mechanic, where the player goes next), never how it looks; once the core holds, the next unclimbed
step is the one job of a round. Prosper's pipeline builds once and stops at "playable", so a game that
merely boots counts as done. Here a short ladder is derived from the spec, and each rung is applied as
a patch to one file, re-gated, kept only when the game is still playable and the patch did not game the
gate, and restored otherwise.
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

MAX_RUNGS = 2
_SRC = (".js", ".ts", ".mjs")
_SKIP = ("node_modules", "downloaded", "dist", ".git")

# When no model answers: structural steps that hold for the family regardless of the spec.
DEFAULT_LADDER = {
    "grid_puzzle": ["more than one level, with the next one starting when a level is solved",
                    "a visible score and a lose or fail state the player can reach"],
    "side_view": ["a goal the player reaches that ends the level and starts a harder one",
                  "enemies or hazards that can hurt the player, with lives shown"],
    "top_down_action": ["waves of enemies that grow, with a visible wave counter",
                        "pickups that change what the player can do"],
    "wave_defense": ["a second enemy type with different behaviour",
                     "a second tower or ability the player can choose to buy"],
}
_GENERIC = ["a clear win or lose state that ends the round and offers to play again",
            "a second kind of obstacle or goal so play changes over time"]

SYSTEM = "You plan how a small browser game grows. You never write code."
PROMPT = """Game: {title}
Spec: {desc}

Give an ordered ladder of {n} structural steps that make this game bigger once its core already works.
Each step must change what the game IS (a system, a mechanic, a goal, what happens next), never how it looks,
and be small enough for one edit to one file. Reply as JSON only: {{"rungs": [{{"what": "..."}}]}}"""


def ladder(title: str, desc: str, family: str, llm_sync: Optional[Callable[[str, str], Optional[str]]] = None,
           n: int = MAX_RUNGS) -> List[str]:
    """The rungs, easiest first. `llm_sync(system, prompt)` returns reply text or None."""
    if llm_sync:
        try:
            m = re.search(r"\{.*\}", llm_sync(SYSTEM, PROMPT.format(title=title, desc=(desc or "")[:900], n=n)) or "", re.S)
            rungs = [str(r.get("what", "")).strip() for r in json.loads(m.group(0)).get("rungs", [])] if m else []
            rungs = [r for r in rungs if r][:n]
            if rungs:
                return rungs
        except Exception:
            pass
    return (DEFAULT_LADDER.get((family or "").lower(), _GENERIC))[:n]


def pick_file(units_dir: Path) -> Optional[tuple]:
    """(unit, relative path) of the file the game's logic most likely lives in: the largest source file
    that is not generated glue or a library."""
    best, best_size = None, 0
    for p in Path(units_dir).rglob("*"):
        rel = p.relative_to(units_dir)
        if p.suffix not in _SRC or not p.is_file() or len(rel.parts) < 2 or any(s in rel.parts for s in _SKIP):
            continue
        if p.name in ("glue.ts", "glue.js", "main.js", "bundle.js", "index.js"):
            continue
        size = p.stat().st_size
        if size > best_size:
            best, best_size = (rel.parts[0], "/".join(rel.parts[1:])), size
    return best


async def climb(units_dir: Path, rungs: List[str], regate: Callable[[], Dict[str, Any]], llm, patch_files,
                log: Callable[[str], None] = print) -> Dict[str, Any]:
    """Apply each rung in order; keep it only if the game still plays and the diff is not gaming.
    Returns {"climbed": [...], "stopped": reason or ""}. Never leaves a failed rung on disk."""
    from conductor import repair_review
    import difflib
    done: List[str] = []
    for what in rungs:
        target = pick_file(units_dir)
        if not target:
            return {"climbed": done, "stopped": "no source file to extend"}
        unit, rel = target
        path = Path(units_dir) / unit / rel
        before = path.read_text(encoding="utf-8")
        prob = [f"{rel}: ADD THIS CAPABILITY to the game, keeping everything that already works: {what}. "
                "Do not stub it, do not fake state, do not remove existing features."]
        wrote = await patch_files(units_dir, unit, prob, llm, context=f"The game already plays. New step: {what}", max_files=1)
        if not wrote:
            return {"climbed": done, "stopped": f"patch refused for: {what}"}
        after = path.read_text(encoding="utf-8")
        diff = "".join(difflib.unified_diff(before.splitlines(True), after.splitlines(True), n=1))
        verdict = (regate() or {}).get("verdict")
        gaming = repair_review.review(diff)
        if verdict != "playable" or gaming["gaming"]:
            path.write_text(before, encoding="utf-8")
            why = verdict if verdict != "playable" else "; ".join(gaming["reasons"])
            log(f"[milestones] rung not kept ({why}): {what}")
            return {"climbed": done, "stopped": f"{what}: {why}"}
        done.append(what)
        log(f"[milestones] climbed: {what}")
    return {"climbed": done, "stopped": ""}
