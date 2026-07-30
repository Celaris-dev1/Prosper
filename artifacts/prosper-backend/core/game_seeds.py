"""
core/game_seeds.py — Prosper Game Knowledge Seed Library
=========================================================
Curated seed URLs for /learn auto-scheduling on first boot.
On startup, if the skill registry has < 50 game skills, Prosper silently
schedules weekly crawl jobs for all seeds so the L4 semantic layer is
primed with authoritative game documentation before the first user build.

Also provides topic → platform mapping for crystal routing in scaffold prompts.
"""
from __future__ import annotations
from typing import Dict, List

# ── Seed library ──────────────────────────────────────────────────────────────

GAME_SEEDS: Dict[str, List[str]] = {
    # Godot 4
    "godot4-api":          ["https://docs.godotengine.org/en/stable/classes/"],
    "godot4-best-practices":["https://docs.godotengine.org/en/stable/tutorials/best_practices/"],
    "godot4-physics":      ["https://docs.godotengine.org/en/stable/tutorials/physics/"],
    "gdscript":            ["https://docs.godotengine.org/en/stable/tutorials/scripting/gdscript/"],
    "godot4-shaders":      ["https://docs.godotengine.org/en/stable/tutorials/shaders/"],
    "godot4-multiplayer":  ["https://docs.godotengine.org/en/stable/tutorials/networking/"],
    "godot4-animation":    ["https://docs.godotengine.org/en/stable/tutorials/animation/"],
    "godot4-export":       ["https://docs.godotengine.org/en/stable/tutorials/export/"],
    # Phaser
    "phaser3-api":         ["https://photonstorm.github.io/phaser3-docs/"],
    "phaser3-examples":    ["https://phaser.io/examples"],
    "phaser3-tilemap":     ["https://phaser.io/examples/v3/category/tilemap"],
    # Roblox
    "roblox-api":          ["https://create.roblox.com/docs/reference/engine"],
    "roblox-luau":         ["https://luau.org/docs/"],
    "roblox-economy":      ["https://create.roblox.com/docs/production/monetization"],
    "roblox-datastores":   ["https://create.roblox.com/docs/cloud-services/datastores"],
    # Pygame
    "pygame-api":          ["https://www.pygame.org/docs/"],
    # Game design & math
    "game-patterns":       ["https://gameprogrammingpatterns.com/"],
    "game-math":           ["https://www.redblobgames.com/"],
    "game-ai-pathfinding": ["https://www.redblobgames.com/pathfinding/"],
    "procgen":             ["https://www.gamedeveloper.com/design/procedural-content-generation"],
    # Genre-specific
    "genre-platformer":    ["https://www.gamedeveloper.com/design/the-mechanics-of-platform-games"],
    "genre-rpg":           ["https://www.gamedeveloper.com/design/the-mechanics-of-rpgs"],
    # Monetization
    "game-monetization":   ["https://gameanalytics.com/blog/"],
    "steam-discovery":     ["https://partner.steamgames.com/doc/store/"],
}

# ── Platform → topic mapping (for scaffold crystal retrieval) ─────────────────

PLATFORM_TOPICS: Dict[str, List[str]] = {
    "godot":   ["godot4-api", "gdscript", "godot4-best-practices", "godot4-physics"],
    "phaser":  ["phaser3-api", "phaser3-examples"],
    "roblox":  ["roblox-api", "roblox-luau", "roblox-economy"],
    "pygame":  ["pygame-api"],
    "unity":   ["game-patterns"],
}

SHARED_TOPICS = ["game-patterns", "game-math"]

# ── Genre → mechanic hints (injected into scaffold prompts) ──────────────────

GENRE_MECHANICS: Dict[str, List[str]] = {
    "platformer":     ["jump", "movement", "collision", "camera", "checkpoints"],
    "rpg":            ["inventory", "dialogue", "combat", "leveling", "quests"],
    "shooter":        ["shooting", "projectiles", "enemy-ai", "health", "spawn"],
    "puzzle":         ["grid", "physics", "state-machine", "hints", "undo"],
    "tower_defense":  ["wave-spawner", "path-finding", "towers", "economy", "ui"],
    "survival":       ["crafting", "hunger", "day-night", "inventory", "world-gen"],
    "racing":         ["vehicle-physics", "lap-timer", "checkpoints", "camera", "ai-driver"],
    "horror":         ["jump-scare", "darkness", "sound", "inventory", "doors"],
    "card":           ["deck-management", "turn-order", "effects", "ui", "ai-opponent"],
    "battle_royale":  ["zone-shrink", "loot", "movement", "health", "inventory"],
}

def get_topics_for_build(platform: str, genre: str) -> List[str]:
    """Return the relevant /learn topics to retrieve crystals for a build."""
    topics = list(PLATFORM_TOPICS.get(platform.lower(), []))
    topics += SHARED_TOPICS
    if genre.lower() in GENRE_MECHANICS:
        topics.append(f"genre-{genre.lower()}")
    return list(dict.fromkeys(topics))  # deduplicated, ordered
