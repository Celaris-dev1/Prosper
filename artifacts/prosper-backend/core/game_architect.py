"""
Game Architect — Prosper 3.25
==============================
Turns natural-language game descriptions into structured GameSpec objects
and platform-specific architect plans for the builder.

3.25 upgrades:
  - Full Godot 4 GDScript file templates for 12 genres
  - Full Unity C# file templates for 12 genres
  - Per-genre Phaser 3 file structures (6 genres)
  - Per-genre Pygame file structures (7 genres)
  - Multiplayer-variant Roblox files for shooter / rpg / survival
  - 6 new genres: simulator, sandbox, battle_royale, sports, stealth, idle (full)
  - Highest-score genre detection (vs first-match) for accuracy
  - Expanded keyword lists (20+ new patterns)
  - Godot + Unity build rules in system prompt
  - Multiplayer scaffolding differentiation
"""
from __future__ import annotations

import json
import os
import re
from typing import Any, Dict, List, Optional

from core.llm import llm_call
from core.skill_injector import inject_skills

# ── Platform detection keywords ──────────────────────────────────────────────
_PLATFORM_KEYWORDS: Dict[str, List[str]] = {
    "roblox+lua": [
        "roblox", "roblox studio", "rbx", "luau", "lua roblox",
        "tycoon", "obby", "obby game", "roleplay game", "roblox experience",
        "game pass", "developer product", "robux", "roblox game",
        "roblox lua", "roblox script",
    ],
    "phaser+js": [
        "phaser", "phaser3", "phaser 3", "web game", "browser game", "html5 game",
        "javascript game", "js game", "canvas game", "html game",
        "typescript game",
    ],
    "pygame": [
        "pygame", "python game", "python pygame", "desktop game python",
        "py game", "python desktop",
    ],
    "godot+gdscript": [
        "godot", "gdscript", "godot engine", "godot 4", "godot game",
        "gd script", "godot 3",
    ],
    "unity+csharp": [
        "unity", "unity3d", "c# game", "csharp game", "unity engine",
        "unity game", "monobehaviour", "unity script",
    ],
}

_DEFAULT_PLATFORM = "roblox+lua"

# ── Genre detection — highest-score wins ────────────────────────────────────
_GENRE_KEYWORDS: Dict[str, List[str]] = {
    "shooter": [
        "shooter", "shoot", "shooting", "fps", "tps", "gun", "bullet",
        "enemy waves", "wave shooter", "space shooter", "alien", "invader",
        "gunfight", "sniper", "laser", "blast", "first person shooter",
        "third person shooter", "shoot em up", "shmup",
    ],
    "platformer": [
        "platformer", "platform", "jump", "run and jump", "side scroller",
        "sidescroller", "mario", "obstacle course", "2d platformer",
        "3d platformer", "hop", "side-scrolling", "double jump",
    ],
    "tycoon": [
        "tycoon", "build and earn", "factory", "idle tycoon", "business",
        "empire", "dropper", "money maker", "cash machine", "shop tycoon",
        "city builder", "management", "economy game", "resource management",
    ],
    "rpg": [
        "rpg", "role playing", "quest", "level up", "stats", "inventory",
        "sword", "magic", "adventure rpg", "role-playing", "dungeon",
        "fantasy", "mage", "warrior", "hero", "xp", "experience points",
        "skill tree", "dialogue", "loot",
    ],
    "obby": [
        "obby", "obstacle course", "parkour", "obstacle",
        "jumping puzzle", "timed run", "course",
    ],
    "racing": [
        "racing", "race", "car", "kart", "speed", "track", "drift",
        "formula", "driving", "vehicle race", "lap", "checkpoint race",
        "motorcycle", "bike race",
    ],
    "survival": [
        "survival", "survive", "crafting", "resources", "hunger", "health",
        "permadeath", "craft", "gather", "build and survive", "base building",
        "zombie survival", "wilderness", "day night",
    ],
    "tower_defense": [
        "tower defense", "tower defence", "td game", "defend", "towers",
        "wave defense", "base defense", "protect the base", "place towers",
    ],
    "puzzle": [
        "puzzle", "match", "solve", "logic", "brain", "match 3",
        "sliding puzzle", "match-3", "word puzzle", "sokoban",
        "physics puzzle", "riddle",
    ],
    "idle": [
        "idle", "clicker", "incremental", "auto", "passive income",
        "cookie clicker", "idle game", "tap", "prestige", "autoclicker",
    ],
    "fighting": [
        "fighting", "fight", "combat", "pvp", "brawl", "beat em up",
        "1v1", "duel", "arena fight", "fighting game", "beat-em-up",
        "martial arts",
    ],
    "horror": [
        "horror", "scary", "survive the killer", "flee", "jumpscare",
        "escape", "monster", "haunted", "creepy", "thriller", "stalker",
        "flee from", "hide from",
    ],
    "simulator": [
        "simulator", "simulate", "sim", "life sim", "flight sim",
        "farming sim", "truck sim", "driving sim", "job simulator",
        "pet simulator", "fishing sim", "cooking sim", "mining sim",
    ],
    "sandbox": [
        "sandbox", "open world", "free roam", "build anything",
        "creative mode", "voxel", "minecraft-like", "exploration",
        "no objectives", "freeform",
    ],
    "battle_royale": [
        "battle royale", "last man standing", "last player standing",
        "shrinking zone", "zone", "drop zone", "fortnite-like",
        "pubg-like", "br game", "battle royal",
    ],
    "sports": [
        "football", "soccer", "basketball", "baseball", "tennis",
        "golf", "hockey", "volleyball", "sport game", "athletic",
        "olympic", "tournament",
    ],
    "stealth": [
        "stealth", "sneak", "hide", "ninja", "spy", "infiltrate",
        "avoid detection", "camouflage", "assassin", "invisible",
    ],
}

_DEFAULT_GENRE = "shooter"

# ── Multiplayer detection ────────────────────────────────────────────────────
_MULTIPLAYER_KEYWORDS = [
    "multiplayer", "multi-player", "pvp", "co-op", "coop",
    "team", "friends", "server", "online", "versus",
    "battle royale", "mmo", "massively multiplayer", "guild",
    "party", "matchmaking",
]
_SINGLEPLAYER_KEYWORDS = [
    "single player", "singleplayer", "single-player", "solo",
    "one player", "offline", "alone",
]


