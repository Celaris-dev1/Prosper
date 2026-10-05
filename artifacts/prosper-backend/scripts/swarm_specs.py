#!/usr/bin/env python3
"""Generate N Phaser 2D build specs for the swarm benchmark: every 2D core-loop family, varied mechanics, themes and sizes.

  python scripts/swarm_specs.py [--count 200] [--seed 7] [--out /workspace/swarm/specs.json]

Deterministic for a given seed. Each spec is {title, description, platform: "phaser", genre}; descriptions say what to build and name the HUD,
start menu and game-over screen the way the hand-written bench specs do, so differences in outcome come from the pipeline, not the prompt style.
"""
from __future__ import annotations

import argparse
import json
import random
from pathlib import Path

SIZES = [("small", 0.55), ("medium", 0.35), ("large", 0.10)]
TWISTS = ["", "", "a combo multiplier that resets when the player is hit or idle", "a day and night cycle that changes the rules", "limited lives that can be regained by collecting hearts",
          "random events that change the level every thirty seconds", "unlockable skins chosen on the start menu", "a daily-seed mode with the same layout for everyone",
          "three achievements shown as toasts", "a short tutorial overlay on first play", "a hard mode unlocked by winning once", "a power-up that slows time",
          "a shop between rounds where earned coins buy upgrades", "mouse, keyboard and touch controls all working", "a two-player hot-seat mode", "a boss encounter at the end",
          "obstacles that move in patterns", "a limited-time bonus round", "a streak counter shown on the HUD", "weather effects that affect gameplay"]
END = "a score or progress display, a start menu and a game-over screen with restart"

