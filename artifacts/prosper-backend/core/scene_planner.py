"""
scene_planner.py — spec-driven frontend scene-graph planner (Task 36).

Builds on the deterministic per-genre FrontendPlan (core/game_genre_profile.py)
by reading the actual game description and ADDING spec-mandated scenes/pages
that aren't in the genre baseline (a "dialogue_tree" for an RPG with dialogue,
a "settings" page mentioned explicitly, ...).

Roles in the pipeline:
  * The decomposer (`conductor/decomposer.py`) calls `refine_plan()` with a
    spec dict — the genre baseline is the floor, and this module GROWS the DAG
    from the spec text, never shrinks it.
  * Output is emitted as `scenes.json` — the frontend analogue of openapi.yaml,
    a first-class contract consumed by frontend units and the L1 scene_flow
    check.
  * The return value is a plan dict in the same shape as FrontendPlan.to_dict():
        {boot, engine, scale, scenes: [{key, transitions_to, api_deps, is_overlay?}]}
    so callers can fold it into a FrontendPlan with `type(plan)(**{...})`.
"""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional


# ──────────────────────────────────────────────────────────────────────────────
# Domain vocabulary — phrases in a spec that imply an extra scene/page.
# ──────────────────────────────────────────────────────────────────────────────

_SCENE_HINTS: Dict[str, Dict[str, Any]] = {
    "main_menu": {
        "aliases": ["main menu", "title screen", "start screen", "home screen", "menu"],
        "api_deps": [],
    },
    "settings": {
        "aliases": ["settings", "options", "configuration", "controls", "preferences"],
        "api_deps": [],
        "is_overlay": True,
    },
    "character_select": {
        "aliases": ["character select", "character selection", "pick a character",
                    "choose your class", "class select"],
        "api_deps": [],
    },
    "lobby": {
        "aliases": ["lobby", "waiting room", "queue", "matchmaking"],
        "api_deps": [],
    },
    "shop": {
        "aliases": ["shop", "store", "market", "marketplace", "buy", "purchase"],
        "api_deps": [],
    },
    "inventory": {
        "aliases": ["inventory", "backpack", "loadout", "equipment", "storage"],
        "api_deps": [],
        "is_overlay": True,
    },
    "dialogue": {
        "aliases": ["dialogue", "dialog", "conversation", "chat", "talk", "speech bubble"],
        "api_deps": [],
        "is_overlay": True,
    },
    "quest_log": {
        "aliases": ["quest log", "quest journal", "missions", "objectives", "quests"],
        "api_deps": [],
        "is_overlay": True,
    },
    "settings_leaderboard": {
        "aliases": ["leaderboard", "high scores", "rankings", "ranking", "top scores"],
        "api_deps": [],
    },
    "settings_achievements": {
        "aliases": ["achievements", "trophies", "badges", "rewards"],
        "api_deps": [],
        "is_overlay": True,
    },
    "pause_menu": {
        "aliases": ["pause menu", "paused", "pause", "esc menu"],
        "api_deps": [],
        "is_overlay": True,
    },
    "options_audio": {
        "aliases": ["audio settings", "sound", "music volume", "sfx"],
        "api_deps": [],
        "is_overlay": True,
    },
    "game_over": {
        "aliases": ["game over", "you died", "defeat", "failed", "gameover", "lose screen"],
        "api_deps": [],
    },
    "victory": {
        "aliases": ["victory", "you win", "win screen", "level complete", "stage clear"],
        "api_deps": [],
    },
}


# ──────────────────────────────────────────────────────────────────────────────
# The debounce of duplicate "menu" aliases: main_menu should not be re-added.
# ──────────────────────────────────────────────────────────────────────────────

_DEFAULT_API_BY_KIND: Dict[str, List[str]] = {
    "shop": ["/api/shop/items"],
    "inventory": ["/api/inventory/items"],
    "leaderboard": ["/api/leaderboard"],
    "achievements": ["/api/achievements"],
    "settings": ["/api/settings"],
    "lobby": ["/api/lobby/status"],
    "character_select": ["/api/characters"],
    "quest_log": ["/api/quests"],
}


def _normalize(text: str) -> str:
    """Lowercase + collapse whitespace for alias matching."""
    return re.sub(r"\s+", " ", text.lower())


def _fuzzy_find(keyname: str, canon: Dict[str, Any]) -> bool:
    """True if the canonical scene key is implied by the spec text.

    Matches on the canonical key name (snake->space) OR any alias.
    """
    norm = _normalize(keyname)
    # derive a space form ("character_select" -> "character select")
    words = re.split(r"[_\- ]+", keyname)
    space_form = " ".join(words)
    aliases = list(canon.get("aliases", [])) + [space_form, norm]
    for a in aliases:
        if a and a in _LAST_TEXT:
            return True
    return False