# ═══════════════════════════════════════════════════════════
# ROBLOX FILE STRUCTURES
# ═══════════════════════════════════════════════════════════
_ROBLOX_FILE_STRUCTURE: Dict[str, List[dict]] = {
    "shooter": [
        {"path": "ServerScriptService/GameManager.server.lua",        "purpose": "Round loop, wave spawning, game state machine"},
        {"path": "ServerScriptService/EnemyAI.server.lua",            "purpose": "Enemy NPC movement, targeting, damage logic"},
        {"path": "ServerScriptService/WeaponManager.server.lua",      "purpose": "Server-side hit registration and damage application"},
        {"path": "ServerScriptService/DataManager.server.lua",        "purpose": "DataStore persistence: scores, kills, wave progress"},
        {"path": "ServerScriptService/LeaderboardManager.server.lua", "purpose": "OrderedDataStore for top scores leaderboard"},
        {"path": "ReplicatedStorage/Remotes/GameEvents.lua",          "purpose": "RemoteEvent and RemoteFunction definitions"},
        {"path": "ReplicatedStorage/Modules/Config.lua",              "purpose": "Game constants: wave size, damage, speeds"},
        {"path": "ReplicatedStorage/Modules/PlayerData.lua",          "purpose": "Shared player data type definitions"},
        {"path": "StarterPlayerScripts/LocalMain.client.lua",         "purpose": "Client init, input handling, camera setup"},
        {"path": "StarterGui/HUD/HealthBar.lua",                      "purpose": "Health bar, wave counter, score UI"},
        {"path": "StarterGui/HUD/Crosshair.lua",                      "purpose": "Dynamic crosshair UI"},
        {"path": "StarterGui/LeaderboardGui/LeaderboardUI.lua",       "purpose": "Top scores display panel"},
    ],
    "tycoon": [
        {"path": "ServerScriptService/TycoonManager.server.lua",      "purpose": "Tycoon ownership, button purchases, conveyor logic"},
        {"path": "ServerScriptService/DataManager.server.lua",        "purpose": "DataStore: cash, owned buttons, upgrades"},
        {"path": "ServerScriptService/CurrencyManager.server.lua",    "purpose": "Cash income loop and collector logic"},
        {"path": "ReplicatedStorage/Remotes/TycoonEvents.lua",        "purpose": "RemoteEvents for button buys and cash updates"},
        {"path": "ReplicatedStorage/Modules/Config.lua",              "purpose": "Prices, dropper rates, upgrade multipliers"},
        {"path": "StarterPlayerScripts/LocalMain.client.lua",         "purpose": "Client init and tycoon assignment"},
        {"path": "StarterGui/HUD/CashDisplay.lua",                    "purpose": "Animated cash counter UI"},
        {"path": "StarterGui/ShopGui/ShopUI.lua",                     "purpose": "Upgrade shop panel"},
    ],
    "obby": [
        {"path": "ServerScriptService/CheckpointManager.server.lua",  "purpose": "Checkpoint saving, respawn to last checkpoint"},
        {"path": "ServerScriptService/StageManager.server.lua",       "purpose": "Stage loading, completion detection, timing"},
        {"path": "ServerScriptService/DataManager.server.lua",        "purpose": "DataStore: stage progress, best times"},
        {"path": "ReplicatedStorage/Remotes/ObbyEvents.lua",          "purpose": "RemoteEvents for checkpoint and stage events"},
        {"path": "ReplicatedStorage/Modules/Config.lua",              "purpose": "Stage count, respawn delay, time limits"},
        {"path": "StarterPlayerScripts/LocalMain.client.lua",         "purpose": "Client input, camera, kill brick handling"},
        {"path": "StarterGui/HUD/StageDisplay.lua",                   "purpose": "Current stage and timer UI"},
    ],
    "rpg": [
        {"path": "ServerScriptService/CombatManager.server.lua",      "purpose": "Hit detection, damage, death, respawn"},
        {"path": "ServerScriptService/QuestManager.server.lua",       "purpose": "Quest tracking, completion, rewards"},
        {"path": "ServerScriptService/NPCManager.server.lua",         "purpose": "NPC spawning, dialogue, pathfinding"},
        {"path": "ServerScriptService/DataManager.server.lua",        "purpose": "DataStore: level, XP, inventory, quest states"},
        {"path": "ServerScriptService/InventoryManager.server.lua",   "purpose": "Item pickups, drops, equipment logic"},
        {"path": "ReplicatedStorage/Remotes/RPGEvents.lua",           "purpose": "RemoteEvents for combat, quests, inventory"},
        {"path": "ReplicatedStorage/Modules/Config.lua",              "purpose": "Stats formulas, XP table, item definitions"},
        {"path": "ReplicatedStorage/Modules/ItemCatalog.lua",         "purpose": "All item definitions: weapons, armor, consumables"},
        {"path": "StarterPlayerScripts/LocalMain.client.lua",         "purpose": "Client combat input, camera, dialogue"},
        {"path": "StarterGui/HUD/StatsDisplay.lua",                   "purpose": "Health, XP bar, level UI"},
        {"path": "StarterGui/InventoryGui/InventoryUI.lua",           "purpose": "Inventory grid UI with drag and drop"},
        {"path": "StarterGui/QuestGui/QuestUI.lua",                   "purpose": "Quest log UI"},
    ],
    "survival": [
        {"path": "ServerScriptService/SurvivalManager.server.lua",    "purpose": "Hunger, thirst, health drain over time"},
        {"path": "ServerScriptService/CraftingManager.server.lua",    "purpose": "Crafting recipes and resource combining"},
        {"path": "ServerScriptService/WorldManager.server.lua",       "purpose": "Day/night cycle, resource spawning"},
        {"path": "ServerScriptService/DataManager.server.lua",        "purpose": "DataStore: survival stats, inventory, position"},
        {"path": "ReplicatedStorage/Remotes/SurvivalEvents.lua",      "purpose": "RemoteEvents for crafting, eating, building"},
        {"path": "ReplicatedStorage/Modules/Config.lua",              "purpose": "Drain rates, recipe table, spawn rates"},
        {"path": "StarterPlayerScripts/LocalMain.client.lua",         "purpose": "Client input, building placement"},
        {"path": "StarterGui/HUD/SurvivalHUD.lua",                    "purpose": "Hunger/thirst/health bars UI"},
        {"path": "StarterGui/CraftingGui/CraftingUI.lua",             "purpose": "Crafting recipe grid UI"},
    ],
    "tower_defense": [
        {"path": "ServerScriptService/WaveManager.server.lua",        "purpose": "Wave spawning, enemy pathing to base"},
        {"path": "ServerScriptService/TowerManager.server.lua",       "purpose": "Tower placement, targeting, shooting logic"},
        {"path": "ServerScriptService/EconomyManager.server.lua",     "purpose": "Currency from kills, tower purchase costs"},
        {"path": "ServerScriptService/DataManager.server.lua",        "purpose": "DataStore: high scores, unlocked towers"},
        {"path": "ReplicatedStorage/Remotes/TDEvents.lua",            "purpose": "RemoteEvents for tower placement and upgrades"},
        {"path": "ReplicatedStorage/Modules/Config.lua",              "purpose": "Tower stats, wave definitions, path waypoints"},
        {"path": "StarterPlayerScripts/LocalMain.client.lua",         "purpose": "Tower placement UI and interaction"},
        {"path": "StarterGui/HUD/GameHUD.lua",                        "purpose": "Lives, currency, wave counter UI"},
        {"path": "StarterGui/TowerShop/ShopUI.lua",                   "purpose": "Tower selection and purchase UI"},
    ],
    "racing": [
        {"path": "ServerScriptService/RaceManager.server.lua",        "purpose": "Lap counting, finish detection, race results"},
        {"path": "ServerScriptService/DataManager.server.lua",        "purpose": "DataStore: best lap times, win counts"},
        {"path": "ReplicatedStorage/Remotes/RaceEvents.lua",          "purpose": "RemoteEvents for lap, finish, position"},
        {"path": "ReplicatedStorage/Modules/Config.lua",              "purpose": "Track count, vehicle speeds, lap limits"},
        {"path": "StarterPlayerScripts/LocalVehicleClient.client.lua","purpose": "Vehicle input, camera follow"},
        {"path": "StarterGui/HUD/RaceHUD.lua",                        "purpose": "Speed, position, lap timer UI"},
    ],
    "horror": [
        {"path": "ServerScriptService/GameManager.server.lua",        "purpose": "Game loop, killer/monster AI state machine"},
        {"path": "ServerScriptService/MonsterAI.server.lua",          "purpose": "Monster pathfinding, hearing, vision cone detection"},
        {"path": "ServerScriptService/DataManager.server.lua",        "purpose": "DataStore: wins, escapes, deaths"},
        {"path": "ReplicatedStorage/Remotes/HorrorEvents.lua",        "purpose": "RemoteEvents for jumpscare, caught, escaped"},
        {"path": "ReplicatedStorage/Modules/Config.lua",              "purpose": "Monster speed, detection radius, objective list"},
        {"path": "StarterPlayerScripts/LocalMain.client.lua",         "purpose": "Client movement, flashlight, heartbeat effects"},
        {"path": "StarterGui/HUD/HorrorHUD.lua",                      "purpose": "Heartbeat, objectives checklist, caught screen"},
    ],
    "platformer": [
        {"path": "ServerScriptService/LevelManager.server.lua",       "purpose": "Level loading, checkpoint management"},
        {"path": "ServerScriptService/DataManager.server.lua",        "purpose": "DataStore: level progress, collectables, deaths"},
        {"path": "ReplicatedStorage/Remotes/PlatformerEvents.lua",    "purpose": "RemoteEvents for level complete, collectables"},
        {"path": "ReplicatedStorage/Modules/Config.lua",              "purpose": "Jump power, gravity, collectable values"},
        {"path": "StarterPlayerScripts/LocalMain.client.lua",         "purpose": "Enhanced character control, double jump, dash"},
        {"path": "StarterGui/HUD/PlatformerHUD.lua",                  "purpose": "Lives, collectables, level timer UI"},
    ],
    "simulator": [
        {"path": "ServerScriptService/SimulatorManager.server.lua",   "purpose": "Core simulation loop, pet/tool/upgrade logic"},
        {"path": "ServerScriptService/DataManager.server.lua",        "purpose": "DataStore: coins, rebirths, pets, upgrades"},
        {"path": "ServerScriptService/PetManager.server.lua",         "purpose": "Pet equipping, aura, multiplier logic"},
        {"path": "ServerScriptService/RebirthManager.server.lua",     "purpose": "Rebirth system: reset stats, give multiplier"},
        {"path": "ReplicatedStorage/Remotes/SimEvents.lua",           "purpose": "RemoteEvents for actions, upgrades, rebirths"},
        {"path": "ReplicatedStorage/Modules/Config.lua",              "purpose": "Coin rates, upgrade costs, pet rarities"},
        {"path": "ReplicatedStorage/Modules/PetCatalog.lua",          "purpose": "All pet definitions with rarities and multipliers"},
        {"path": "StarterPlayerScripts/LocalMain.client.lua",         "purpose": "Auto-collect loop, interaction prompts"},
        {"path": "StarterGui/HUD/SimHUD.lua",                         "purpose": "Coin counter, rebirth button, pet display"},
        {"path": "StarterGui/ShopGui/ShopUI.lua",                     "purpose": "Upgrade and pet egg shop"},
    ],
    "sandbox": [
        {"path": "ServerScriptService/WorldManager.server.lua",       "purpose": "Block placement/removal, world state persistence"},
        {"path": "ServerScriptService/DataManager.server.lua",        "purpose": "DataStore: placed blocks, world state, inventory"},
        {"path": "ReplicatedStorage/Remotes/SandboxEvents.lua",       "purpose": "RemoteEvents for block place, destroy, interact"},
        {"path": "ReplicatedStorage/Modules/Config.lua",              "purpose": "Block types, world size, interaction range"},
        {"path": "ReplicatedStorage/Modules/BlockCatalog.lua",        "purpose": "All block types with properties"},
        {"path": "StarterPlayerScripts/LocalMain.client.lua",         "purpose": "Block selection, placement preview, tool switching"},
        {"path": "StarterGui/HUD/InventoryBar.lua",                   "purpose": "Hotbar with block types, selected block UI"},
        {"path": "StarterGui/MenuGui/PauseMenu.lua",                  "purpose": "Save, settings, quit menu"},
    ],
    "battle_royale": [
        {"path": "ServerScriptService/GameManager.server.lua",        "purpose": "Lobby, countdown, match lifecycle, winner detection"},
        {"path": "ServerScriptService/ZoneManager.server.lua",        "purpose": "Shrinking safe zone, storm damage logic"},
        {"path": "ServerScriptService/LootManager.server.lua",        "purpose": "Weapon and supply drops, chest spawning"},
        {"path": "ServerScriptService/DataManager.server.lua",        "purpose": "DataStore: wins, kills, matches played"},
        {"path": "ReplicatedStorage/Remotes/BREvents.lua",            "purpose": "RemoteEvents for zone, kills, inventory"},
        {"path": "ReplicatedStorage/Modules/Config.lua",              "purpose": "Zone shrink timing, loot table, damage values"},
        {"path": "StarterPlayerScripts/LocalMain.client.lua",         "purpose": "Client input, inventory hotbar, minimap"},
        {"path": "StarterGui/HUD/BRHUD.lua",                          "purpose": "Player count, zone timer, kill feed, health"},
        {"path": "StarterGui/InventoryGui/InventoryUI.lua",           "purpose": "Weapon/item pickup and switching UI"},
    ],
    "fighting": [
        {"path": "ServerScriptService/CombatManager.server.lua",      "purpose": "Hit detection, combo logic, health sync"},
        {"path": "ServerScriptService/MatchManager.server.lua",       "purpose": "Round system, score tracking, rematch"},
        {"path": "ServerScriptService/DataManager.server.lua",        "purpose": "DataStore: win/loss record, unlocked moves"},
        {"path": "ReplicatedStorage/Remotes/FightEvents.lua",         "purpose": "RemoteEvents for attacks, blocks, specials"},
        {"path": "ReplicatedStorage/Modules/Config.lua",              "purpose": "Damage values, cooldowns, combo windows"},
        {"path": "ReplicatedStorage/Modules/MoveList.lua",            "purpose": "All character moves with inputs and damage"},
        {"path": "StarterPlayerScripts/LocalMain.client.lua",         "purpose": "Input detection for combos and specials"},
        {"path": "StarterGui/HUD/FightHUD.lua",                       "purpose": "Health bars, round counter, timer"},
    ],
    "idle": [
        {"path": "ServerScriptService/IdleManager.server.lua",        "purpose": "Passive income loop, offline earnings calc"},
        {"path": "ServerScriptService/DataManager.server.lua",        "purpose": "DataStore: currency, upgrades, last online time"},
        {"path": "ReplicatedStorage/Remotes/IdleEvents.lua",          "purpose": "RemoteEvents for upgrades, prestige, collect"},
        {"path": "ReplicatedStorage/Modules/Config.lua",              "purpose": "Income rates, upgrade costs, prestige multipliers"},
        {"path": "StarterPlayerScripts/LocalMain.client.lua",         "purpose": "Auto-collect, UI update loop"},
        {"path": "StarterGui/HUD/IdleHUD.lua",                        "purpose": "Currency display, income/sec, prestige button"},
        {"path": "StarterGui/UpgradeGui/UpgradeUI.lua",               "purpose": "Upgrade tree panel"},
    ],
    "sports": [
        {"path": "ServerScriptService/GameManager.server.lua",        "purpose": "Match logic, scoring, timer, team assignment"},
        {"path": "ServerScriptService/BallManager.server.lua",        "purpose": "Ball physics, goal detection, out-of-bounds"},
        {"path": "ServerScriptService/DataManager.server.lua",        "purpose": "DataStore: goals, wins, assists"},
        {"path": "ReplicatedStorage/Remotes/SportsEvents.lua",        "purpose": "RemoteEvents for goals, fouls, game state"},
        {"path": "ReplicatedStorage/Modules/Config.lua",              "purpose": "Match duration, team sizes, ball speed"},
        {"path": "StarterPlayerScripts/LocalMain.client.lua",         "purpose": "Player movement, kick/pass input"},
        {"path": "StarterGui/HUD/SportsHUD.lua",                      "purpose": "Score, timer, team display UI"},
    ],
    "stealth": [
        {"path": "ServerScriptService/GuardAI.server.lua",            "purpose": "Guard patrol, vision cone, hearing, alert states"},
        {"path": "ServerScriptService/MissionManager.server.lua",     "purpose": "Objective tracking, detection failure, extraction"},
        {"path": "ServerScriptService/DataManager.server.lua",        "purpose": "DataStore: missions completed, ghost runs"},
        {"path": "ReplicatedStorage/Remotes/StealthEvents.lua",       "purpose": "RemoteEvents for detection, objectives, alerts"},
        {"path": "ReplicatedStorage/Modules/Config.lua",              "purpose": "Vision range, hearing radius, alert decay rates"},
        {"path": "StarterPlayerScripts/LocalMain.client.lua",         "purpose": "Stealth movement, crouch, distraction items"},
        {"path": "StarterGui/HUD/StealthHUD.lua",                     "purpose": "Noise meter, alert level, objectives UI"},
    ],
    "puzzle": [
        {"path": "ServerScriptService/PuzzleManager.server.lua",      "purpose": "Puzzle state validation, solution checking"},
        {"path": "ServerScriptService/DataManager.server.lua",        "purpose": "DataStore: completed puzzles, hints used"},
        {"path": "ReplicatedStorage/Remotes/PuzzleEvents.lua",        "purpose": "RemoteEvents for moves, solutions, hints"},
        {"path": "ReplicatedStorage/Modules/Config.lua",              "purpose": "Puzzle definitions, hint costs, difficulty"},
        {"path": "StarterPlayerScripts/LocalMain.client.lua",         "purpose": "Drag-and-drop or click puzzle interactions"},
        {"path": "StarterGui/HUD/PuzzleHUD.lua",                      "purpose": "Move counter, hint button, level display"},
    ],
}