# family -> (genre labels, weight, [(game, mechanic sentence)], [themes])
FAMILIES = {
    "grid_puzzle": (["puzzle", "match3"], 22, [
        ("match-3", "an 8x8 board of coloured {t}, swap two adjacent ones to line up three or more, matches clear and new ones fall in, chains score extra, a move limit"),
        ("sokoban", "push {t} onto target tiles in a walled grid room, no pulling, an undo key, a move counter, five hand-made levels of rising difficulty"),
        ("falling blocks", "{t}-shaped pieces fall into a ten-wide well, rotate and move them, full rows clear, speed rises with level"),
        ("2048-style merge", "slide a 4x4 grid of {t} tiles, equal tiles merge and double, a new tile appears after each move, win at 2048, lose when stuck"),
        ("minesweeper", "a 9x9 field of hidden {t}, reveal tiles, numbers show neighbouring hazards, flag suspected ones, a timer, three difficulties"),
        ("sliding puzzle", "reassemble a scrambled 4x4 picture of {t} by sliding tiles into the gap, a move counter, a shuffle button, a best-score record"),
        ("memory pairs", "flip pairs of {t} cards on a 4x4 board to find matches, a move counter and timer, three board sizes"),
        ("bubble shooter", "aim and fire coloured {t} bubbles up a field, groups of three or more pop, floating groups fall, the ceiling lowers as shots pass"),
    ], ["gems", "candies", "fruit", "runes", "crystals", "tiles", "animals", "potions"]),
    "side_view": (["platformer", "runner"], 26, [
        ("endless runner", "a {t} runs automatically, tap to jump and hold for a higher jump, obstacles and gaps scroll in faster over time, distance is the score"),
        ("platformer", "a {t} hero runs and jumps across platforms, collects coins, avoids spikes and patrolling enemies, three short levels with an exit door"),
        ("flappy-style", "a {t} flaps upward on each press and falls otherwise, pass through gaps in scrolling pipes, score per gap, best score kept"),
        ("jetpack runner", "hold to fly a {t} up, release to fall, dodge lasers and collect coins in a side-scrolling corridor"),
        ("wall-jump climber", "a {t} jumps between two walls climbing a tall shaft, hazards fall from above, height is the score"),
        ("vertical jumper", "a {t} bounces upward from platform to platform, moving and breaking platforms, springs, the screen scrolls up, falling off ends the run"),
        ("auto-battler runner", "a {t} runs through a lane of enemies, tap to attack in time, collect power-ups, boss every 500 metres"),
    ], ["ninja", "robot", "fox", "astronaut", "knight", "frog", "penguin", "dragon"]),
    "top_down_action": (["shooter", "breakout", "survivors", "twinstick"], 34, [
        ("space shooter", "a {t} ship moves along the bottom and fires at descending waves of enemies, power-ups drop, a boss every fifth wave, lives and a score"),
        ("twin-stick arena", "move with WASD and aim with the mouse, a {t} hero fights enemies that spawn from the arena edges in growing waves, health and pickups"),
        ("survivors-style", "the {t} hero auto-attacks nearby enemies while the player moves, experience gems level up the hero and offer a choice of three upgrades, waves get denser"),
        ("breakout", "a paddle and ball break {t}-themed bricks over three levels, tougher bricks later, power-ups fall from broken bricks, lives and score"),
        ("asteroids-style", "a {t} ship rotates and thrusts in open space, shoots drifting rocks that split into smaller ones, screen wrap, lives and score"),
        ("bullet hell", "a tiny {t} hitbox dodges patterned bullet waves while auto-firing, a boss with three attack phases, graze scoring"),
        ("tank battle", "a {t} tank drives and shoots in a walled maze, destructible walls, enemy tanks hunt the player, five waves"),
        ("zombie shooter", "a {t} survivor shoots hordes of zombies from a top-down view, ammo and reload, health pickups, wave counter"),
    ], ["neon", "pixel", "retro", "alien", "pirate", "desert", "arctic", "cyber"]),
    "wave_defense": (["tower_defense"], 16, [
        ("tower defense", "enemies walk a winding path, the player builds {t} towers on marked spots, kill rewards fund upgrades, ten waves, a base health bar"),
        ("lane defense", "defend a house from {t} attackers coming down five lanes, place defenders using sun-style currency, defenders have cooldowns, eight waves"),
        ("base defense", "a central base shoots automatically, the player spends coins on {t} upgrades between waves of attackers from all sides"),
        ("missile command", "protect six cities from falling {t} by clicking to launch counter-missiles that explode in a blast radius, ammo limited per wave"),
    ], ["medieval", "sci-fi", "garden", "ocean", "undead", "robot", "candy"]),
    "top_down_adventure": (["rpg", "adventure", "roguelike"], 18, [
        ("dungeon crawler", "explore a procedurally linked set of {t} rooms, fight enemies in real time, find keys for locked doors, a boss room, health and a minimap"),
        ("roguelite", "clear {t} rooms one after another, pick one of three upgrades after each, permanent death, a run summary on game over"),
        ("zelda-like", "a small {t} overworld with three dungeons, a sword, a bow, hearts, keys and a final boss"),
        ("stealth", "sneak a {t} thief past patrolling guards with vision cones, steal three items and reach the exit, getting caught restarts the room, five rooms"),
        ("monster catching", "walk through {t} grass to meet wild creatures, a simple turn-based battle, throw a capture ball, a party of three, a creature log"),
    ], ["cave", "forest", "castle", "ruins", "ice", "volcano", "space station"]),
    "physics_toy": (["physics"], 14, [
        ("slingshot", "drag back and release to launch a {t} at a structure of blocks and targets, three shots per level, five levels"),
        ("mini golf", "drag to aim and set power, a {t}-themed course of nine holes with walls, sand and water, a stroke count per hole"),
        ("pinball", "a {t}-themed pinball table with two flippers, bumpers, a launch lane, three balls and a score"),
        ("plinko", "drop {t} chips from the top onto pegs into scoring slots, upgrades between rounds, a money counter"),
        ("rope cutter", "cut ropes in the right order to drop a {t} into a goal, stars to collect, ten levels with bubbles and spikes"),
    ], ["birds", "pumpkins", "balls", "candy", "stones", "coins"]),
    "turn_based": (["card_game", "strategy", "board"], 18, [
        ("card duel", "a deck of {t} cards, play cards using energy each turn to damage the opponent, an AI opponent, a three-fight run"),
        ("tic-tac-toe plus", "a 5x5 {t} tic-tac-toe where four in a row wins, played against an AI with three difficulty levels"),
        ("tactics grid", "move {t} units on an 8x8 grid, attack adjacent enemies, terrain gives cover, three battles, turn-based against an AI"),
        ("blackjack", "a {t}-themed blackjack table with betting chips, hit, stand and double, a bankroll and a rebuy when broke"),
        ("checkers", "checkers with {t} pieces on an 8x8 board, forced captures, kings, an AI opponent"),
        ("dice game", "a push-your-luck dice game with {t} dice: roll, bank points or keep rolling, first to 2000 wins against an AI"),
    ], ["fantasy", "pirate", "space", "animal", "candy", "classic"]),
    "management": (["tycoon", "idle", "simulator"], 16, [
        ("clicker", "click to earn {t}, spend them on automatic producers and upgrades that scale in cost, offline-style progress ticking, prestige reset"),
        ("lemonade stand", "run a {t} stand for thirty days: set the price, buy stock, weather changes demand, end-of-day report, a profit target"),
        ("farm sim", "a {t} farm plot grid: plant, water and harvest crops on timers, sell at a market with moving prices, buy more plots"),
        ("restaurant", "serve {t} customers: take orders, cook, deliver before patience runs out, upgrade the kitchen between days"),
        ("space colony", "manage a {t} colony with power, food and oxygen meters, build modules, colonists arrive in waves, survive thirty days"),
    ], ["cookie", "coffee", "pizza", "robot", "pet", "garden", "mining"]),
    "racing": (["racing"], 10, [
        ("top-down racer", "a {t} car races laps on a top-down track against three AI cars, steering and throttle, checkpoints, lap timer and position"),
        ("endless driver", "a {t} car on a multi-lane road dodges traffic that speeds up, collect fuel, distance is the score"),
        ("drift time trial", "drift a {t} car round a closed circuit against the clock, a ghost of the best lap, three tracks"),
    ], ["rally", "formula", "kart", "truck", "bike", "boat"]),
    "narrative_ui": (["visual_novel", "quiz"], 12, [
        ("visual novel", "a short {t} story told in scenes with portraits, three choices that change the ending, a choice log, four endings"),
        ("quiz", "a twenty-question {t} trivia game with four answers each, a timer per question, a streak bonus, a results screen with a rank"),
        ("text adventure", "a {t} text adventure with clickable verbs and rooms, an inventory, three puzzles and a win ending"),
        ("typing game", "type falling {t} words before they reach the ground, speed and words per minute shown, lives, rising difficulty"),
    ], ["mystery", "space", "history", "science", "fantasy", "movies", "cooking"]),
}


