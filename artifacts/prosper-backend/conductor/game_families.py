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
                  ["wall jump", "side-scrolling", "side scrolling", "auto-run", "auto run", "jetpack", "flappy", "geometry dash", "beat em up", "beat 'em up", "ninja", "doodle jump", "one-button", "platformer", "platform game", "side-scroll", "side scroll", "runner", "endless run",
                   "metroidvania", "jump", "mario"]),
    "top_down_action": ("Top-down/free-move real-time combat: space shooter, twin-stick, bullet hell, arena",
                        ["tank", "helicopter", "shoot", "gun", "zombies", "shooter", "shmup", "shoot 'em up", "shoot em up", "bullet hell", "twin-stick",
                         "twin stick", "space invaders", "asteroids", "galaga", "arena", "spaceship",
                         "starship", "alien", "laser", "survivors", "horde"]),
    "top_down_adventure": ("Top-down exploration with rooms/quests: Zelda-like, dungeon crawler, roguelite, small open world",
                           ["exploration", "island", "stealth", "sneak", "guards", "haunted house", "pokemon", "monster catching", "isaac", "sword", "zelda", "dungeon", "roguelike", "roguelite", "adventure", "rpg", "quest",
                            "open world", "explore", "overworld", "crawler"]),
    "grid_puzzle": ("Discrete grid rules: match-3, sokoban, falling blocks, 2048, minesweeper",
                    ["sudoku", "word search", "crossword", "bubble shooter", "mahjong", "snake game", "tile matching", "tiles", "pipes puzzle", "puzzle", "match-3", "match 3", "match three", "sokoban", "tetris", "2048",
                     "minesweeper", "sliding", "grid", "tile-matching", "block puzzle"]),
    "physics_toy": ("Aim-and-launch physics: slingshot, golf, pinball",
                    ["basketball", "plinko", "cut the rope", "flick", "stack", "ball drop", "physics", "slingshot", "angry birds", "golf", "pinball",
                     "catapult", "launch", "pool", "billiards"]),
    "turn_based": ("Turn-based decisions: card, board, tactics, deckbuilder",
                   ["tic tac toe", "tic-tac-toe", "blackjack", "casino", "dice", "slay the spire", "hearthstone", "jrpg battle", "party of three", "turn-based", "turn based", "card", "deck", "deckbuilder", "board game", "chess",
                    "checkers", "tactics", "solitaire", "poker", "tabletop"]),
    "wave_defense": ("Place-and-defend against waves: tower defense, base defense",
                     ["plants vs zombies", "lane defense", "turret", "turrets", "missile command", "defend", "defending", "kingdom rush", "tower defense", "tower defence", "td", "defend the base", "lanes"]),
    "management": ("Economy loop: tycoon, idle/clicker, farming, city-lite",
                   ["business", "sim", "lemonade", "upgrades", "harvest", "crops", "tycoon", "idle", "clicker", "incremental", "farm", "farming", "management",
                    "city builder", "shop", "restaurant", "colony"]),
    "racing": ("Vehicle control on a track: top-down racer, endless driver",
               ["motorbike", "bike", "trials", "boat race", "traffic", "track", "tracks", "racing", "racer", "race", "kart", "driving", "drift", "car", "lap"]),
    "narrative_ui": ("Choice/UI driven: visual novel, quiz, text adventure",
                     ["typing game", "text adventure", "story game", "detective", "novel", "visual novel", "quiz", "trivia", "text adventure", "interactive fiction",
                      "dating sim", "choose your own", "story-driven"]),
}