# Multiplayer extra files overlaid on single-player base
_ROBLOX_MP_EXTRA: Dict[str, List[dict]] = {
    "shooter": [
        {"path": "ServerScriptService/TeamManager.server.lua",        "purpose": "Team assignment, friendly fire prevention"},
        {"path": "ServerScriptService/KillFeedManager.server.lua",    "purpose": "Kill feed events, last killer tracking"},
        {"path": "ServerScriptService/RespawnManager.server.lua",     "purpose": "Player respawn with invincibility frames"},
        {"path": "ReplicatedStorage/Remotes/MPEvents.lua",            "purpose": "Multiplayer-specific: kill feed, team updates"},
        {"path": "StarterGui/HUD/KillFeed.lua",                       "purpose": "Live kill feed overlay"},
        {"path": "StarterGui/HUD/Minimap.lua",                        "purpose": "Player position minimap"},
    ],
    "rpg": [
        {"path": "ServerScriptService/PartyManager.server.lua",       "purpose": "Party formation, shared XP, group quests"},
        {"path": "ServerScriptService/TradeManager.server.lua",       "purpose": "Player-to-player item trading"},
        {"path": "ReplicatedStorage/Remotes/MPEvents.lua",            "purpose": "Party, trade, guild events"},
        {"path": "StarterGui/PartyGui/PartyUI.lua",                   "purpose": "Party member list with health bars"},
        {"path": "StarterGui/TradeGui/TradeUI.lua",                   "purpose": "Trade window UI"},
    ],
    "survival": [
        {"path": "ServerScriptService/BaseManager.server.lua",        "purpose": "Shared base building, permission system"},
        {"path": "ServerScriptService/AllianceManager.server.lua",    "purpose": "Tribe/group system, shared storage"},
        {"path": "ReplicatedStorage/Remotes/MPEvents.lua",            "purpose": "Alliance, base, raiding events"},
        {"path": "StarterGui/AllianceGui/AllianceUI.lua",             "purpose": "Alliance member list and management"},
    ],
}

_DEFAULT_ROBLOX_FILES = _ROBLOX_FILE_STRUCTURE["shooter"]


# ═══════════════════════════════════════════════════════════
# PHASER 3 FILE STRUCTURES (per-genre)
# ═══════════════════════════════════════════════════════════
_PHASER_FILE_STRUCTURE: Dict[str, List[dict]] = {
    "_default": [
        {"path": "index.html",                "purpose": "Game host page, loads Phaser and main.js"},
        {"path": "src/main.js",               "purpose": "Phaser game config, scene list, canvas setup"},
        {"path": "src/scenes/Preload.js",     "purpose": "Asset preloading (sprites, audio)"},
        {"path": "src/scenes/Menu.js",        "purpose": "Main menu screen with start button"},
        {"path": "src/scenes/Game.js",        "purpose": "Core gameplay scene: player, enemies, physics"},
        {"path": "src/scenes/UI.js",          "purpose": "HUD overlay: score, health, lives"},
        {"path": "src/scenes/GameOver.js",    "purpose": "Game over screen"},
        {"path": "src/entities/Player.js",    "purpose": "Player class: movement, shooting, animation"},
        {"path": "src/entities/Enemy.js",     "purpose": "Enemy class: AI, movement patterns, health"},
        {"path": "src/utils/Constants.js",    "purpose": "Game constants"},
        {"path": "package.json",              "purpose": "vite 5+ dev server"},
    ],
    "platformer": [
        {"path": "index.html",                    "purpose": "Game host page"},
        {"path": "src/main.js",                   "purpose": "Phaser config with arcade physics"},
        {"path": "src/scenes/Preload.js",         "purpose": "Load tileset, sprites, audio"},
        {"path": "src/scenes/Menu.js",            "purpose": "Main menu"},
        {"path": "src/scenes/Level1.js",          "purpose": "First level: tilemap, platforms, collectables"},
        {"path": "src/scenes/Level2.js",          "purpose": "Second level with new hazards"},
        {"path": "src/scenes/UI.js",              "purpose": "Lives, coins, timer HUD"},
        {"path": "src/entities/Player.js",        "purpose": "Player: walk, jump, double-jump, dash, wall-slide"},
        {"path": "src/entities/Enemy.js",         "purpose": "Patrol enemy, flying enemy"},
        {"path": "src/entities/Collectable.js",   "purpose": "Coin, gem, power-up pickups"},
        {"path": "src/utils/Constants.js",        "purpose": "Jump force, gravity, level bounds"},
        {"path": "package.json",                  "purpose": "vite 5+ dev server"},
    ],
    "tower_defense": [
        {"path": "index.html",                    "purpose": "Game host"},
        {"path": "src/main.js",                   "purpose": "Phaser config"},
        {"path": "src/scenes/Preload.js",         "purpose": "Load tower/enemy assets"},
        {"path": "src/scenes/Menu.js",            "purpose": "Menu with level select"},
        {"path": "src/scenes/Game.js",            "purpose": "Main TD scene: path, towers, waves"},
        {"path": "src/scenes/UI.js",              "purpose": "Currency, lives, wave HUD"},
        {"path": "src/entities/Tower.js",         "purpose": "Base tower class with targeting and shooting"},
        {"path": "src/entities/Enemy.js",         "purpose": "Enemy walking path, health bar"},
        {"path": "src/managers/WaveManager.js",   "purpose": "Wave definitions, spawn timing"},
        {"path": "src/managers/PathManager.js",   "purpose": "Pathfinding along waypoints"},
        {"path": "src/utils/Constants.js",        "purpose": "Tower stats, enemy values, wave data"},
        {"path": "package.json",                  "purpose": "vite 5+"},
    ],
    "rpg": [
        {"path": "index.html",                    "purpose": "Game host"},
        {"path": "src/main.js",                   "purpose": "Phaser config with tilemap scenes"},
        {"path": "src/scenes/Preload.js",         "purpose": "Load tilesets, character sprites, audio"},
        {"path": "src/scenes/World.js",           "purpose": "Overworld map with NPCs and doors"},
        {"path": "src/scenes/Dungeon.js",         "purpose": "Dungeon combat scene"},
        {"path": "src/scenes/BattleUI.js",        "purpose": "Combat HUD"},
        {"path": "src/scenes/Inventory.js",       "purpose": "Inventory and equipment screen"},
        {"path": "src/entities/Player.js",        "purpose": "Player stats, movement, attack"},
        {"path": "src/entities/NPC.js",           "purpose": "NPC dialogue trees"},
        {"path": "src/entities/Enemy.js",         "purpose": "Enemy combat AI and drops"},
        {"path": "src/systems/InventorySystem.js","purpose": "Item management, equip, use"},
        {"path": "src/utils/Constants.js",        "purpose": "Stats formulas, XP tables"},
        {"path": "package.json",                  "purpose": "vite 5+"},
    ],
    "puzzle": [
        {"path": "index.html",                    "purpose": "Game host"},
        {"path": "src/main.js",                   "purpose": "Phaser config"},
        {"path": "src/scenes/Preload.js",         "purpose": "Load puzzle assets"},
        {"path": "src/scenes/Menu.js",            "purpose": "Level select screen"},
        {"path": "src/scenes/Game.js",            "purpose": "Core puzzle scene with grid"},
        {"path": "src/scenes/UI.js",              "purpose": "Move counter, hint, reset HUD"},
        {"path": "src/entities/Tile.js",          "purpose": "Puzzle tile with states and animations"},
        {"path": "src/systems/PuzzleLogic.js",    "purpose": "Solution validation, hint generation"},
        {"path": "src/data/Levels.js",            "purpose": "All puzzle level definitions"},
        {"path": "src/utils/Constants.js",        "purpose": "Grid size, animation speeds"},
        {"path": "package.json",                  "purpose": "vite 5+"},
    ],
    "racing": [
        {"path": "index.html",                    "purpose": "Game host"},
        {"path": "src/main.js",                   "purpose": "Phaser config"},
        {"path": "src/scenes/Preload.js",         "purpose": "Load track tilemap, car sprites"},
        {"path": "src/scenes/Menu.js",            "purpose": "Car/track select"},
        {"path": "src/scenes/Race.js",            "purpose": "Main race scene with physics cars"},
        {"path": "src/scenes/Results.js",         "purpose": "Race results and lap times"},
        {"path": "src/entities/Car.js",           "purpose": "Car physics: acceleration, steering, drift"},
        {"path": "src/entities/AIOpponent.js",    "purpose": "AI racer with waypoint following"},
        {"path": "src/managers/LapManager.js",    "purpose": "Checkpoint and lap counting"},
        {"path": "src/utils/Constants.js",        "purpose": "Car stats, track waypoints"},
        {"path": "package.json",                  "purpose": "vite 5+"},
    ],
}