def build(count: int, seed: int, start: int = 1, avoid: frozenset = frozenset()) -> list[dict]:
    rnd = random.Random(seed)
    total_w = sum(v[1] for v in FAMILIES.values())
    quota = {f: max(1, round(count * v[1] / total_w)) for f, v in FAMILIES.items()}
    biggest = max(quota, key=quota.get)
    quota[biggest] += count - sum(quota.values())
    jobs = [f for f, n in quota.items() for _ in range(n)]
    rnd.shuffle(jobs)
    seen, out = set(), []
    for i, fam in enumerate(jobs, start):
        genres, _, games, themes = FAMILIES[fam]
        for _try in range(200):
            game, mech = rnd.choice(games)
            theme = rnd.choice(themes)
            twist = rnd.choice(TWISTS)
            if (game, theme, twist) not in seen:
                break
        seen.add((game, theme, twist))
        size = rnd.choices([s for s, _ in SIZES], [w for _, w in SIZES])[0]
        genre = rnd.choice(genres)
        extra = {"small": "", "medium": " Include sound effects, a pause key and three difficulty levels.",
                 "large": " Include sound effects, a pause key, three difficulty levels, a settings screen, progression across levels and a persistent best-score record."}[size]
        desc = f"A {size} {theme} {game} game: {mech.format(t=theme)}" + (f", with {twist}" if twist else "") + f"; {END}.{extra}"
        if desc in avoid:
            continue
        out.append({"title": f"Swarm {i:03d} {theme.title()} {game.title()}", "description": desc, "platform": "phaser", "genre": genre, "_family": fam, "_size": size})
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--count", type=int, default=200)
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--avoid", nargs="*", default=[], help="spec files whose descriptions must not repeat")
    ap.add_argument("--start", type=int, default=1, help="first title number, so a second batch continues the numbering")
    ap.add_argument("--out", default="/workspace/swarm/specs.json")
    a = ap.parse_args()
    specs = build(a.count, a.seed, a.start, frozenset(s['description'] for p in a.avoid for s in json.loads(Path(p).read_text())))
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps(specs, indent=1))
    from collections import Counter
    print(len(specs), "specs", dict(Counter(s["_family"] for s in specs)), dict(Counter(s["_size"] for s in specs)))
