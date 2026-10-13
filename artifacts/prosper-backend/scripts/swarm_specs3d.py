#!/usr/bin/env python3
"""Generate N three.js 3D build specs for the swarm: varied genres, themes and mechanics, each naming its HUD, menus and end screens.

  python scripts/swarm_specs3d.py [--count 50] [--seed 11] [--out swarm/specs/batch3-3d.json]

Deterministic for a given seed. Not the benchmark briefs: those are fixed elsewhere and must stay out of training data.
"""
from __future__ import annotations

import argparse
import json
import random
from pathlib import Path

END = "a title screen, a short how-to-play screen, a HUD, and game-over and victory screens with restart"
FAMILIES = {
    "third_person_stealth": ("stealth", [
        "third-person stealth at night in {t}: guards patrol with vision cones, collect {n} keys to open the exit, a detection meter fills when seen, three lives",
        "sneak through {t} avoiding searchlights and camera sweeps, hide in shadows to lower the detection meter, steal {n} items and reach the extraction point"]),
    "arena_action": ("arena", [
        "third-person arena fight in {t}: waves of enemies come from the edges, melee and ranged attacks, pickups for health, a boss every fifth wave, a score",
        "a top-down-camera brawler in {t} where the player dodges, attacks and uses {n} special abilities on cooldown against growing waves"]),
    "racing": ("racing", [
        "a three-lap time-trial race through {t} with banked curves, boost pads, a lap counter, a ghost of the best lap and a results screen",
        "an arcade race against {n} AI cars around {t}: drift to charge a boost, collect item boxes, position shown on the HUD"]),
    "platformer_3d": ("platformer", [
        "a 3D platformer through {t}: jump between floating platforms, moving and collapsing tiles, collect {n} stars, checkpoints, a timer and three lives",
        "climb a tower in {t} with wall-jumps and double jumps, hazards that reset progress to checkpoints, collect {n} gems"]),
    "space_flight": ("space", [
        "fly a ship between {n} stations in {t}: thrust and rotate in 3D, dock to trade goods, fuel is limited, earn credits to win",
        "a space shooter in {t} where the ship strafes and fires at waves of enemies, shield and hull bars, power-ups, a boss at the end"]),
    "tower_defense_3d": ("tower_defense", [
        "a 3D tower-defense in {t}: place and upgrade {n} kinds of towers along a winding path, waves of enemies, coins from kills, lives that drop when enemies leak",
        "defend a base in {t} by building turrets on a grid, enemies take a fixed path, three waves of rising difficulty and a final wave"]),
    "survival": ("survival", [
        "survive {n} nights in {t}: gather resources by day, build a shelter, defend against creatures at night, hunger and health bars",
        "a third-person survival game in {t}: scavenge supplies, craft {n} tools, avoid or fight enemies, reach the rescue point before the timer ends"]),
    "exploration_puzzle": ("puzzle", [
        "explore {t} in third person solving {n} environmental puzzles: push crates onto plates, flip switches, open doors, a hint button, a move counter",
        "a first-person walk through {t} where the player finds {n} keys by solving light-and-mirror puzzles; no combat, calm music"]),
}
THEMES = ["a harbour at night", "a desert canyon", "an orbital station", "a neon city", "a snowy mountain pass", "a jungle ruin", "a haunted mansion", "a pirate cove",
          "a factory floor", "a volcanic island", "an underwater base", "a medieval castle", "a toy room", "a rooftop skyline", "a moonlit forest", "a crystal cave"]
TWISTS = ["", "", "a day and night cycle", "a combo multiplier", "a daily seed with the same layout for everyone", "three achievements shown as toasts",
          "keyboard and gamepad controls", "a pause menu with volume sliders", "a minimap in the corner of the HUD"]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--count", type=int, default=50)
    ap.add_argument("--seed", type=int, default=11)
    ap.add_argument("--out", default="swarm/specs/batch3-3d.json")
    a = ap.parse_args()
    rng = random.Random(a.seed)
    fams = sorted(FAMILIES)
    out = []
    for i in range(a.count):
        fam = fams[i % len(fams)]
        genre, mechs = FAMILIES[fam]
        theme = rng.choice(THEMES)
        mech = rng.choice(mechs).format(t=theme, n=rng.choice([3, 4, 5, 6]))
        tw = rng.choice(TWISTS)
        size = rng.choice(["small", "medium", "medium", "large"])
        desc = f"Build a three.js 3D game: {mech}. Include {tw + ', ' if tw else ''}{END}."
        out.append({"title": f"Swarm3D {i:03d} {theme.split(' ', 1)[1].title()} {genre.title()}", "description": desc, "platform": "threejs", "genre": genre,
                    "_family": fam, "_size": size})
    Path(a.out).write_text(json.dumps(out, indent=1))
    print(len(out), "specs ->", a.out)


if __name__ == "__main__":
    main()