# ═══════════════════════════════════════════════════════════
# PYGAME FILE STRUCTURES (per-genre)
# ═══════════════════════════════════════════════════════════
_PYGAME_FILE_STRUCTURE: Dict[str, List[dict]] = {
    "_default": [
        {"path": "main.py",                   "purpose": "Entry point: game loop, event handling"},
        {"path": "game/settings.py",          "purpose": "Screen size, FPS, colors, game constants"},
        {"path": "game/player.py",            "purpose": "Player class: movement, shooting, collision"},
        {"path": "game/enemy.py",             "purpose": "Enemy classes: AI, wave patterns"},
        {"path": "game/bullet.py",            "purpose": "Bullet physics and collision"},
        {"path": "game/hud.py",               "purpose": "Score, health, wave display"},
        {"path": "game/menu.py",              "purpose": "Main menu and game over screens"},
        {"path": "game/sound.py",             "purpose": "Sound effect and music manager"},
        {"path": "requirements.txt",          "purpose": "pygame==2.5.2"},
        {"path": "tests/test_player.py",      "purpose": "Unit tests for player movement and collision"},
    ],
    "platformer": [
        {"path": "main.py",                   "purpose": "Game loop and state machine"},
        {"path": "game/settings.py",          "purpose": "Resolution, gravity, jump constants"},
        {"path": "game/player.py",            "purpose": "Player: walk, jump, double-jump, animations"},
        {"path": "game/enemies.py",           "purpose": "Patrol and flying enemies"},
        {"path": "game/platforms.py",         "purpose": "Static, moving, crumbling platforms"},
        {"path": "game/tilemap.py",           "purpose": "Pytmx tilemap loader and renderer"},
        {"path": "game/camera.py",            "purpose": "Smooth camera follow with bounds"},
        {"path": "game/collectables.py",      "purpose": "Coins, gems, power-ups"},
        {"path": "game/hud.py",               "purpose": "Lives, coins, timer overlay"},
        {"path": "game/menu.py",              "purpose": "Main menu and level complete screens"},
        {"path": "requirements.txt",          "purpose": "pygame==2.5.2 pytmx==3.31"},
        {"path": "tests/test_player.py",      "purpose": "Jump physics and collision tests"},
    ],
    "rpg": [
        {"path": "main.py",                   "purpose": "Game loop and scene manager"},
        {"path": "game/settings.py",          "purpose": "Tile size, stats formulas, XP table"},
        {"path": "game/player.py",            "purpose": "Player stats, equipment, spells"},
        {"path": "game/combat.py",            "purpose": "Turn-based or real-time combat logic"},
        {"path": "game/enemy.py",             "purpose": "Enemy AI, drops, XP reward"},
        {"path": "game/npc.py",               "purpose": "NPC dialogue tree system"},
        {"path": "game/tilemap.py",           "purpose": "Overworld and dungeon tilemap"},
        {"path": "game/inventory.py",         "purpose": "Item management, equipment slots"},
        {"path": "game/hud.py",               "purpose": "Health, mana, XP bar"},
        {"path": "game/menu.py",              "purpose": "Start menu, pause, game over"},
        {"path": "requirements.txt",          "purpose": "pygame==2.5.2 pytmx==3.31"},
        {"path": "tests/test_combat.py",      "purpose": "Damage calculation tests"},
    ],
    "puzzle": [
        {"path": "main.py",                   "purpose": "Game loop and puzzle state machine"},
        {"path": "game/settings.py",          "purpose": "Grid size, colors, animation speed"},
        {"path": "game/grid.py",              "purpose": "Puzzle grid logic and move validation"},
        {"path": "game/tile.py",              "purpose": "Tile class with type and animation"},
        {"path": "game/levels.py",            "purpose": "Level definitions and progression"},
        {"path": "game/ui.py",                "purpose": "Move counter, hint button, reset"},
        {"path": "game/menu.py",              "purpose": "Level select and results screens"},
        {"path": "requirements.txt",          "purpose": "pygame==2.5.2"},
        {"path": "tests/test_grid.py",        "purpose": "Solution validation tests"},
    ],
    "survival": [
        {"path": "main.py",                   "purpose": "Game loop and world tick"},
        {"path": "game/settings.py",          "purpose": "World size, drain rates, day length"},
        {"path": "game/player.py",            "purpose": "Player stats: hunger, thirst, health"},
        {"path": "game/world.py",             "purpose": "Procedural world: biomes, resource nodes"},
        {"path": "game/crafting.py",          "purpose": "Recipe table and crafting logic"},
        {"path": "game/inventory.py",         "purpose": "Inventory management"},
        {"path": "game/enemy.py",             "purpose": "Night-time enemy spawning and AI"},
        {"path": "game/hud.py",               "purpose": "Status bars: health, hunger, thirst"},
        {"path": "game/menu.py",              "purpose": "Main menu and death screen"},
        {"path": "requirements.txt",          "purpose": "pygame==2.5.2 noise==1.2.2"},
        {"path": "tests/test_crafting.py",    "purpose": "Recipe validation tests"},
    ],
    "racing": [
        {"path": "main.py",                   "purpose": "Race loop and state machine"},
        {"path": "game/settings.py",          "purpose": "Car stats, track config, physics constants"},
        {"path": "game/car.py",               "purpose": "Car physics: acceleration, steering, drift"},
        {"path": "game/track.py",             "purpose": "Track rendering and checkpoint detection"},
        {"path": "game/ai_opponent.py",       "purpose": "AI racer with waypoint following"},
        {"path": "game/hud.py",               "purpose": "Speed, position, lap timer"},
        {"path": "game/menu.py",              "purpose": "Car select and race results screens"},
        {"path": "requirements.txt",          "purpose": "pygame==2.5.2"},
        {"path": "tests/test_physics.py",     "purpose": "Car physics unit tests"},
    ],
    "idle": [
        {"path": "main.py",                   "purpose": "Game loop and auto-income tick"},
        {"path": "game/settings.py",          "purpose": "Income rates, upgrade costs, prestige table"},
        {"path": "game/economy.py",           "purpose": "Currency management, prestige, offline earnings"},
        {"path": "game/upgrades.py",          "purpose": "Upgrade tree definitions and purchase logic"},
        {"path": "game/save.py",              "purpose": "JSON save/load with offline time calc"},
        {"path": "game/ui.py",                "purpose": "Upgrade panel, currency display, prestige button"},
        {"path": "requirements.txt",          "purpose": "pygame==2.5.2"},
    ],
}