_LAST_TEXT = ""  # module-level cache of the most recent normalized description


def _find_scene_hits(description: str) -> List[str]:
    """Scene keys whose alias appears in the spec text."""
    global _LAST_TEXT
    _LAST_TEXT = _normalize(description)
    hits = [k for k, canon in _SCENE_HINTS.items() if _fuzzy_find(k, canon)]
    return hits


def _merge_plan(base_scenes: List[dict], extra: List[dict], boot: str) -> List[dict]:
    """Append `extra` scenes that aren't already present, keep DAG acyclic.

    Returns the merged scene list with unique keys. Preserves existing scenes.
    """
    existing = {s.get("key") for s in base_scenes if s.get("key")}
    merged = list(base_scenes)
    for scene in extra:
        key = scene.get("key")
        if not key or key in existing:
            continue
        merged.append(scene)
        existing.add(key)
    return merged


def _ensure_boot(plan: dict) -> dict:
    """Guarantee the plan declares a boot scene that exists in `scenes`."""
    scenes = plan.get("scenes", [])
    keys = {s.get("key") for s in scenes if s.get("key")}
    boot = plan.get("boot") or "main_menu"
    if boot not in keys:
        # fall back to the first scene, else a synthetic main_menu
        if keys:
            boot = sorted(keys)[0]
        else:
            boot = "main_menu"
            scenes = [{"key": boot, "transitions_to": [], "api_deps": []}] + scenes
    plan["boot"] = boot
    plan["scenes"] = scenes
    return plan


def refine_plan(specification: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """Refine a genre-baseline frontend plan from the game description.

    `specification` keys:
        genre       str   canonical genre key
        description str   full game spec text
        plan        dict  the genre FrontendPlan.to_dict() baseline
        overload    bool  (optional) if True, allow removing scenes; default no

    Returns a plan dict (FrontendPlan.to_dict() shape) or None if nothing changed.

    The returned dict is meant to be folded by the caller via
    `type(plan)(**{**plan.to_dict(), **refined})`.
    """
    description = specification.get("description", "") or ""
    base = specification.get("plan") or {}
    if not description or not base.get("scenes"):
        return None

    hits = _find_scene_hits(description)

    # map hits -> concrete scene dicts (without duplicating existing main_menu etc.)
    new_scenes: List[Dict[str, Any]] = []
    existing = {s.get("key") for s in base["scenes"] if s.get("key")}
    for key in hits:
        if key in existing:
            continue
        canon = _SCENE_HINTS.get(key, {})
        new_scenes.append({
            "key": key,
            "transitions_to": [],
            "api_deps": list(_DEFAULT_API_BY_KIND.get(key, [])),
            **({"is_overlay": True} if canon.get("is_overlay") else {}),
        })

    product = dict(base)
    product["scenes"] = _merge_plan(base["scenes"], new_scenes, product.get("boot", "main_menu"))
    product = _ensure_boot(product)

    # prune transitions that no longer resolve (defensive; same pass as decomposer)
    keys = {s.get("key") for s in product["scenes"] if s.get("key")}
    for s in product["scenes"]:
        s["transitions_to"] = [t for t in s.get("transitions_to", []) or [] if t in keys]

    # Return FrontendScene objects so callers can fold the result into a
    # FrontendPlan with type(plan)(**{**plan.to_dict(), **refined}).
    try:
        from core.game_genre_profile import FrontendScene
    except ImportError:  # pragma: no cover
        return product
    product["scenes"] = [
        FrontendScene(
            key=s.get("key", ""),
            transitions_to=s.get("transitions_to", []),
            api_deps=s.get("api_deps", []),
            is_overlay=bool(s.get("is_overlay")),
        )
        for s in product["scenes"]
    ]
    return product


def build_scenes_json(plan: Dict[str, Any]) -> Dict[str, Any]:
    """Serialize a refined plan as the `scenes.json` first-class contract.

    Callers write this to `<project>/scenes.json` (the frontend analogue of
    openapi.yaml) so frontend units, the L1 scene_flow gate and the browser
    verifier all read from the same declared DAG.
    """
    product = dict(plan)
    product = _ensure_boot(product)
    return {
        "schema": "prosper/frontend-plan/v1",
        "boot": product.get("boot", "main_menu"),
        "engine": product.get("engine", "godot"),
        "scale": product.get("scale", "small"),
        "scenes": [
            {
                **({} if s.get("key") is None else {"key": s.get("key")}),
                "transitions_to": s.get("transitions_to", []),
                "api_deps": s.get("api_deps", []),
                **({"is_overlay": True} if s.get("is_overlay") else {}),
            }
            for s in product.get("scenes", [])
        ],
    }
