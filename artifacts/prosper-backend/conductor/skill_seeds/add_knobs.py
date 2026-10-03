"""Give an older Phaser seed customisation knobs: an asset_manifest/config.json, glue constants that the preloader overrides from it,
a menu title read from it, and the knob declarations in pack.json (so the pack validator proves every config key has a knob with the
same default). Idempotent. The seeds' structure (glue.ts constants, PreloaderScene.create, MainMenuScene title) is regular, which is
what makes a script safe here.

    python -m conductor.skill_seeds.add_knobs            # every seed in SPECS
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Dict, List

SEEDS = Path(__file__).resolve().parent
N = lambda name, key, lo, hi, doc, default=None, typ="int": {"const": name, "key": key, "min": lo, "max": hi, "doc": doc, "type": typ}

# seed dir -> menu title in the source, title knob doc, numeric knobs mapped onto glue.ts constants
SPECS: Dict[str, Dict[str, Any]] = {
    "phaser__shooter__small": {"title": "STAR LANCER", "numeric": [N("LIVES", "lives", 1, 9, "Lives at the start"), N("WAVES", "waves", 1, 5, "Waves to survive")]},
    "phaser__racing__small": {"title": "TURBO CIRCUIT", "numeric": [N("LAPS", "laps", 1, 9, "Laps per race"), N("AI_COUNT", "aiCount", 0, 3, "Opponent cars"), N("TRACKS", "tracks", 1, 3, "Tracks in a championship")]},
    "phaser__adventure__small": {"title": "DUNGEON DELVE", "numeric": [N("MAX_HEALTH", "maxHealth", 3, 20, "Hearts the hero starts with"), N("HP_PER_POTION", "potionHeal", 1, 10, "Health a potion restores")]},
    "phaser__physics__small": {"title": "CRATE TOPPLER", "numeric": [N("TOTAL_LEVELS", "levels", 1, 5, "Levels in the game"), N("IMPACT_THRESHOLD", "impactThreshold", 1, 10, "How hard a hit must be to break a crate (lower = fragile)", typ="float")]},
    "phaser__card_game__small": {"title": "BLADE & DECK", "numeric": [N("ENEMY_TURN_DELAY", "enemyTurnDelay", 200, 3000, "Milliseconds the enemy waits before acting")]},
    "phaser__tower_defense__small": {"title": "BASTION ROAD", "numeric": [N("MAX_WAVES", "waves", 1, 8, "Waves to survive"), N("STARTING_GOLD", "startGold", 50, 1000, "Gold at the start"), N("STARTING_LIVES", "lives", 1, 50, "Lives at the start")]},
    "phaser__platformer__medium": {"title": "CRYSTAL CAVERNS", "numeric": [N("START_LIVES", "lives", 1, 9, "Lives at the start of a run"), N("STOMP_POINTS", "stompPoints", 10, 500, "Points for stomping an enemy"), N("CRYSTAL_POINTS", "crystalPoints", 10, 500, "Points for a crystal")]},
    "phaser__platformer__small": {"title": "COIN RUNNER", "layout": "core_config", "numeric": [
        N("PLAYER.START_LIVES", "lives", 1, 9, "Lives at the start"), N("PLAYER.INVULNERABLE_MS", "hurtGraceMs", 500, 3000, "Milliseconds of protection after being hurt"),
        N("SCORE.COIN", "coinPoints", 1, 50, "Points for a coin"), N("SCORE.STOMP", "stompPoints", 10, 200, "Points for stomping an enemy")]},
    "phaser__puzzle__small": {"title": "GEM CASCADE", "numeric": [N("LEVELS", "levels", 1, 5, "Levels in the game")], "difficulty": True},
}
ACCENT_DEFAULT = None   # these seeds hard-code their colours; only gameplay numbers and the title are knobs


def _snake(k: str) -> str:
    return re.sub(r"(?<!^)(?=[A-Z])", "_", k).lower()


def apply_core(seed: str, spec: Dict[str, Any]) -> Dict[str, Any]:
    """The platformer small seed keeps its tuning in core_config/config.ts (PLAYER, SCORE) instead of glue.ts constants."""
    d = SEEDS / seed
    u = d / "units"
    cfg, pre, menu = u / "core_config/systems/core/config.ts", u / "asset_system/systems/assets/preloader_scene.ts", u / "integration_pass/scenes/main_menu_scene.ts"
    c = cfg.read_text(encoding="utf-8")
    defaults: Dict[str, Any] = {"title": spec["title"]}
    for k in spec["numeric"]:
        obj, leaf = k["const"].split(".")
        m = re.search(rf"export const {obj} = \{{.*?^\s+{leaf}: ([0-9.]+),", c, flags=re.S | re.M)
        if not m:
            raise ValueError(f"{seed}: {k['const']} not found in config.ts")
        k["default"] = int(m.group(1))
        defaults[k["key"]] = k["default"]
        c = re.sub(rf"(export const {obj} = \{{.*?\n\}}) as const;", r"\1;", c, count=1, flags=re.S)      # the object must be writable
    body = ["  const n = (v: any, lo: number, hi: number, d: number) => (typeof v === 'number' && isFinite(v) ? Math.min(hi, Math.max(lo, v)) : d);"]
    body += [f"  {k['const']} = Math.round(n(c.{k['key']}, {k['min']}, {k['max']}, {k['const']}));" for k in spec["numeric"]]
    fn = "\n/** Knobs from asset_manifest/config.json (called by the preloader before the first scene; see skill_seeds/add_knobs.py). */\nexport function applyKnobs(c: Record<string, any>): void {\n" + "\n".join(body) + "\n}\n"
    c = re.sub(r"\n/\*\* Knobs from asset_manifest.*?\n}\n", "", c, flags=re.S)
    cfg.write_text(c.rstrip("\n") + "\n" + fn, encoding="utf-8")
    t = pre.read_text(encoding="utf-8")
    if "applyKnobs" not in t:
        t = t.replace("import { GAME_WIDTH, GAME_HEIGHT, SCENE_KEYS }", "import { GAME_WIDTH, GAME_HEIGHT, SCENE_KEYS, applyKnobs }", 1)
        t = re.sub(r"(  preload\(\): void \{\n)", r"\1    this.load.json('config', 'asset_manifest/config.json');\n", t, count=1)
        t = re.sub(r"(  create\(\): void \{\n)", r"\1    applyKnobs(this.cache.json.get('config') || {});\n", t, count=1)
        assert "applyKnobs(this.cache" in t and "load.json('config'" in t and "applyKnobs }" in t, f"{seed}: preloader shape changed"
        pre.write_text(t, encoding="utf-8")
    m = menu.read_text(encoding="utf-8")
    lit = f"'{spec['title']}'"
    if "cache.json.get('config')" not in m:
        assert lit in m, f"{seed}: menu title literal not found"
        menu.write_text(m.replace(lit, f"((this.cache.json.get('config') || {{}}).title || {lit})", 1), encoding="utf-8")
    return defaults


def apply(seed: str, spec: Dict[str, Any]) -> Dict[str, Any]:
    d = SEEDS / seed
    ip = d / "units" / "integration_pass" / "integration_pass"
    if spec.get("layout") == "core_config":
        defaults = apply_core(seed, spec)
        return _finish(d, spec, defaults)
    glue, pre, menu = ip / "glue.ts", ip / "scenes" / "PreloaderScene.ts", ip / "scenes" / "MainMenuScene.ts"
    g = glue.read_text(encoding="utf-8")
    defaults: Dict[str, Any] = {"title": spec["title"]}
    for k in spec["numeric"]:
        m = re.search(rf"^(?:const|let) {k['const']} = ([0-9.]+);", g, flags=re.M)
        if not m:
            raise ValueError(f"{seed}: constant {k['const']} not found in glue.ts")
        k["default"] = float(m.group(1)) if k["type"] == "float" else int(m.group(1))
        defaults[k["key"]] = k["default"]
        g = re.sub(rf"^const {k['const']} = ", f"let {k['const']} = ", g, count=1, flags=re.M)
    if spec.get("difficulty"):
        defaults["difficulty"] = "normal"
    body = ["  const n = (v: any, lo: number, hi: number, d: number) => (typeof v === 'number' && isFinite(v) ? Math.min(hi, Math.max(lo, v)) : d);"]
    for k in spec["numeric"]:
        rnd = "" if k["type"] == "float" else "Math.round"
        body.append(f"  {k['const']} = {rnd}(n(c.{k['key']}, {k['min']}, {k['max']}, {k['const']}));")
    if spec.get("difficulty"):
        body += ["  const move = c.difficulty === 'easy' ? 4 : c.difficulty === 'hard' ? -3 : 0;   // easy: more moves, hard: fewer",
                 "  for (let i = 0; i < MOVE_LIMITS.length; i++) MOVE_LIMITS[i] = Math.max(5, MOVE_LIMITS[i] + move);"]
    fn = "\n/** Knobs from asset_manifest/config.json (called by the preloader before the first scene; see skill_seeds/add_knobs.py). */\nexport function applyKnobs(c: Record<string, any>): void {\n" + "\n".join(body) + "\n}\n"
    if "export function applyKnobs" in g:
        g = re.sub(r"\n/\*\* Knobs from asset_manifest.*?\n}\n", "", g, flags=re.S)
    glue.write_text(g.rstrip("\n") + "\n" + fn, encoding="utf-8")

    p = pre.read_text(encoding="utf-8")
    if "applyKnobs" not in p:
        p = p.replace("import Phaser from 'phaser';\n", "import Phaser from 'phaser';\nimport { applyKnobs } from '../glue';\n", 1)
        p = re.sub(r"(  preload\(\) \{\n)", r"\1    this.load.json('config', 'asset_manifest/config.json');\n", p, count=1)
        p = re.sub(r"(^[ \t]*create\(\) \{\n)", r"\1    applyKnobs(this.cache.json.get('config') || {});\n", p, count=1, flags=re.M)
        assert "applyKnobs(this.cache" in p and "load.json('config'" in p, f"{seed}: preloader shape changed"
        pre.write_text(p, encoding="utf-8")
    m = menu.read_text(encoding="utf-8")
    lit = f"'{spec['title']}'"
    if "cache.json.get('config')" not in m:
        assert lit in m, f"{seed}: menu title literal not found"
        m = m.replace(lit, f"((this.cache.json.get('config') || {{}}).title || {lit})", 1)
        menu.write_text(m, encoding="utf-8")

    return _finish(d, spec, defaults)


def _finish(d: Path, spec: Dict[str, Any], defaults: Dict[str, Any]) -> Dict[str, Any]:
    seed = d.name
    am = d / "units" / "asset_manifest"
    am.mkdir(parents=True, exist_ok=True)
    (am / "config.json").write_text(json.dumps(defaults, indent=2) + "\n", encoding="utf-8")

    knobs: List[Dict[str, Any]] = [{"name": "title", "key": "title", "type": "string", "default": spec["title"], "doc": "Title on the menu"}]
    if spec.get("difficulty"):
        knobs.append({"name": "difficulty", "key": "difficulty", "type": "choice", "default": "normal", "choices": ["easy", "normal", "hard"], "doc": "Moves allowed per level (easy +4, hard -3)"})
    for k in spec["numeric"]:
        e = {"name": _snake(k["key"]), "key": k["key"], "type": k["type"], "default": k["default"], "min": k["min"], "max": k["max"], "doc": k["doc"]}
        knobs.append(e)
    pj = d / "pack.json"
    if pj.is_file():
        pk = json.loads(pj.read_text(encoding="utf-8"))
        pk["knobs"] = knobs
        pj.write_text(json.dumps(pk, indent=2) + "\n", encoding="utf-8")
    return {"seed": seed, "defaults": defaults, "knobs": len(knobs)}


def main() -> int:
    for seed, spec in SPECS.items():
        r = apply(seed, spec)
        print(f"{seed}: {r['knobs']} knobs {r['defaults']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