# ═══════════════════════════════════════════════════════════
# GODOT 4 GDScript FILE STRUCTURES
# ═══════════════════════════════════════════════════════════
_GODOT_FILE_STRUCTURE: Dict[str, List[dict]] = {
    "_default": [
        {"path": "project.godot",                         "purpose": "Project configuration file"},
        {"path": "scenes/Main.tscn",                      "purpose": "Main scene entry point"},
        {"path": "scenes/Main.gd",                        "purpose": "Main script: game state, autoload setup"},
        {"path": "scenes/Player.tscn",                    "purpose": "Player scene with CollisionShape2D"},
        {"path": "scenes/Player.gd",                      "purpose": "Player movement, health, input handling"},
        {"path": "scenes/UI/HUD.tscn",                    "purpose": "HUD scene with health bar and score"},
        {"path": "scenes/UI/HUD.gd",                      "purpose": "HUD script: update display from signals"},
        {"path": "autoload/GameManager.gd",               "purpose": "Autoload: global game state, signals"},
        {"path": "autoload/SaveManager.gd",               "purpose": "Autoload: save/load with FileAccess"},
        {"path": "resources/player_stats.gd",             "purpose": "Resource: player stats data class"},
    ],
    "shooter": [
        {"path": "project.godot",                         "purpose": "Project config"},
        {"path": "scenes/Game.tscn",                      "purpose": "Main game scene"},
        {"path": "scenes/Game.gd",                        "purpose": "Wave spawning loop, game state machine"},
        {"path": "scenes/Player.tscn",                    "purpose": "CharacterBody3D/2D player"},
        {"path": "scenes/Player.gd",                      "purpose": "Player movement, shooting, health"},
        {"path": "scenes/Weapons/Bullet.tscn",            "purpose": "Bullet scene with Area3D/2D"},
        {"path": "scenes/Weapons/Bullet.gd",              "purpose": "Bullet velocity, hit detection, despawn"},
        {"path": "scenes/Enemies/BasicEnemy.tscn",        "purpose": "Basic enemy scene"},
        {"path": "scenes/Enemies/BasicEnemy.gd",          "purpose": "Enemy AI, NavigationAgent, health"},
        {"path": "scenes/UI/HUD.tscn",                    "purpose": "Health, ammo, wave counter"},
        {"path": "scenes/UI/HUD.gd",                      "purpose": "HUD signal updates"},
        {"path": "autoload/GameManager.gd",               "purpose": "Global score, waves, leaderboard"},
        {"path": "autoload/SaveManager.gd",               "purpose": "High score persistence to user://"},
    ],
    "platformer": [
        {"path": "project.godot",                         "purpose": "Project config with 2D physics"},
        {"path": "scenes/World.tscn",                     "purpose": "World scene with TileMap and level nodes"},
        {"path": "scenes/World.gd",                       "purpose": "Level management, checkpoint handling"},
        {"path": "scenes/Player.tscn",                    "purpose": "CharacterBody2D player scene"},
        {"path": "scenes/Player.gd",                      "purpose": "move_and_slide, jump, double-jump, coyote time"},
        {"path": "scenes/Enemies/Patrol.tscn",            "purpose": "Patrol enemy scene"},
        {"path": "scenes/Enemies/Patrol.gd",              "purpose": "Patrol AI with area detection"},
        {"path": "scenes/Collectables/Coin.tscn",         "purpose": "Coin collectable with AnimatedSprite2D"},
        {"path": "scenes/UI/HUD.tscn",                    "purpose": "Lives, coins, timer HUD"},
        {"path": "scenes/UI/HUD.gd",                      "purpose": "HUD signal connections"},
        {"path": "autoload/GameManager.gd",               "purpose": "Global state: lives, score, current level"},
        {"path": "autoload/SaveManager.gd",               "purpose": "JSON save to user:// directory"},
    ],
    "rpg": [
        {"path": "project.godot",                         "purpose": "Project config with 2D physics"},
        {"path": "scenes/World.tscn",                     "purpose": "Overworld TileMap with NPCs"},
        {"path": "scenes/World.gd",                       "purpose": "World transitions, NPC spawning"},
        {"path": "scenes/Player.tscn",                    "purpose": "Player with CharacterBody2D"},
        {"path": "scenes/Player.gd",                      "purpose": "Movement, attack, stats, equipment"},
        {"path": "scenes/NPC/NPC.tscn",                   "purpose": "NPC with dialogue trigger area"},
        {"path": "scenes/NPC/NPC.gd",                     "purpose": "Dialogue tree with rich labels"},
        {"path": "scenes/Combat/Enemy.tscn",              "purpose": "Combat enemy scene"},
        {"path": "scenes/Combat/Enemy.gd",                "purpose": "Enemy combat AI and drops"},
        {"path": "scenes/UI/HUD.tscn",                    "purpose": "HP, MP, XP bar"},
        {"path": "scenes/UI/HUD.gd",                      "purpose": "HUD update from player signals"},
        {"path": "scenes/UI/Inventory.tscn",              "purpose": "Inventory grid screen"},
        {"path": "scenes/UI/Inventory.gd",                "purpose": "Item display, equip, use logic"},
        {"path": "autoload/GameManager.gd",               "purpose": "Global quest state, party"},
        {"path": "autoload/SaveManager.gd",               "purpose": "Full game state serialisation"},
        {"path": "resources/item_data.gd",                "purpose": "Item resource class: name, stats, icon"},
    ],
    "survival": [
        {"path": "project.godot",                         "purpose": "Project config"},
        {"path": "scenes/World.tscn",                     "purpose": "Procedural world with TileMap"},
        {"path": "scenes/World.gd",                       "purpose": "Day/night cycle, resource respawn"},
        {"path": "scenes/Player.tscn",                    "purpose": "Player with survival stats"},
        {"path": "scenes/Player.gd",                      "purpose": "Hunger/thirst drain, crafting, building"},
        {"path": "scenes/Crafting/CraftingUI.tscn",       "purpose": "Crafting grid popup scene"},
        {"path": "scenes/Crafting/CraftingUI.gd",         "purpose": "Recipe display, ingredient check"},
        {"path": "scenes/Enemies/NightCreature.tscn",     "purpose": "Night enemy scene"},
        {"path": "scenes/Enemies/NightCreature.gd",       "purpose": "Navigation2D pathfinding AI"},
        {"path": "scenes/UI/HUD.tscn",                    "purpose": "Health, hunger, thirst, inventory bar"},
        {"path": "scenes/UI/HUD.gd",                      "purpose": "Status bar updates"},
        {"path": "autoload/GameManager.gd",               "purpose": "Global world state, time"},
        {"path": "autoload/SaveManager.gd",               "purpose": "Player and world state save"},
        {"path": "resources/recipe_data.gd",              "purpose": "Crafting recipe resource class"},
    ],
    "tower_defense": [
        {"path": "project.godot",                         "purpose": "Project config"},
        {"path": "scenes/Game.tscn",                      "purpose": "Main TD scene with path and grid"},
        {"path": "scenes/Game.gd",                        "purpose": "Wave controller, currency, lives"},
        {"path": "scenes/Towers/ArrowTower.tscn",         "purpose": "Arrow tower scene"},
        {"path": "scenes/Towers/ArrowTower.gd",           "purpose": "Targeting nearest enemy, fire rate"},
        {"path": "scenes/Towers/MagicTower.tscn",         "purpose": "Magic tower with AoE slow"},
        {"path": "scenes/Towers/MagicTower.gd",           "purpose": "AoE slow and damage"},
        {"path": "scenes/Enemies/BasicEnemy.tscn",        "purpose": "Enemy following Path2D"},
        {"path": "scenes/Enemies/BasicEnemy.gd",          "purpose": "PathFollow2D movement, health"},
        {"path": "scenes/UI/HUD.tscn",                    "purpose": "Lives, gold, wave counter"},
        {"path": "scenes/UI/ShopPanel.tscn",              "purpose": "Tower selection and placement UI"},
        {"path": "autoload/GameManager.gd",               "purpose": "Global wave state, score"},
    ],
    "racing": [
        {"path": "project.godot",                         "purpose": "Project config with 3D physics"},
        {"path": "scenes/Track.tscn",                     "purpose": "Track scene with checkpoints"},
        {"path": "scenes/Track.gd",                       "purpose": "Lap counting, race start/finish"},
        {"path": "scenes/Car.tscn",                       "purpose": "VehicleBody3D player car"},
        {"path": "scenes/Car.gd",                         "purpose": "Engine torque, braking, drift physics"},
        {"path": "scenes/AI/AIcar.tscn",                  "purpose": "AI opponent car"},
        {"path": "scenes/AI/AIcar.gd",                    "purpose": "Waypoint following AI driver"},
        {"path": "scenes/UI/HUD.tscn",                    "purpose": "Speed, lap, position HUD"},
        {"path": "scenes/UI/HUD.gd",                      "purpose": "Speedometer and lap updates"},
        {"path": "autoload/GameManager.gd",               "purpose": "Race session state, best times"},
        {"path": "autoload/SaveManager.gd",               "purpose": "Best lap time persistence"},
    ],
    "horror": [
        {"path": "project.godot",                         "purpose": "Project config with dark env"},
        {"path": "scenes/Game.tscn",                      "purpose": "Main horror scene"},
        {"path": "scenes/Game.gd",                        "purpose": "Game loop, jumpscare triggers, objectives"},
        {"path": "scenes/Player.tscn",                    "purpose": "First-person player with flashlight"},
        {"path": "scenes/Player.gd",                      "purpose": "WASD + mouse look, sanity system"},
        {"path": "scenes/Monster.tscn",                   "purpose": "Monster with NavigationAgent3D"},
        {"path": "scenes/Monster.gd",                     "purpose": "Pathfinding, hearing detection, chase AI"},
        {"path": "scenes/UI/HUD.tscn",                    "purpose": "Heartbeat, objectives, caught overlay"},
        {"path": "scenes/UI/HUD.gd",                      "purpose": "Dynamic heartbeat animation on stress"},
        {"path": "autoload/GameManager.gd",               "purpose": "Global objective tracking"},
    ],
    "puzzle": [
        {"path": "project.godot",                         "purpose": "Project config"},
        {"path": "scenes/Game.tscn",                      "purpose": "Puzzle grid scene"},
        {"path": "scenes/Game.gd",                        "purpose": "Puzzle state machine and solution check"},
        {"path": "scenes/Tile.tscn",                      "purpose": "Individual puzzle tile scene"},
        {"path": "scenes/Tile.gd",                        "purpose": "Tile type, animation, click handling"},
        {"path": "scenes/UI/HUD.tscn",                    "purpose": "Move counter, hint button"},
        {"path": "scenes/UI/LevelSelect.tscn",            "purpose": "Level selection grid"},
        {"path": "autoload/GameManager.gd",               "purpose": "Level definitions and progress"},
        {"path": "autoload/SaveManager.gd",               "purpose": "Completed levels and star ratings"},
    ],
    "simulator": [
        {"path": "project.godot",                         "purpose": "Project config"},
        {"path": "scenes/World.tscn",                     "purpose": "Simulation world scene"},
        {"path": "scenes/World.gd",                       "purpose": "Auto-income tick, pet logic"},
        {"path": "scenes/Player.tscn",                    "purpose": "Player character"},
        {"path": "scenes/Player.gd",                      "purpose": "Click/tap actions, tool equipped"},
        {"path": "scenes/Pets/Pet.tscn",                  "purpose": "Pet scene with aura effect"},
        {"path": "scenes/Pets/Pet.gd",                    "purpose": "Pet follow, multiplier application"},
        {"path": "scenes/UI/HUD.tscn",                    "purpose": "Currency, rebirth, pet display"},
        {"path": "scenes/UI/ShopPanel.tscn",              "purpose": "Upgrade and egg shop"},
        {"path": "autoload/GameManager.gd",               "purpose": "Currency, rebirths, owned pets"},
        {"path": "autoload/SaveManager.gd",               "purpose": "All sim progress persistence"},
        {"path": "resources/pet_data.gd",                 "purpose": "Pet rarity, multiplier, icon resource"},
    ],
    "idle": [
        {"path": "project.godot",                         "purpose": "Project config"},
        {"path": "scenes/Game.tscn",                      "purpose": "Main idle game scene"},
        {"path": "scenes/Game.gd",                        "purpose": "Auto-income timer, prestige logic"},
        {"path": "scenes/UI/UpgradePanel.tscn",           "purpose": "Upgrade list with buy buttons"},
        {"path": "scenes/UI/UpgradePanel.gd",             "purpose": "Upgrade unlock, cost display"},
        {"path": "scenes/UI/HUD.tscn",                    "purpose": "Currency and income/sec display"},
        {"path": "scenes/UI/HUD.gd",                      "purpose": "AnimatedCounter for smooth currency updates"},
        {"path": "autoload/GameManager.gd",               "purpose": "Currency, all upgrade states"},
        {"path": "autoload/SaveManager.gd",               "purpose": "Offline time calculation on load"},
    ],
    "fighting": [
        {"path": "project.godot",                         "purpose": "Project config"},
        {"path": "scenes/Arena.tscn",                     "purpose": "Fight arena scene"},
        {"path": "scenes/Arena.gd",                       "purpose": "Round system, score, rematch logic"},
        {"path": "scenes/Fighter.tscn",                   "purpose": "Fighter scene with hitboxes"},
        {"path": "scenes/Fighter.gd",                     "purpose": "move_and_slide, combo input buffer, blocking"},
        {"path": "scenes/AI/FighterAI.gd",                "purpose": "AI fighter with reaction time and aggression"},
        {"path": "scenes/UI/HUD.tscn",                    "purpose": "Health bars, round counter, timer"},
        {"path": "scenes/UI/HUD.gd",                      "purpose": "Animated health bar drain"},
        {"path": "autoload/GameManager.gd",               "purpose": "Match state, character selection"},
        {"path": "data/move_data.gd",                     "purpose": "Move definitions: input, frames, damage"},
    ],
    "sandbox": [
        {"path": "project.godot",                         "purpose": "Project config with 3D"},
        {"path": "scenes/World.tscn",                     "purpose": "Voxel world scene"},
        {"path": "scenes/World.gd",                       "purpose": "Chunk generation and block placement"},
        {"path": "scenes/Player.tscn",                    "purpose": "First-person player"},
        {"path": "scenes/Player.gd",                      "purpose": "Block raycast, place/destroy, hotbar"},
        {"path": "scenes/Blocks/BlockManager.gd",         "purpose": "Block type registry, placement rules"},
        {"path": "scenes/UI/Hotbar.tscn",                 "purpose": "Block hotbar UI"},
        {"path": "scenes/UI/Inventory.tscn",              "purpose": "Full inventory grid"},
        {"path": "autoload/GameManager.gd",               "purpose": "World state, selected block"},
        {"path": "autoload/SaveManager.gd",               "purpose": "Chunk serialisation to disk"},
    ],
    "battle_royale": [
        {"path": "project.godot",                         "purpose": "Project config with multiplayer"},
        {"path": "scenes/Game.tscn",                      "purpose": "Battle royale game scene"},
        {"path": "scenes/Game.gd",                        "purpose": "Match lifecycle, zone, player count"},
        {"path": "scenes/Player.tscn",                    "purpose": "Player with inventory and health"},
        {"path": "scenes/Player.gd",                      "purpose": "Movement, shooting, loot pickup"},
        {"path": "scenes/Zone/SafeZone.gd",               "purpose": "Shrinking zone damage and visual"},
        {"path": "scenes/Loot/LootCrate.tscn",            "purpose": "Loot crate with random weapon/item"},
        {"path": "scenes/UI/HUD.tscn",                    "purpose": "Players alive, zone timer, health"},
        {"path": "autoload/GameManager.gd",               "purpose": "Match state, alive players list"},
    ],
    "sports": [
        {"path": "project.godot",                         "purpose": "Project config"},
        {"path": "scenes/Stadium.tscn",                   "purpose": "Sports arena scene"},
        {"path": "scenes/Stadium.gd",                     "purpose": "Match logic, scoring, timer"},
        {"path": "scenes/Player.tscn",                    "purpose": "Player athlete"},
        {"path": "scenes/Player.gd",                      "purpose": "Movement, kick/throw/shoot action"},
        {"path": "scenes/Ball.tscn",                      "purpose": "Ball/puck/object physics scene"},
        {"path": "scenes/Ball.gd",                        "purpose": "RigidBody physics and goal detection"},
        {"path": "scenes/AI/AIPlayer.gd",                 "purpose": "AI team member with basic strategy"},
        {"path": "scenes/UI/HUD.tscn",                    "purpose": "Score, timer, team display"},
        {"path": "autoload/GameManager.gd",               "purpose": "Match state, team scores"},
    ],
    "stealth": [
        {"path": "project.godot",                         "purpose": "Project config"},
        {"path": "scenes/Level.tscn",                     "purpose": "Stealth level with guards and objectives"},
        {"path": "scenes/Level.gd",                       "purpose": "Objective tracking, alert system"},
        {"path": "scenes/Player.tscn",                    "purpose": "First/third person stealth player"},
        {"path": "scenes/Player.gd",                      "purpose": "Crouch, sneak speed, distraction throw"},
        {"path": "scenes/Guard.tscn",                     "purpose": "Guard with patrol waypoints"},
        {"path": "scenes/Guard.gd",                       "purpose": "Vision cone, hearing, NavigationAgent"},
        {"path": "scenes/UI/HUD.tscn",                    "purpose": "Noise meter, alert level, objectives"},
        {"path": "scenes/UI/HUD.gd",                      "purpose": "Alert level color transition"},
        {"path": "autoload/GameManager.gd",               "purpose": "Alert state, objective completion"},
    ],
}


