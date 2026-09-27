"""Core-loop game families.

Genre labels are open-ended ("roguelite deckbuilder", "cozy farming sim"),
so templates, asset kits and play-gate bots are keyed by the *family* a game
belongs to instead: the core loop it runs (MDA, Hunicke et al. 2004; VGDL,
Perez-Liebana et al. — a small vocabulary of movement/collision/termination
rules spans most 2D arcade games). A genre maps to one family; mixed genres
pick the family of their moment-to-moment loop.
"""
from __future__ import annotations

import re
from typing import Optional

# family -> (description, keyword signals). Order is tie-break priority.
FAMILIES: dict[str, tuple[str, list[str]]] = {
    "side_view": ("Side-view gravity: platformer, runner, metroidvania-lite",
                  ["platformer", "platform game", "side-scroll", "side scroll", "runner", "endless run",
                   "metroidvania", "jump", "mario"]),
    "top_down_action": ("Top-down/free-move real-time combat: space shooter, twin-stick, bullet hell, arena",
                        ["shooter", "shmup", "shoot 'em up", "shoot em up", "bullet hell", "twin-stick",
                         "twin stick", "space invaders", "asteroids", "galaga", "arena", "spaceship",
                         "starship", "alien", "laser", "survivors", "horde"]),
    "top_down_adventure": ("Top-down exploration with rooms/quests: Zelda-like, dungeon crawler, roguelite, small open world",
                           ["zelda", "dungeon", "roguelike", "roguelite", "adventure", "rpg", "quest",
                            "open world", "explore", "overworld", "crawler"]),
    "grid_puzzle": ("Discrete grid rules: match-3, sokoban, falling blocks, 2048, minesweeper",
                    ["puzzle", "match-3", "match 3", "match three", "sokoban", "tetris", "2048",
                     "minesweeper", "sliding", "grid", "tile-matching", "block puzzle"]),
    "physics_toy": ("Aim-and-launch physics: slingshot, golf, pinball, breakout",
                    ["physics", "slingshot", "angry birds", "golf", "pinball", "breakout", "arkanoid",
                     "catapult", "launch", "pool", "billiards"]),
    "turn_based": ("Turn-based decisions: card, board, tactics, deckbuilder",
                   ["turn-based", "turn based", "card", "deck", "deckbuilder", "board game", "chess",
                    "checkers", "tactics", "solitaire", "poker", "tabletop"]),
    "wave_defense": ("Place-and-defend against waves: tower defense, base defense",
                     ["tower defense", "tower defence", "td", "defend the base", "lanes", "waves of"]),
    "management": ("Economy loop: tycoon, idle/clicker, farming, city-lite",
                   ["tycoon", "idle", "clicker", "incremental", "farm", "farming", "management",
                    "city builder", "shop", "restaurant", "colony"]),
    "racing": ("Vehicle control on a track: top-down racer, endless driver",
               ["racing", "racer", "race", "kart", "driving", "drift", "car", "lap"]),
    "narrative_ui": ("Choice/UI driven: visual novel, quiz, text adventure",
                     ["visual novel", "quiz", "trivia", "text adventure", "interactive fiction",
                      "dating sim", "choose your own", "story-driven"]),
}

# Free-form genre labels that name a family outright.
_ALIASES = {
    "platformer": "side_view", "runner": "side_view",
    "shooter": "top_down_action", "space_shooter": "top_down_action", "sci_fi_shooter": "top_down_action",
    "shmup": "top_down_action", "arcade": "top_down_action",
    "rpg": "top_down_adventure", "adventure": "top_down_adventure", "roguelike": "top_down_adventure",
    "open_world": "top_down_adventure", "fantasy_mmorpg": "top_down_adventure",
    "puzzle": "grid_puzzle", "match3": "grid_puzzle",
    "physics": "physics_toy",
    "card_game": "turn_based", "strategy": "turn_based", "board": "turn_based",
    "tower_defense": "wave_defense", "moba": "wave_defense",
    "tycoon": "management", "idle": "management", "simulator": "management", "city_builder_4x": "management",
    "racing": "racing",
    "visual_novel": "narrative_ui", "quiz": "narrative_ui",
}


def _norm(s: Optional[str]) -> str:
    return re.sub(r"[\s\-]+", "_", (s or "").strip().lower())


def family_of(genre: Optional[str], description: str = "") -> str:
    """Family for a (genre, description) pair; 'unknown' when nothing matches."""
    g = _norm(genre)
    if g in FAMILIES:
        return g
    if g in _ALIASES:
        return _ALIASES[g]
    text = f" {(genre or '').lower()} {(description or '').lower()} "
    best, best_score = "unknown", 0
    for fam, (_, signals) in FAMILIES.items():
        score = sum(1 for s in signals if re.search(r"(?<![a-z])" + re.escape(s) + r"(?![a-z])", text))
        # the genre label outweighs incidental description words
        score += sum(2 for s in signals if s in (genre or "").lower())
        if score > best_score:
            best, best_score = fam, score
    return best


def describe(family: str) -> str:
    return FAMILIES.get(family, ("",))[0]