# Free-form genre labels that name a family outright.
_ALIASES = {
    "platformer": "side_view", "runner": "side_view",
    "shooter": "top_down_action", "space_shooter": "top_down_action", "sci_fi_shooter": "top_down_action",
    "shmup": "top_down_action", "arcade": "top_down_action", "breakout": "top_down_action", "brick_breaker": "top_down_action", "arkanoid": "top_down_action", "twinstick": "top_down_action", "twin_stick": "top_down_action", "survivors": "top_down_action", "survivor": "top_down_action", "bullet_heaven": "top_down_action",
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


# Loops the 2D browser pipeline does not build: first-person/3D, massively
# multiplayer, frame-precise fighting and music-timed rhythm games. These get
# 'unknown' (no template, no family gate) until a family exists for them.
_OUT_OF_SCOPE = ["3d", "first person", "first-person", "fps", "mmo", "mmorpg", "massively",
                 "thousands of players", "fighting game", "street fighter", "combos", "rhythm game",
                 "hitting notes", "vr"]


def _hits(signal: str, text: str) -> bool:
    return re.search(r"(?<![a-z0-9])" + re.escape(signal) + r"(?:s|es|ing)?(?![a-z0-9])", text) is not None


def family_of(genre: Optional[str], description: str = "") -> str:
    """Family for a (genre, description) pair; 'unknown' when nothing matches."""
    g = _norm(genre)
    if g in FAMILIES:
        return g
    if g in _ALIASES:
        return _ALIASES[g]
    text = f" {(genre or '').lower()} {(description or '').lower()} "
    if any(_hits(s, text) for s in _OUT_OF_SCOPE):
        return "unknown"
    best, best_score = "unknown", 0
    for fam, (_, signals) in FAMILIES.items():
        # multi-word phrases ("text adventure", "bubble shooter") are more
        # specific than the single words they contain, so they weigh more
        score = sum(len(s.split()) ** 2 for s in signals if _hits(s, text))
        # the genre label outweighs incidental description words
        score += sum(2 for s in signals if genre and _hits(s, genre.lower()))
        if score > best_score:
            best, best_score = fam, score
    return best


def describe(family: str) -> str:
    return FAMILIES.get(family, ("",))[0]


# ── 3D families (Godot) ───────────────────────────────────────────────────────
# Kept apart from FAMILIES: those key 2D templates, asset kits and Phaser play-gate bots, and a 3D
# request must not pick up a 2D one. family_of_3d is consulted when platform_routing says '3d'.
FAMILIES_3D: dict[str, tuple[str, list[str]]] = {
    "arena_3d": ("3D arena combat: first/third-person shooter, deathmatch, wave survival in an arena",
                 ["fps", "first person shooter", "first-person shooter", "deathmatch", "arena", "shooter", "capture the flag",
                  "battle royale", "team fight", "gun", "shoot", "horde", "survival shooter"]),
    "third_person_3d": ("Third-person action/adventure: exploration, melee, quests, small open world",
                        ["third person", "third-person", "action adventure", "hack and slash", "souls", "melee", "sword",
                         "dungeon", "open world", "explore", "rpg", "quest", "adventure", "stealth", "space trader", "trading game", "freighter"]),
    "racing_3d": ("Vehicle racing on a 3D track: kart, arcade racer, drift, time trial",
                  ["racing", "racer", "race", "kart", "drift", "lap", "time trial", "rally", "car", "driving"]),
    "platformer_3d": ("3D platforming: collect-a-thon, obstacle course, parkour",
                      ["platformer", "skyislands", "sky islands", "floating islands", "parkour", "obstacle course", "collectathon", "collect-a-thon", "jump", "climb",
                       "mario 64", "obby"]),
    "survival_coop_3d": ("Co-op survival and crafting: gather, build, defend, persist a shared world",
                         ["survival", "crafting", "craft", "base building", "build a base", "co-op", "coop", "sandbox",
                          "gather", "resource", "minecraft", "voxel", "zombie", "lumberjack", "lumber", "logging", "chop trees",
                          "sawmill", "farming", "farm", "harvest", "plant saplings"]),
    "strategy_3d": ("3D strategy and economy: RTS, city builder, tycoon, tower defense viewed in 3D",
                    ["rts", "real time strategy", "real-time strategy", "city builder", "tycoon", "tower defense",
                     "tower defence", "strategy", "colony", "base defense", "empire", "trade"]),
    "minigolf_3d": ("Mini golf / putting: aim, charge, putt through obstacle holes for par",
                    ["mini golf", "minigolf", "mini-golf", "putt", "putting", "golf", "putt putt", "crazy golf"]),
    "runner_3d": ("Endless lane runner: switch lanes, jump and slide past obstacles at rising speed",
                  ["endless runner", "infinite runner", "lane runner", "runner", "subway surfers", "temple run", "dodge traffic",
                   "endless run", "auto runner", "auto-runner"]),
    "naval_3d": ("Age-of-sail naval battle: trim sail, steer, and fire broadsides at enemy ships and forts in waves",
                 ["naval", "pirate ship", "pirate", "pirates", "sea battle", "naval battle", "broadside", "cannons", "galleon",
                  "sailing ship", "warship", "battleship", "ship battle", "high seas", "frigate", "buccaneer", "sea of thieves"]),
    "marble_3d": ("Marble tilt game: tilt the world to roll a ball through sky courses to the goal",
                  ["marble", "monkey ball", "super monkey ball", "tilt maze", "tilt the world", "rolling ball", "roll the ball", "ball roll",
                   "marble madness", "labyrinth", "balance ball", "ball maze", "rolling sky", "hamster ball"]),
    "cooking_3d": ("Kitchen rush: chop, cook, plate and serve orders against the clock",
                   ["cooking", "cook", "kitchen", "chef", "restaurant", "overcooked", "recipe", "recipes", "burger shop", "diner",
                    "food truck", "serve orders", "cooking mama", "bakery", "cafe", "café"]),
    "stack_3d": ("One-button tower stacker: drop sliding slabs, overhangs are cut off, stack as high as you can",
                 ["stack", "stacker", "stacking", "tower stack", "stack the blocks", "one button", "one-tap", "one tap", "hyper casual",
                  "hypercasual", "tap to drop", "tower builder", "build a tower", "stack tower"]),
    "puzzle_3d": ("Grid push-puzzle (Sokoban): push crates onto plates in hand-built vaults, undo, hints from a solver",
                  ["sokoban", "push puzzle", "push-puzzle", "crate puzzle", "box pushing", "push boxes", "push the crates", "push crates",
                   "block pushing", "logic puzzle", "grid puzzle", "puzzle game", "3d puzzle", "boxes onto"]),
    "bowling_3d": ("Ten-pin bowling: aim, spin and power, simulated pin action, full ten-frame scoring, optional bot rival",
                   ["bowling", "ten pin", "ten-pin", "tenpin", "bowling alley", "bowling lane", "skittles", "bowl a strike", "strikes and spares",
                    "knock down pins", "knock down the pins"]),
    "flight_3d": ("Arcade flying: bank and dive a plane through ring courses over islands, medal times, boost rings",
                  ["flight", "flying", "fly a plane", "airplane", "aeroplane", "plane game", "pilot", "stunt plane", "air race", "air racing",
                   "fly through rings", "through the rings", "ring course", "flight sim", "biplane", "seaplane", "glider"]),
    "billiards_3d": ("Eight-ball pool: aim, spin and power on a simulated table, full eight-ball rules, bot or friend",
                     ["pool", "billiards", "billiard", "8 ball", "8-ball", "eight ball", "eight-ball", "9 ball", "snooker", "cue sports",
                      "cue ball", "pool table", "pool hall", "shoot pool"]),
    "fishing_3d": ("Fishing: cast from a dock, read the bobber, strike on the bite and fight fish with line tension over a day",
                   ["fishing", "fish", "angler", "angling", "fisherman", "fishing rod", "rod and reel", "cast a line", "bobber", "lure",
                    "bait", "catch fish", "lake", "bass fishing", "fly fishing", "reel in"]),
    "archery_3d": ("Target archery: draw, steady and loose arrows with drop and wind at ringed faces, set match or tour",
                   ["archery", "archer", "bow and arrow", "bow and arrows", "longbow", "recurve", "compound bow", "arrows", "bullseye",
                    "target practice", "olympic archery", "crossbow", "shoot arrows", "robin hood"]),
    "ski_3d": ("Alpine ski racing: carve through slalom gates down a mountain, tuck, brake and jump against the clock",
               ["ski", "skiing", "skier", "slalom", "giant slalom", "downhill", "snowboard", "snowboarding", "ski race", "ski racing",
                "alpine", "slope", "mountain run", "powder", "snow race", "winter sports", "snowboard race", "down a mountain"]),
    "basketball_3d": ("Basketball shooting: jump shots with a release meter at a real hoop, three-point contest against the clock",
                      ["basketball", "hoops", "hoop", "three-point", "three point", "3-point", "free throw", "free throws", "jump shot",
                       "slam dunk", "dunk", "nba", "shootout", "shooting contest", "money ball", "streetball"]),
    "penalty_3d": ("Football penalty shootout: aim, bend and power a spot kick past the keeper, then dive to save, five each then sudden death",
                   ["penalty", "penalties", "penalty kick", "penalty shootout", "spot kick", "spot kicks", "soccer", "football", "goalkeeper",
                    "goalie", "keeper", "free kick", "world cup", "striker", "save penalties"]),
    "darts_3d": ("Darts in a pub: aim with hand sway, draw and release on a power meter, 501 double-out legs against a rival",
                 ["darts", "dart", "dartboard", "dart board", "bullseye", "bull's eye", "501", "301", "double out", "checkout", "oche",
                  "pub game", "treble 20", "one hundred and eighty"]),
    "rhythm_3d": ("Rhythm game: hit four lanes of notes in time with generated synthwave music, holds, combo and grade, on a neon highway",
                  ["rhythm", "rhythm game", "beat", "to the beat", "notes", "hit the notes", "guitar hero", "dance dance", "ddr",
                   "osu", "music game", "synthwave", "beat saber", "taiko", "song", "combo meter"]),
    "pinball_3d": ("Pinball machine: flippers, plunger skill shot, pop bumpers, slingshots, drop targets, lanes, multipliers and jackpot, with real ball physics",
                   ["pinball", "pinball machine", "pinball table", "flipper", "flippers", "pop bumper", "bumpers", "plunger", "tilt",
                    "arcade pinball", "silverball", "multiball", "jackpot"]),
    "tennis_3d": ("Tennis: a singles match on grass, clay or hard court with real ball flight, timed swings, serves, deuce, sets and tiebreaks against a bot",
                  ["tennis", "tennis match", "wimbledon", "grand slam", "racket", "racquet", "serve and volley", "centre court", "center court",
                   "us open", "roland garros", "deuce", "tiebreak", "forehand", "backhand", "ace"]),
    "railshooter_3d": ("On-rails space shooter: steer a fighter through squadrons and asteroid fields, lasers, lock-on missiles, barrel rolls, a mothership boss",
                       ["rail shooter", "on-rails", "on rails", "star fox", "starfox", "space shooter", "space combat", "dogfight", "fighter jet",
                        "starfighter", "barrel roll", "shoot em up", "shmup", "space battle", "asteroid field", "mothership"]),
    "airhockey_3d": ("Air hockey: a neon arcade table with real puck physics, rails and bank shots, a mallet you drag, first to seven against a bot",
                     ["air hockey", "air-hockey", "airhockey", "puck", "mallet", "hockey table", "neon table", "table hockey",
                      "arcade hockey", "glide hockey", "slot the puck", "bank shot"]),
    "curling_3d": ("Curling: deliver granite stones down the ice with weight and turn, sweep them home, hog line, free guard zone, hammer and ends against a bot team",
                   ["curling", "curling stone", "curling stones", "stones on ice", "stone on ice", "sweep the ice", "sweeping the ice", "curling broom",
                    "hog line", "free guard zone", "bonspiel", "draw to the button", "into the house"]),
}


# genre names the catalogue uses that are not family names (a seed named for its game, not its family)
_ALIASES_3D = {"space_trader": "third_person_3d", "trader": "third_person_3d", "freighter": "third_person_3d", "city_builder": "strategy_3d", "dungeon_3d": "third_person_3d"}


def family_of_3d(genre: Optional[str], description: str = "") -> str:
    """3D family for a request, or 'unknown_3d' when nothing matches."""
    g = _norm(genre)
    if g in FAMILIES_3D:
        return g
    if g in _ALIASES_3D:
        return _ALIASES_3D[g]
    text = f" {(genre or '').lower()} {(description or '').lower()} "
    best, best_score = "unknown_3d", 0
    for fam, (_, signals) in FAMILIES_3D.items():
        score = sum(len(s.split()) ** 2 for s in signals if _hits(s, text))
        score += sum(2 for s in signals if genre and _hits(s, genre.lower()))
        if score > best_score:
            best, best_score = fam, score
    return best


def describe_3d(family: str) -> str:
    return FAMILIES_3D.get(family, ("",))[0]