# ═══════════════════════════════════════════════════════════
# UNITY C# FILE STRUCTURES
# ═══════════════════════════════════════════════════════════
_UNITY_FILE_STRUCTURE: Dict[str, List[dict]] = {
    "_default": [
        {"path": "Assets/Scripts/GameManager.cs",             "purpose": "Singleton GameManager with game state machine"},
        {"path": "Assets/Scripts/Player/PlayerController.cs", "purpose": "Player movement with CharacterController"},
        {"path": "Assets/Scripts/Player/PlayerHealth.cs",     "purpose": "Health, damage, death events"},
        {"path": "Assets/Scripts/UI/HUDManager.cs",           "purpose": "UI: health bar, score, game over screen"},
        {"path": "Assets/Scripts/Data/GameData.cs",           "purpose": "ScriptableObject for game configuration"},
        {"path": "Assets/Scripts/Audio/AudioManager.cs",      "purpose": "Singleton audio manager with pooled sources"},
        {"path": "Assets/Scripts/SaveLoad/SaveSystem.cs",     "purpose": "JSON save to Application.persistentDataPath"},
    ],
    "shooter": [
        {"path": "Assets/Scripts/GameManager.cs",                  "purpose": "Wave system, score, game state machine"},
        {"path": "Assets/Scripts/Player/PlayerController.cs",      "purpose": "FPS/TPS movement with CharacterController"},
        {"path": "Assets/Scripts/Player/PlayerShooting.cs",        "purpose": "Raycast/projectile shooting, ammo, reload"},
        {"path": "Assets/Scripts/Player/PlayerHealth.cs",          "purpose": "Health, damage, death"},
        {"path": "Assets/Scripts/Enemies/EnemyAI.cs",              "purpose": "NavMeshAgent pathfinding, attack logic"},
        {"path": "Assets/Scripts/Enemies/EnemyHealth.cs",          "purpose": "Enemy health, death, drop loot"},
        {"path": "Assets/Scripts/Enemies/WaveSpawner.cs",          "purpose": "Wave definitions and timed spawning"},
        {"path": "Assets/Scripts/Weapons/Projectile.cs",           "purpose": "Projectile velocity, hit detection, despawn"},
        {"path": "Assets/Scripts/Weapons/WeaponData.cs",           "purpose": "ScriptableObject for weapon stats"},
        {"path": "Assets/Scripts/UI/HUDManager.cs",                "purpose": "Health bar, ammo counter, wave display"},
        {"path": "Assets/Scripts/UI/LeaderboardUI.cs",             "purpose": "Score display and PlayerPrefs persistence"},
        {"path": "Assets/Scripts/Audio/AudioManager.cs",           "purpose": "Pooled audio sources for shoot, hit, music"},
    ],
    "platformer": [
        {"path": "Assets/Scripts/GameManager.cs",                      "purpose": "Level loading, lives, score"},
        {"path": "Assets/Scripts/Player/PlatformerController.cs",      "purpose": "Walk, jump, double-jump, wall-slide (Rigidbody2D)"},
        {"path": "Assets/Scripts/Player/PlayerHealth.cs",              "purpose": "Lives, hit invincibility frames"},
        {"path": "Assets/Scripts/Enemies/PatrolEnemy.cs",              "purpose": "Patrol with raycast edge/wall detection"},
        {"path": "Assets/Scripts/Enemies/FlyingEnemy.cs",              "purpose": "Sine-wave flying enemy"},
        {"path": "Assets/Scripts/Level/Checkpoint.cs",                 "purpose": "Checkpoint trigger with respawn logic"},
        {"path": "Assets/Scripts/Level/MovingPlatform.cs",             "purpose": "Moving platform with player parenting"},
        {"path": "Assets/Scripts/Collectables/Coin.cs",                "purpose": "Coin pickup with score event"},
        {"path": "Assets/Scripts/UI/HUDManager.cs",                    "purpose": "Lives, coins, timer display"},
        {"path": "Assets/Scripts/Audio/AudioManager.cs",               "purpose": "Jump, coin, death sounds"},
        {"path": "Assets/Scripts/SaveLoad/SaveSystem.cs",              "purpose": "Level progress and high scores"},
    ],
    "rpg": [
        {"path": "Assets/Scripts/GameManager.cs",              "purpose": "Game state, scene transitions, quest tracking"},
        {"path": "Assets/Scripts/Player/PlayerController.cs",  "purpose": "Top-down or third-person movement"},
        {"path": "Assets/Scripts/Player/PlayerStats.cs",       "purpose": "Level, XP, stat growth, equipment bonus"},
        {"path": "Assets/Scripts/Combat/CombatManager.cs",     "purpose": "Hit detection, damage calculation, effects"},
        {"path": "Assets/Scripts/Combat/EnemyAI.cs",           "purpose": "NavMesh enemy with patrol/chase/attack states"},
        {"path": "Assets/Scripts/Inventory/InventorySystem.cs","purpose": "Grid inventory: add, remove, use, equip"},
        {"path": "Assets/Scripts/Inventory/ItemData.cs",       "purpose": "ScriptableObject: item type, stats, icon"},
        {"path": "Assets/Scripts/Quests/QuestManager.cs",      "purpose": "Quest state machine, objectives, rewards"},
        {"path": "Assets/Scripts/Quests/QuestData.cs",         "purpose": "ScriptableObject: objectives, reward items"},
        {"path": "Assets/Scripts/NPC/NPCDialogue.cs",          "purpose": "Branching dialogue tree"},
        {"path": "Assets/Scripts/UI/HUDManager.cs",            "purpose": "HP/MP/XP bars, quest tracker"},
        {"path": "Assets/Scripts/UI/InventoryUI.cs",           "purpose": "Inventory grid UI with drag-and-drop"},
        {"path": "Assets/Scripts/SaveLoad/SaveSystem.cs",      "purpose": "JSON save to Application.persistentDataPath"},
    ],
    "survival": [
        {"path": "Assets/Scripts/GameManager.cs",              "purpose": "World state, day/night, difficulty scaling"},
        {"path": "Assets/Scripts/Player/PlayerController.cs",  "purpose": "Third-person movement with root motion"},
        {"path": "Assets/Scripts/Player/SurvivalStats.cs",     "purpose": "Hunger, thirst, temperature drain over time"},
        {"path": "Assets/Scripts/Crafting/CraftingSystem.cs",  "purpose": "Recipe table, ingredient check, craft result"},
        {"path": "Assets/Scripts/Crafting/RecipeData.cs",      "purpose": "ScriptableObject: ingredients, output item"},
        {"path": "Assets/Scripts/Building/BuildingSystem.cs",  "purpose": "Structure placement, grid snapping, durability"},
        {"path": "Assets/Scripts/World/ResourceNode.cs",       "purpose": "Tree/rock/ore pickup with respawn timer"},
        {"path": "Assets/Scripts/Enemies/NightEnemy.cs",       "purpose": "NavMesh hunter active only at night"},
        {"path": "Assets/Scripts/UI/HUDManager.cs",            "purpose": "Status bars: health, hunger, thirst"},
        {"path": "Assets/Scripts/SaveLoad/SaveSystem.cs",      "purpose": "World and player state persistence"},
    ],
    "tower_defense": [
        {"path": "Assets/Scripts/GameManager.cs",              "purpose": "Wave state, lives, currency, win/lose"},
        {"path": "Assets/Scripts/Towers/TowerBase.cs",         "purpose": "Abstract tower: targeting, attack timer"},
        {"path": "Assets/Scripts/Towers/ArrowTower.cs",        "purpose": "Arrow tower with single-target projectile"},
        {"path": "Assets/Scripts/Towers/CannonTower.cs",       "purpose": "Cannon tower with AoE splash"},
        {"path": "Assets/Scripts/Towers/TowerPlacer.cs",       "purpose": "Grid-based tower placement and preview"},
        {"path": "Assets/Scripts/Enemies/EnemyMovement.cs",    "purpose": "Waypoint following enemy movement"},
        {"path": "Assets/Scripts/Enemies/EnemyHealth.cs",      "purpose": "Health, death, reward currency"},
        {"path": "Assets/Scripts/Enemies/WaveSpawner.cs",      "purpose": "Wave definition and timed spawning"},
        {"path": "Assets/Scripts/UI/HUDManager.cs",            "purpose": "Lives, gold, wave display"},
        {"path": "Assets/Scripts/UI/TowerShopUI.cs",           "purpose": "Tower selection and purchase UI"},
    ],
    "racing": [
        {"path": "Assets/Scripts/GameManager.cs",              "purpose": "Race lifecycle, lap counting, results"},
        {"path": "Assets/Scripts/Car/CarController.cs",        "purpose": "WheelCollider-based car physics"},
        {"path": "Assets/Scripts/Car/CarData.cs",              "purpose": "ScriptableObject: max speed, torque, handling"},
        {"path": "Assets/Scripts/AI/AIDriver.cs",              "purpose": "Waypoint-based AI racer"},
        {"path": "Assets/Scripts/Track/CheckpointManager.cs",  "purpose": "Checkpoint order and lap counter"},
        {"path": "Assets/Scripts/Track/Checkpoint.cs",         "purpose": "Trigger collider checkpoint"},
        {"path": "Assets/Scripts/UI/HUDManager.cs",            "purpose": "Speed, position, lap timer"},
        {"path": "Assets/Scripts/SaveLoad/SaveSystem.cs",      "purpose": "Best lap time with PlayerPrefs"},
    ],
    "horror": [
        {"path": "Assets/Scripts/GameManager.cs",               "purpose": "Game state: explore, chase, caught, escaped"},
        {"path": "Assets/Scripts/Player/PlayerController.cs",   "purpose": "First-person movement, crouch, flashlight"},
        {"path": "Assets/Scripts/Player/SanitySystem.cs",       "purpose": "Sanity drain with hallucination effects"},
        {"path": "Assets/Scripts/Monster/MonsterAI.cs",         "purpose": "NavMesh hunter: patrol, investigate, chase"},
        {"path": "Assets/Scripts/Monster/MonsterSenses.cs",     "purpose": "Vision cone and hearing detection"},
        {"path": "Assets/Scripts/Objectives/ObjectiveManager.cs","purpose": "Collect/interact objectives tracking"},
        {"path": "Assets/Scripts/UI/HUDManager.cs",             "purpose": "Heartbeat, objectives, caught overlay"},
        {"path": "Assets/Scripts/Audio/AudioManager.cs",        "purpose": "Dynamic music intensity based on monster proximity"},
    ],
    "puzzle": [
        {"path": "Assets/Scripts/GameManager.cs",              "purpose": "Level progression, star ratings, hints"},
        {"path": "Assets/Scripts/Puzzle/PuzzleGrid.cs",        "purpose": "Grid management and move validation"},
        {"path": "Assets/Scripts/Puzzle/Tile.cs",              "purpose": "Tile type, state, animation trigger"},
        {"path": "Assets/Scripts/Puzzle/SolutionChecker.cs",   "purpose": "Win condition verification"},
        {"path": "Assets/Scripts/UI/HUDManager.cs",            "purpose": "Move counter, hint button, reset"},
        {"path": "Assets/Scripts/UI/LevelSelectUI.cs",         "purpose": "Level select with star ratings"},
        {"path": "Assets/Scripts/Data/LevelData.cs",           "purpose": "ScriptableObject: puzzle definition"},
        {"path": "Assets/Scripts/SaveLoad/SaveSystem.cs",      "purpose": "Completed levels and star counts"},
    ],
    "simulator": [
        {"path": "Assets/Scripts/GameManager.cs",              "purpose": "Auto-income tick, rebirth, pet system"},
        {"path": "Assets/Scripts/Player/PlayerController.cs",  "purpose": "Click/tap interaction for income"},
        {"path": "Assets/Scripts/Pets/PetManager.cs",          "purpose": "Pet equipping, multiplier calculation"},
        {"path": "Assets/Scripts/Pets/PetData.cs",             "purpose": "ScriptableObject: rarity, multiplier, sprite"},
        {"path": "Assets/Scripts/Economy/UpgradeManager.cs",   "purpose": "Upgrade tree with cost/multiplier scaling"},
        {"path": "Assets/Scripts/Economy/RebirthManager.cs",   "purpose": "Prestige system with permanent bonuses"},
        {"path": "Assets/Scripts/UI/HUDManager.cs",            "purpose": "Currency display, rebirth button"},
        {"path": "Assets/Scripts/UI/ShopUI.cs",                "purpose": "Pet egg and upgrade shop"},
        {"path": "Assets/Scripts/SaveLoad/SaveSystem.cs",      "purpose": "All economy state with offline earnings"},
    ],
    "idle": [
        {"path": "Assets/Scripts/GameManager.cs",              "purpose": "Income timer, prestige, offline earnings"},
        {"path": "Assets/Scripts/Economy/CurrencyManager.cs",  "purpose": "Double/decimal currency for large numbers"},
        {"path": "Assets/Scripts/Economy/UpgradeManager.cs",   "purpose": "Upgrade definitions and purchase logic"},
        {"path": "Assets/Scripts/UI/HUDManager.cs",            "purpose": "Animated big-number currency display"},
        {"path": "Assets/Scripts/UI/UpgradePanelUI.cs",        "purpose": "Upgrade list with cost and effect labels"},
        {"path": "Assets/Scripts/SaveLoad/SaveSystem.cs",      "purpose": "JSON save with offline time calculation"},
    ],
    "fighting": [
        {"path": "Assets/Scripts/GameManager.cs",              "purpose": "Round system, score, character select"},
        {"path": "Assets/Scripts/Fighter/FighterController.cs","purpose": "Rigidbody2D movement, input buffer for combos"},
        {"path": "Assets/Scripts/Fighter/HitboxManager.cs",    "purpose": "Attack hitbox activation per animation frame"},
        {"path": "Assets/Scripts/Fighter/FighterStats.cs",     "purpose": "Health, block, combo window data"},
        {"path": "Assets/Scripts/AI/FighterAI.cs",             "purpose": "Reactive AI with aggression and defense states"},
        {"path": "Assets/Scripts/Data/MoveData.cs",            "purpose": "ScriptableObject: move input, damage, frames"},
        {"path": "Assets/Scripts/UI/HUDManager.cs",            "purpose": "Health bars with animated drain effect"},
        {"path": "Assets/Scripts/Audio/AudioManager.cs",       "purpose": "Hit, special, combo sound effects"},
    ],
    "battle_royale": [
        {"path": "Assets/Scripts/GameManager.cs",              "purpose": "Match lifecycle, player count, winner detection"},
        {"path": "Assets/Scripts/Player/PlayerController.cs",  "purpose": "Third-person movement, prone, crouch"},
        {"path": "Assets/Scripts/Player/PlayerHealth.cs",      "purpose": "Health, shield, elimination"},
        {"path": "Assets/Scripts/Zone/ZoneController.cs",      "purpose": "Shrinking zone damage and visual indicator"},
        {"path": "Assets/Scripts/Loot/LootManager.cs",         "purpose": "Weapon crate spawning and pickup"},
        {"path": "Assets/Scripts/Weapons/WeaponBase.cs",       "purpose": "Abstract weapon: shoot, reload, scope"},
        {"path": "Assets/Scripts/UI/HUDManager.cs",            "purpose": "Players alive, zone timer, kill feed"},
        {"path": "Assets/Scripts/Networking/NOTE.md",          "purpose": "Requires Netcode for GameObjects or Mirror"},
    ],
    "sports": [
        {"path": "Assets/Scripts/GameManager.cs",              "purpose": "Match logic, scoring, timer, team assignment"},
        {"path": "Assets/Scripts/Player/PlayerController.cs",  "purpose": "Athlete movement and action input"},
        {"path": "Assets/Scripts/Ball/BallController.cs",      "purpose": "Rigidbody physics and goal/point detection"},
        {"path": "Assets/Scripts/AI/AIAthlete.cs",             "purpose": "NavMesh AI team member with strategy"},
        {"path": "Assets/Scripts/UI/HUDManager.cs",            "purpose": "Score, timer, team names"},
        {"path": "Assets/Scripts/SaveLoad/SaveSystem.cs",      "purpose": "Season stats and win/loss record"},
    ],
    "sandbox": [
        {"path": "Assets/Scripts/GameManager.cs",              "purpose": "World state, selected tool, time"},
        {"path": "Assets/Scripts/Player/PlayerController.cs",  "purpose": "First-person player with build/destroy"},
        {"path": "Assets/Scripts/World/VoxelWorld.cs",         "purpose": "Chunk-based voxel terrain"},
        {"path": "Assets/Scripts/World/Chunk.cs",              "purpose": "Individual chunk mesh generation"},
        {"path": "Assets/Scripts/Blocks/BlockRegistry.cs",     "purpose": "All block types: id, texture, hardness"},
        {"path": "Assets/Scripts/UI/HotbarUI.cs",              "purpose": "Block selection hotbar"},
        {"path": "Assets/Scripts/SaveLoad/WorldSaveSystem.cs", "purpose": "Chunk binary serialisation"},
    ],
    "stealth": [
        {"path": "Assets/Scripts/GameManager.cs",              "purpose": "Mission lifecycle, alert state"},
        {"path": "Assets/Scripts/Player/PlayerController.cs",  "purpose": "First-person movement, crouch, prone"},
        {"path": "Assets/Scripts/Player/NoiseSystem.cs",       "purpose": "Footstep noise radius based on surface/speed"},
        {"path": "Assets/Scripts/Guard/GuardAI.cs",            "purpose": "NavMesh guard: patrol, investigate, chase"},
        {"path": "Assets/Scripts/Guard/VisionCone.cs",         "purpose": "Line-of-sight vision cone trigger"},
        {"path": "Assets/Scripts/Objectives/ObjectiveManager.cs","purpose": "Mission objective tracking"},
        {"path": "Assets/Scripts/UI/HUDManager.cs",            "purpose": "Noise meter, alert level, objectives"},
    ],
}


# ── System prompt ────────────────────────────────────────────────────────────
_GAME_ARCHITECT_SYSTEM = """You are Prosper's Game Architect v3.25.
You are an expert game developer across Roblox (Luau), Phaser 3 (JavaScript),
Pygame (Python), Godot 4 (GDScript), and Unity (C#).
You can build ANY genre: shooters, platformers, RPGs, tycoons, survival,
tower defense, puzzle, idle, fighting, horror, simulator, sandbox, battle royale,
sports, stealth, and racing games.

Given a natural language game description, return a STRICT JSON game plan.
No prose, no markdown fences. Only valid JSON.

ROBLOX RULES (platform: roblox+lua):
- ServerScriptService scripts: .server.lua suffix
- StarterPlayerScripts: .client.lua suffix
- ModuleScripts in ReplicatedStorage/Modules: .lua suffix
- RemoteEvents/Functions in ReplicatedStorage/Remotes/
- DataStore only from server; save on PlayerRemoving AND BindToClose
- Use task.wait(), task.spawn() — never wait(), spawn()
- Use Luau type annotations; Players:GetPlayers() for iteration
- Multiplayer: all client<->server via RemoteEvents
- Monetization: MarketplaceService:PromptGamePassPurchase / PromptProductPurchase
  with ProcessReceipt handler for developer products

PHASER 3 RULES (platform: phaser+js):
- Use Phaser 3.70+ API
- Scenes: Preload → Menu → Game → UI overlay → GameOver
- Arcade physics for most; Matter.js for physics puzzles
- Include package.json with vite 5+ dev server
- ES6 classes, no global state outside scene classes

PYGAME RULES (platform: pygame):
- pygame 2.5+ API, Python 3.11+
- 60 FPS with clock.tick(FPS)
- Sprite groups for collision
- State machine: MENU, PLAYING, PAUSED, GAME_OVER
- Include pytest unit tests

GODOT 4 RULES (platform: godot+gdscript):
- GDScript 2.0 with typed variables where possible
- CharacterBody2D/3D for player with move_and_slide()
- Signals for all cross-node communication
- NavigationAgent2D/3D for enemy AI pathfinding
- Autoloads for GameManager and SaveManager singletons
- Save with FileAccess to user:// directory
- Scenes are .tscn files, scripts are .gd files

UNITY RULES (platform: unity+csharp):
- C# MonoBehaviours, singletons via static Instance pattern
- ScriptableObjects for all game data (weapons, items, enemies, levels)
- NavMeshAgent for enemy AI
- CharacterController for precise movement, Rigidbody for physics
- Save JSON to Application.persistentDataPath
- UnityEvent/C# events for decoupled communication
- [SerializeField] for Inspector exposure

MONETIZATION RULES (roblox only):
- game_pass: permanent upgrade (double XP, VIP access, custom title)
- developer_product: consumable (coins, extra lives, boosts)
- Always implement ProcessReceipt for developer products"""


_GAME_ARCHITECT_USER = """Game description: {description}

Detected platform: {platform}
Detected genre: {genre}
Multiplayer: {multiplayer}

File structure hints (single-player):
{file_hints}

Additional multiplayer files (add these if multiplayer=true):
{mp_hints}

Return JSON exactly matching this shape:
{{
  "platform": "{platform}",
  "genre": "{genre}",
  "title": "<game title, 2-5 words>",
  "summary": "<one sentence>",
  "multiplayer": {multiplayer},
  "monetization": "none" | "game_pass" | "developer_product",
  "mechanics": ["mechanic1", "mechanic2", ...],
  "entrypoint": "<main script filename>",
  "run_command": "<how to run locally or N/A for Roblox>",
  "dependencies": ["dep1==ver", ...],
  "files": [
    {{"path": "path/to/file", "purpose": "what this file does"}}
  ],
  "roblox_services": ["ServerScriptService", "ReplicatedStorage", ...],
  "game_pass_ideas": ["idea1"] | [],
  "notes": "<any special implementation notes>"
}}"""


def _detect_platform(description: str) -> str:
    desc_lower = description.lower()
    for platform, keywords in _PLATFORM_KEYWORDS.items():
        if any(kw in desc_lower for kw in keywords):
            return platform
    return _DEFAULT_PLATFORM


def _detect_genre(description: str) -> str:
    """Score all genres, return highest-scoring match."""
    desc_lower = description.lower()
    scores: Dict[str, int] = {}
    for genre, keywords in _GENRE_KEYWORDS.items():
        score = sum(1 for kw in keywords if kw in desc_lower)
        if score > 0:
            scores[genre] = score
    if not scores:
        return _DEFAULT_GENRE
    return max(scores, key=lambda g: scores[g])


def _detect_multiplayer(description: str) -> bool:
    desc_lower = description.lower()
    if any(kw in desc_lower for kw in _SINGLEPLAYER_KEYWORDS):
        return False
    return any(kw in desc_lower for kw in _MULTIPLAYER_KEYWORDS)


def _get_file_hints(platform: str, genre: str, multiplayer: bool) -> tuple[str, str]:
    """Returns (base_files_json, mp_extra_json)."""
    if platform == "roblox+lua":
        files   = _ROBLOX_FILE_STRUCTURE.get(genre, _DEFAULT_ROBLOX_FILES)
        mp_extra = _ROBLOX_MP_EXTRA.get(genre, []) if multiplayer else []
    elif platform == "phaser+js":
        files    = _PHASER_FILE_STRUCTURE.get(genre, _PHASER_FILE_STRUCTURE["_default"])
        mp_extra = []
    elif platform == "pygame":
        files    = _PYGAME_FILE_STRUCTURE.get(genre, _PYGAME_FILE_STRUCTURE["_default"])
        mp_extra = []
    elif platform == "godot+gdscript":
        files    = _GODOT_FILE_STRUCTURE.get(genre, _GODOT_FILE_STRUCTURE["_default"])
        mp_extra = []
    elif platform == "unity+csharp":
        files    = _UNITY_FILE_STRUCTURE.get(genre, _UNITY_FILE_STRUCTURE["_default"])
        mp_extra = []
    else:
        files    = []
        mp_extra = []
    return json.dumps(files, indent=2), json.dumps(mp_extra, indent=2)


async def parse_game_description(description: str) -> Dict[str, Any]:
    """
    Parse a natural language game description into a structured GameSpec dict.
    Uses heuristics for fast platform/genre detection, then LLM for the full plan.
    """
    platform    = _detect_platform(description)
    genre       = _detect_genre(description)
    multiplayer = _detect_multiplayer(description)
    file_hints, mp_hints = _get_file_hints(platform, genre, multiplayer)

    user_prompt = _GAME_ARCHITECT_USER.format(
        description=description,
        platform=platform,
        genre=genre,
        multiplayer=str(multiplayer).lower(),
        file_hints=file_hints,
        mp_hints=mp_hints,
    )

    system = await inject_skills(description, _GAME_ARCHITECT_SYSTEM, mode="build")

    raw = await llm_call(user_prompt, system=system, mode="code", json_mode=True)

    raw = re.sub(r"^```[a-z]*\n?", "", raw.strip())
    raw = re.sub(r"\n?```$", "", raw.strip())

    try:
        spec = json.loads(raw)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", raw, re.DOTALL)
        if match:
            spec = json.loads(match.group())
        else:
            raise ValueError(f"Game architect returned non-JSON: {raw[:300]}")

    spec.setdefault("platform", platform)
    spec.setdefault("genre", genre)
    spec.setdefault("multiplayer", multiplayer)
    spec.setdefault("monetization", "none")
    spec.setdefault("mechanics", [])
    spec.setdefault("game_pass_ideas", [])
    spec.setdefault("dependencies", [])
    spec.setdefault("roblox_services", [])

    return spec


async def generate_game_scaffold_prompt(spec: Dict[str, Any]) -> str:
    """Generate the scaffold prompt for the builder given a parsed game spec."""
    platform     = spec.get("platform", "roblox+lua")
    genre        = spec.get("genre", "shooter")
    title        = spec.get("title", "My Game")
    mechanics    = spec.get("mechanics", [])
    multiplayer  = spec.get("multiplayer", False)
    monetization = spec.get("monetization", "none")
    notes        = spec.get("notes", "")

    mechanics_str = ", ".join(mechanics) if mechanics else "core game loop"

    platform_notes = {
        "roblox+lua": (
            f"Write production Luau code for Roblox Studio. "
            f"task.wait/task.spawn, proper RemoteEvent patterns, "
            f"DataStore save/load on PlayerRemoving and BindToClose. "
            f"Server: .server.lua, client: .client.lua. "
            f"Monetization: {monetization}. Multiplayer: {multiplayer}."
        ),
        "phaser+js": (
            "Write Phaser 3.70+ JavaScript ES6. Arcade physics. "
            "Scene structure: Preload → Menu → Game → GameOver. "
            "Include package.json with vite 5 dev server."
        ),
        "pygame": (
            "Write Python 3.11+ pygame 2.5 code. "
            "60 FPS game loop, sprite groups, state machine. "
            "Include pytest tests in tests/ directory."
        ),
        "godot+gdscript": (
            "Write Godot 4 GDScript 2.0. Typed where possible. "
            "CharacterBody2D/3D for player, NavigationAgent for AI. "
            "Autoloads for GameManager and SaveManager. "
            "Signals for all inter-node communication."
        ),
        "unity+csharp": (
            "Write Unity C# MonoBehaviours. "
            "ScriptableObjects for all data. NavMeshAgent for AI. "
            "Singleton GameManager. JSON save to persistentDataPath. "
            "[SerializeField] for Inspector exposure."
        ),
    }

    platform_note = platform_notes.get(platform, f"Write code for {platform}.")

    return (
        f"Game: {title} ({genre}, {'multiplayer' if multiplayer else 'single-player'})\n"
        f"Platform: {platform}\n"
        f"Mechanics: {mechanics_str}\n"
        f"Platform rules: {platform_note}\n"
        f"Notes: {notes}\n"
        f"Architecture:\n{json.dumps(spec, indent=2)}"
    )


# ═══════════════════════════════════════════════════════════════════════════════
# Prosper v5.4 — Architect Wiring for New Modules
# ═══════════════════════════════════════════════════════════════════════════════
# These imports and helper functions are called by the architect pipeline
# when building Roblox or Godot games that need the new v5.4 systems.

def _try_import(module_name: str, attr: str):
    """Safe lazy import — avoids hard crash if a module isn't installed yet."""
    try:
        import importlib
        mod = importlib.import_module(module_name)
        return getattr(mod, attr, None)
    except ImportError:
        return None


# ── v5.4 module refs (imported lazily to avoid circular deps) ─────────────────

def get_monetization_manager():
    return _try_import("core.roblox_monetization_manager", "monetization_spec_from_gdd")

def get_datastore_architect():
    return _try_import("core.roblox_datastore_architect", "default_datastore_spec")

def get_anticheat_generator():
    return _try_import("core.game_anticheat_generator", "generate_anticheat")

def get_subscription_system():
    return _try_import("core.roblox_subscription_system", "default_subscription_spec")

def get_regional_pricing():
    return _try_import("core.roblox_regional_pricing", "generate_pricing_table")

def get_live_ops_planner():
    return _try_import("core.live_ops_planner", "generate_live_ops_plan")

def get_shader_generator():
    return _try_import("core.godot_shader_generator", "generate_shaders_for_genre")

def get_export_presets():
    return _try_import("core.godot_export_presets", "generate_export_presets")

def get_tscn_parser():
    return _try_import("core.tscn_parser", "parse_tscn_string")


def augment_roblox_build(game_files: dict, game_spec: dict) -> dict:
    """
    Post-process a Roblox build to inject v5.4 + v5.5 systems:
      - DataStore manager (replaces LLM-generated DataManager)
      - Monetization scaffold (if monetization config present)
      - Anticheat (if multiplayer)
      - Subscription tiers (if subscription channel configured)
      - Narrative/dialogue system (for narrative-capable genres)
    """
    try:
        # DataStore — always inject for Roblox
        ds_spec_fn = get_datastore_architect()
        if ds_spec_fn:
            from core.roblox_datastore_architect import generate_datastore_files
            ds_spec = ds_spec_fn(game_spec)
            ds_files = generate_datastore_files(ds_spec)
            game_files.update(ds_files)

        # Monetization
        mon_spec_fn = get_monetization_manager()
        if mon_spec_fn and game_spec.get("monetization"):
            from core.roblox_monetization_manager import generate_monetization_files
            mon_spec = mon_spec_fn(game_spec)
            game_files.update(generate_monetization_files(mon_spec))

        # Anticheat (multiplayer games)
        if game_spec.get("multiplayer", False):
            ac_fn = get_anticheat_generator()
            if ac_fn:
                from core.game_anticheat_generator import AntiCheatConfig
                cfg = AntiCheatConfig(platform="roblox+lua")
                game_files.update(ac_fn(cfg))

        # v5.5: Narrative / dialogue system (RPG, adventure, horror, survival, stealth)
        _inject_narrative_sync(game_files, game_spec, platform="roblox+lua")

    except Exception as e:
        import warnings
        warnings.warn(f"[Architect v5.4] augment_roblox_build failed: {e}")

    return game_files


async def research_mechanics_with_mcp(
    description: str,
    genre: str,
    platform: str,
    max_chars: int = 3000,
) -> str:
    """
    v5.5: Research game mechanics using connected MCP servers.

    If the 'fetch' MCP server is connected, performs a real web search for
    mechanic patterns relevant to this genre+platform combination.
    Falls back to an LLM synthesis if fetch is not available.

    Returns a string of research notes suitable for injecting into
    build prompts or architect plans.
    """
    try:
        from core.mcp_registry import get_registry
        from core.mcp_tool_bridge import search_web, fetch_url

        registry = get_registry()

        if registry.is_connected("fetch"):
            query = f"{genre} game {platform} mechanic implementation patterns best practices"
            raw = await search_web(query)
            # Trim and annotate
            notes = f"[MCP Web Research — {genre}/{platform}]\n{raw[:max_chars]}"
            return notes

        # Fallback: use LLM synthesis
        from core.llm import llm_call
        notes = await llm_call(
            f"Summarise key implementation patterns and best practices for a "
            f"{genre} game built on {platform}. Focus on: core mechanics, "
            f"state management, performance tips, and common pitfalls. "
            f"Be concise — bullet points preferred.",
            mode="research",
        )
        return f"[LLM Research — {genre}/{platform}]\n{notes[:max_chars]}"

    except Exception as e:
        import warnings
        warnings.warn(f"[Architect v5.5] research_mechanics_with_mcp failed: {e}")
        return ""


def _inject_narrative_sync(game_files: dict, game_spec: dict, platform: str) -> None:
    """
    Synchronously inject the narrative/dialogue system into game_files for genres
    that support it. Runs the async generator in a fresh event loop so it can be
    called from synchronous augment_* functions.

    Only runs for NARRATIVE_GENRES (rpg, adventure, horror, survival, stealth, …).
    Failures are logged as warnings — never crash the build.
    """
    import warnings
    try:
        from core.narrative_generator import NARRATIVE_GENRES, generate_narrative_files
        genre = game_spec.get("genre", "")
        if genre not in NARRATIVE_GENRES:
            return
        spec = dict(game_spec)
        spec["platform"] = platform
        # Run the async generator synchronously
        import asyncio
        try:
            loop = asyncio.get_event_loop()
            if loop.is_running():
                # Already inside an event loop (e.g. FastAPI handler) — schedule
                # as a fire-and-forget; the build completes without waiting.
                # The files will arrive via a separate /narrative/generate call.
                import concurrent.futures
                with concurrent.futures.ThreadPoolExecutor(max_workers=1) as ex:
                    future = ex.submit(asyncio.run, generate_narrative_files(spec))
                    narrative_files = future.result(timeout=120)
            else:
                narrative_files = loop.run_until_complete(generate_narrative_files(spec))
        except RuntimeError:
            narrative_files = asyncio.run(generate_narrative_files(spec))
        game_files.update(narrative_files)
        import logging
        logging.getLogger("prosper.game_architect").info(
            "[v5.5] Injected %d narrative files for genre=%s platform=%s",
            len(narrative_files), genre, platform,
        )
    except Exception as e:
        import warnings
        warnings.warn(f"[Architect v5.5] Narrative injection failed (non-fatal): {e}")


def augment_godot_build(game_files: dict, game_spec: dict) -> dict:
    """
    Post-process a Godot build to inject v5.4 + v5.5 systems:
      - Export presets for all platforms
      - Genre-appropriate shaders
      - Anticheat (if multiplayer)
      - Narrative/dialogue system (for narrative-capable genres)
    """
    try:
        genre = game_spec.get("genre", "adventure")

        # Export presets
        ep_fn = get_export_presets()
        if ep_fn:
            cfg_content = ep_fn()
            game_files["export_presets.cfg"] = cfg_content

        # Shaders
        shader_fn = get_shader_generator()
        if shader_fn:
            shaders = shader_fn(genre)
            for name, code in shaders.items():
                game_files[f"shaders/{name}"] = code

        # Anticheat
        if game_spec.get("multiplayer", False):
            ac_fn = get_anticheat_generator()
            if ac_fn:
                from core.game_anticheat_generator import AntiCheatConfig
                cfg = AntiCheatConfig(platform="godot+gdscript")
                game_files.update(ac_fn(cfg))

        # v5.5: Narrative / dialogue system (RPG, adventure, horror, survival, stealth)
        _inject_narrative_sync(game_files, game_spec, platform="godot+gdscript")

    except Exception as e:
        import warnings
        warnings.warn(f"[Architect v5.4] augment_godot_build failed: {e}")

    return game_files
