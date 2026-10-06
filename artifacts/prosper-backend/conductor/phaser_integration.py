"""Deterministic Phaser integration_pass.

The LLM-written integration_pass was the least reliable unit in the pipeline:
across a80199bd's regen rounds it rebuilt the game out of rectangles, invented
classes, used the wrong '../' depth, mismatched scene keys, and wired 0 of 6
units even when handed exact import lines. Everything it got wrong is already
known to the pipeline (every sibling file, its exports and constructor, the
plan's scene graph), so code writes it:

  integration_pass/systems.ts          every sibling class, imported once
  integration_pass/main.ts             Phaser.Game with the full scene list
  integration_pass/scenes/<Key>.ts     one scene per declared key
  integration_pass/scenes/GameScene    builds every scene-only manager, drives
                                       update()/destroy(), calls the glue

The model writes one file, integration_pass/glue.ts (setup/tick): the player,
collisions, pickups, win/lose. It imports only from './systems'.
"""
from __future__ import annotations

import posixpath
import json
import re
from pathlib import Path
from typing import Optional

_LOADED_MTIME = __import__('os').path.getmtime(__file__)

GLUE_REL = "integration_pass/glue.ts"
SYSTEMS_REL = "integration_pass/systems.ts"
_OWN = "integration_pass"
_SKIP_UNITS = ("contracts", "design_subagent", "asset_manifest", "asset_system",
               "asset_preloader", "core_config", "integration_pass")
_ENTITY_BASES = ("Sprite", "Image", "GameObject", "Container", "Graphics", "Text",
                 "Rectangle", "Zone", "Group")
_DATA_SUFFIX = re.compile(r"(Def|Defs|Data|Config|Options|State|Schema|Props|Type|Types)$")


def _split_params(s: str) -> list[str]:
    out, depth, cur = [], 0, ""
    for ch in s:
        if ch in "([{<":
            depth += 1
        elif ch in ")]}>":
            depth -= 1
        if ch == "," and depth == 0:
            out.append(cur.strip())
            cur = ""
        else:
            cur += ch
    if cur.strip():
        out.append(cur.strip())
    return out


def _ctor_params(body: str) -> Optional[str]:
    m = re.search(r"\bconstructor\s*\(", body)
    if not m:
        return None
    i, depth = m.end(), 1
    start = i
    while i < len(body) and depth:
        depth += {"(": 1, ")": -1}.get(body[i], 0)
        i += 1
    return body[start:i - 1]


def _class_body(src: str, name: str) -> str:
    m = re.search(r"\bclass\s+" + re.escape(name) + r"\b[^{]*\{", src)
    if not m:
        return ""
    i, depth = m.end(), 1
    while i < len(src) and depth:
        depth += {"{": 1, "}": -1}.get(src[i], 0)
        i += 1
    return src[m.end():i - 1]


def _scene_key_of(body: str) -> Optional[str]:
    m = re.search(r"super\(\s*(?:\{\s*key\s*:\s*)?['\"]([\w\-]+)['\"]", body)
    return m.group(1) if m else None


def _public_methods(body: str) -> list[str]:
    sigs = []
    for m in re.finditer(r"^\s{2,4}(?:public\s+|async\s+|static\s+)*([a-z]\w*)\s*\(([^)]*)\)\s*(?::\s*([^{;]+))?\{",
                         body, re.M):
        name = m.group(1)
        if name in ("constructor", "if", "for", "while", "switch", "catch", "function"):
            continue
        pre = body[max(0, m.start() - 1):m.end()]
        if "private " in pre or "protected " in pre:
            continue
        if any(x.startswith(name + "(") for x in sigs):
            continue
        sig = f"{name}({' '.join(m.group(2).split())})"
        if m.group(3):
            sig += ": " + " ".join(m.group(3).split())
        # The doc comment says what a call DOES (3dbf46ac: the glue polled
        # GoalFlag.reach() every frame as if it were a check; reach() awards
        # the bonus and fires the win, so the level ended instantly).
        doc = re.search(r"/\*\*((?:(?!\*/).)*)\*/\s*$", body[max(0, m.start() - 600):m.start()], re.S)
        if doc:
            txt = " ".join(l.strip(" *") for l in doc.group(1).splitlines()).strip()
            if txt:
                sig += f"  /* {txt[:160]} */"
        sigs.append(sig)
    return sigs[:14]


def _parked_units(units_root: Path) -> set:
    """Non-frontend units parked in AWAITING_REVIEW. Their code failed
    verification, so wiring them in breaks the bundle for nothing (b94f98b3:
    systems.ts imported balance_validator's simulator, whose own imports did
    not resolve, and integration_pass burned its patch budget on it)."""
    try:
        from conductor.models import UnitKind, UnitState
        from conductor.state import Store
        units_root = Path(units_root).resolve()
        db = units_root.parents[2] / "conductor" / "state.db"
        if not db.is_file():
            return set()
        store = Store(db)
        pid = units_root.parent.name
        plan = store.get_plan(pid)
        kinds = {u.id: getattr(u, "kind", None) for u in (plan.units if plan else [])}
        return {uid for uid, st in store.all_unit_states(pid).items()
                if st == UnitState.AWAITING_REVIEW and uid != "integration_pass"
                and kinds.get(uid) != UnitKind.FRONTEND}
    except Exception:
        return set()


def _plan_units(units_root: Path) -> Optional[set]:
    """The current plan's unit ids (written at build start); None if unknown."""
    try:
        return set(json.loads((units_root / ".plan_units.json").read_text()))
    except Exception:
        return None


def _unit_dirs(units_root: Path) -> list:
    parked = _parked_units(units_root)
    plan = _plan_units(units_root)
    return [d for d in sorted(p for p in units_root.iterdir() if p.is_dir())
            if d.name not in _SKIP_UNITS and not d.name.startswith((".", "_"))
            and d.name not in parked and (plan is None or d.name in plan)]


# Classes that start a Phaser.Game and helpers that build one's config belong
# to the generated main.ts, not to the glue (6ac9d2d3).
_BOOT_RE = re.compile(r"\bnew\s+(?:Phaser\d*\.)?Game\s*\(")
_BOOT_FN_RE = re.compile(r"GameConfig$|^(?:boot|start|create|launch)Game$")


def _clock_update(body: str) -> bool:
    """True when update() can be driven as update(time, delta): at most two
    parameters, all numeric clock values. d072e129: AnimationController's
    update(sprite, body, state, facing, until) was called as update(time,
    delta) by the generated scene every frame and threw."""
    m = re.search(r"^\s+(?:public\s+)?update\s*\(([^)]*)\)", body, re.M)
    if not m:
        return False
    ps = _split_params(m.group(1)) if m.group(1).strip() else []
    if len(ps) > 2:
        return False
    for p in ps:
        name, _, typ = p.partition(":")
        name = name.strip().lstrip("_").rstrip("?")
        typ = typ.split("=")[0].strip()
        if typ and typ != "number":
            return False
        if not typ and not re.fullmatch(r"(time|delta|dt|now|t|ms|elapsed|deltaMs|deltaTime|timeMs)", name):
            return False
    return True


def _imports_boot_file(f: Path, src: str) -> bool:
    """True when this file imports a module that starts its own Phaser.Game.
    b3ffd2ac: core_loop's BootScene imported SCENE_KEYS from core_loop/main.ts,
    a demo boot file importing a VictoryScene that never existed; cataloged
    as a sibling scene, it dragged main.ts into the bundle and integration
    failed every round. Such files are the unit's demo, not the game's."""
    for spec in re.findall(r"""from\s+['"](\.{1,2}/[^'"]+)['"]""", src):
        base = (f.parent / spec)
        for cand in (base, base.with_suffix(".ts"), Path(str(base) + ".ts"), base / "index.ts"):
            try:
                if cand.is_file() and _BOOT_RE.search(cand.read_text(encoding="utf-8", errors="replace")):
                    return True
            except Exception:
                pass
    return False


def catalog(units_root: Path) -> list[dict]:
    """Every exported class of the gameplay units, classified.

    index.ts is read like any other file: the decomposer lays a system out as
    systems/<id>/index.ts, and that is where its main class (PlayerController,
    GhostSystem) lives. Skipping it left them out of systems.ts, the glue
    imported them anyway, and the bundle failed on a missing export. A barrel
    that only re-exports declares no class, so it adds nothing."""
    out: list[dict] = []
    # Data-looking classes are skipped unless a cataloged signature needs one
    # (45777d31: CollectibleSystem(scene, progress: ProgressState) — the glue
    # could never import ProgressState and burned its patch budget).
    found = []
    for d in _unit_dirs(units_root):
        for f in sorted(d.rglob("*.ts")):
            if "_failed" in f.parts or ".test." in f.name or f.name == "main.ts":
                continue
            try:
                src = f.read_text(encoding="utf-8", errors="replace")
            except Exception:
                continue
            if _imports_boot_file(f, src):
                continue
            for m in re.finditer(r"\bexport\s+(?:default\s+)?(?:abstract\s+)?class\s+([A-Z]\w*)"
                                 r"(?:\s+extends\s+([\w.]+))?", src):
                found.append((f, src, m))
    sigs = " ".join(_ctor_params(_class_body(src, m.group(1))) or "" for f, src, m in found
                    if not _DATA_SUFFIX.search(m.group(1)))
    if True:
        for f, src, m in found:
                name, base = m.group(1), (m.group(2) or "")
                if name in {c["name"] for c in out}:
                    continue
                if _DATA_SUFFIX.search(name) and not re.search(r"\b" + name + r"\b", sigs):
                    continue
                body = _class_body(src, name)
                # 6ac9d2d3: core_engine's CoreEngine creates its own Phaser.Game;
                # listed as a class the glue MUST construct, the glue built a
                # second game from inside the game scene and setup threw. The
                # generated main.ts owns the game, so boot classes are not the
                # glue's to use.
                if _BOOT_RE.search(body):
                    continue
                params = _ctor_params(body)
                plist = _split_params(params) if params else []
                kind = "util"
                if base.endswith("Scene"):
                    kind = "scene"
                elif any(base.split(".")[-1].endswith(b) for b in _ENTITY_BASES):
                    kind = "entity"
                elif plist:
                    first = plist[0]
                    scene_first = re.match(r"(?:public\s+|private\s+|readonly\s+)*scene\??\s*[:=,]?", first) \
                        or "Scene" in first
                    rest_optional = all(("?" in p.split(":")[0] or "=" in p) for p in plist[1:])
                    all_optional = all(("?" in p.split(":")[0] or "=" in p) for p in plist)
                    if scene_first and rest_optional:
                        kind = "auto"
                    elif all_optional:
                        kind = "util"   # constructible without arguments (MapLoader(logger = ...))
                    else:
                        kind = "manual"
                is_default = bool(re.search(r"export\s+default\s+(?:abstract\s+)?class\s+" + name, src))
                out.append({
                    "name": name, "kind": kind, "base": base,
                    "file": f.relative_to(units_root).with_suffix("").as_posix(),
                    "default": is_default,
                    "ctor": f"new {name}({', '.join(' '.join(p.split()) for p in plist)})",
                    "opts_required": _required_opts(body, plist),
                    # Texture keys the class spawns its own sprite from (a80199bd:
                    # PlayerController made the player and the glue made a second).
                    "own_sprite_keys": sorted(set(re.findall(
                        r"physics\.add\.sprite\s*\([^)]*?['\"`]([\w-]+)['\"`]", body))),
                    "scene_key": _scene_key_of(body) if kind == "scene" else None,
                    "methods": _public_methods(body) + [
                        f"get {g}" for g in re.findall(r"^\s{2,4}(?:public\s+)?get\s+([a-z]\w*)\s*\(", body, re.M)],
                    "private_members": sorted(set(re.findall(
                        r"^\s{2,4}(?:private|protected)\s+(?:readonly\s+)?(\w+)", body, re.M))),
                    # Spawns its own sprites (directly or through entity classes).
                    "spawns_sprites": bool(re.search(r"physics\.add\.(?:sprite|image|staticImage|staticSprite)\s*\(|"
                                                     r"\bnew\s+[A-Z]\w*\s*\(\s*\{\s*scene", body)),
                    "has_update": bool(re.search(r"^\s+(?:public\s+)?update\s*\(", body, re.M)),
                    "clock_update": _clock_update(body),
                    "draws_shapes": len(re.findall(r"\.add\.(?:rectangle|circle|ellipse|triangle)\s*\(|"
                                                   r"generateTexture\s*\(", body)) >= 2,
                    # Responsibilities the glue must not duplicate.
                    "sets_gravity": bool(re.search(r"setGravityY\s*\(|gravity\.y\s*=", body)),
                    "collect_api": [m.split("(")[0] for m in _public_methods(body)
                                    if re.match(r"(try)?[Cc]ollect|addScore|add[A-Z]\w*Score|pickup", m)],
                    "hud_api": [m.split("(")[0] for m in _public_methods(body)
                                if re.match(r"(update|set|refresh)(Hud|HUD|Score|Lives|Health)", m)],
                    # Fields a HUD updater reads off its state argument (a80199bd's
                    # glue never passed `gems`, so the counter sat at 0).
                    "hud_fields": sorted(set(re.findall(r"\b(?:state|data|s)\.(\w+)\s*!==\s*(?:void 0|undefined)", body))),
                })
    # A class another sibling constructs is spawned for the glue, not by it
    # (a80199bd: EnemyManager builds Spike; the glue was told it must).
    corpus = {}
    for d in _unit_dirs(units_root):
        for f in d.rglob("*.ts"):
            if "_failed" not in f.parts and ".test." not in f.name:
                try:
                    corpus[f.relative_to(units_root).with_suffix("").as_posix()] = \
                        f.read_text(encoding="utf-8", errors="replace")
                except Exception:
                    pass
    for c in out:
        if c["kind"] == "manual" and any(
                re.search(r"\bnew\s+" + c["name"] + r"\s*\(", src)
                for k, src in corpus.items() if k != c["file"]):
            c["kind"] = "entity"
    # Data shapes the classes hand back (a80199bd: LevelManager returned
    # BuiltEntities whose gems is a Phaser Group; the glue assumed an array,
    # fed CollectibleManager nothing, and no coin could be picked up).
    shapes = {}
    for src in corpus.values():
        for m in re.finditer(r"(?:export\s+)?(?:interface\s+([A-Z]\w*)[^{=]*|type\s+([A-Z]\w*)\s*=\s*)\{((?:[^{}]|\{[^{}]*\})*)\}", src):
            fields = " ".join(l.strip() for l in m.group(3).splitlines()
                              if l.strip() and not l.strip().startswith(("/", "*")))
            shapes.setdefault(m.group(1) or m.group(2), fields[:400])
    for c in out:
        sig = " ".join(c["methods"]) + " " + c["ctor"]
        c["shapes"] = {n: b for n, b in shapes.items() if re.search(r"\b" + n + r"\b", sig)}
    return out


def helpers(units_root: Path, cat: Optional[list] = None) -> list[dict]:
    """Exported top-level functions of the gameplay units (45777d31:
    combat_system's updateWalker/updateFlyer drive its enemies; without them
    in ./systems the glue either reimplemented patrol logic or imported the
    sibling path directly, which the glue check rejects)."""
    taken = {c["name"] for c in (cat if cat is not None else catalog(units_root))}
    out: list[dict] = []
    for d in _unit_dirs(units_root):
        for f in sorted(d.rglob("*.ts")):
            if "_failed" in f.parts or ".test." in f.name or f.name == "main.ts":
                continue
            try:
                src = f.read_text(encoding="utf-8", errors="replace")
            except Exception:
                continue
            if _imports_boot_file(f, src):
                continue
            for m in re.finditer(r"^export\s+(?:async\s+)?function\s+([a-zA-Z_]\w*)\s*(?:<[^>]*>)?\s*\(([^)]*)\)", src, re.M):
                name = m.group(1)
                if name in taken or _BOOT_FN_RE.search(name):
                    continue
                taken.add(name)
                out.append({"name": name, "file": f.relative_to(units_root).with_suffix("").as_posix(),
                            "sig": f"{name}({' '.join(m.group(2).split())})"})
            # a9458bb7: the glue read level_system's `LEVELS` table through
            # `await import('./systems')` and got undefined — data constants
            # must be re-exported like the functions.
            for m in re.finditer(r"^export\s+const\s+([a-zA-Z_]\w*)\s*(?::\s*([^=]+?))?\s*=", src, re.M):
                name = m.group(1)
                if name in taken:
                    continue
                taken.add(name)
                out.append({"name": name, "file": f.relative_to(units_root).with_suffix("").as_posix(),
                            "sig": f"const {name}" + (f": {' '.join(m.group(2).split())}" if m.group(2) else "")})
            # b94f98b3: the glue typed a field `import('./systems').SoundManagerLike`
            # because the unit's interfaces were not re-exported.
            for m in re.finditer(r"^export\s+(?:interface|type)\s+([a-zA-Z_]\w*)\b", src, re.M):
                name = m.group(1)
                if name in taken:
                    continue
                taken.add(name)
                out.append({"name": name, "file": f.relative_to(units_root).with_suffix("").as_posix(),
                            "sig": f"type {name}", "type": True})
    return out


def _camel(name: str) -> str:
    return name[0].lower() + name[1:]


def _cls(key: str) -> str:
    return "".join(p[:1].upper() + p[1:] for p in re.split(r"[_\-\s]+", key) if p) + "Scene"


def _role(key: str, boot: str) -> str:
    k = key.lower()
    if key == boot or "preload" in k or "boot" in k or "load" in k:
        return "preloader"
    if "over" in k or "end" in k or "result" in k or "win" in k or "victory" in k:
        return "game_over"
    if "menu" in k or "title" in k or "select" in k or "start" in k:
        return "menu"
    if k in ("game", "play", "main", "level", "world") or re.search(
            r"game|play|level|battle|fight|arena|race|track|dungeon|field", k):
        return "game"
    return "other"


def _snake(name: str) -> str:
    return re.sub(r"(?<!^)(?=[A-Z])", "_", name).lower()


def _systems_ts(cat: list[dict], fns: Optional[list[dict]] = None) -> str:
    lines = ["// GENERATED by the pipeline from the sibling units' real exports.",
             "// Do not edit: regenerated every build.", "import Phaser from 'phaser';"]
    plain, rekeyed = [], []
    for c in cat:
        spec = posixpath.relpath(c["file"], f"{_OWN}/{_OWN}")
        local = c["name"] + "Base" if c.get("rekey") else c["name"]
        if c["default"]:
            lines.append(f"import {local} from '{spec}';")
        elif local != c["name"]:
            lines.append(f"import {{ {c['name']} as {local} }} from '{spec}';")
        else:
            lines.append(f"import {{ {c['name']} }} from '{spec}';")
        (rekeyed if c.get("rekey") else plain).append(c)
    # A sibling scene that claimed one of the plan's keys (a80199bd's HUD
    # registered as 'game', its pause menu as 'main_menu') would collide with
    # the generated scene; Phaser reads sys.settings.key when the scene is
    # added, so re-key it in a subclass.
    for c in rekeyed:
        lines += [f"export class {c['name']} extends ({c['name']}Base as any) {{",
                  "  constructor(...args: any[]) {",
                  "    super(...args);",
                  f"    (this as any).sys.settings.key = '{c['scene_key']}';",
                  "  }", "}"]
    if plain:
        lines.append("export { " + ", ".join(c["name"] for c in plain) + " };")
    by_file: dict[tuple[str, bool], list[str]] = {}
    for h in fns or []:
        by_file.setdefault((h["file"], bool(h.get("type"))), []).append(h["name"])
    for (fpath, is_type), names in by_file.items():
        kw = "export type" if is_type else "export"
        lines.append(f"{kw} {{ {', '.join(names)} }} from '{posixpath.relpath(fpath, f'{_OWN}/{_OWN}')}';")
    autos = [c for c in cat if c["kind"] == "auto"]
    lines += ["", "/** Managers the GameScene builds for you, one instance each. */",
              "export interface Systems {"]
    lines += [f"  {_camel(c['name'])}: {c['name']};" for c in autos]
    lines += ["}", "", "export function createSystems(scene: Phaser.Scene): Systems {",
              "  const sys: any = {};"]
    for c in autos:
        lines.append(f"  try {{ sys.{_camel(c['name'])} = new {c['name']}(scene); }} "
                     f"catch (e) {{ console.error('[systems] {c['name']} failed', e); }}")
    lines += ["  return sys as Systems;", "}", "",
              "/** Scene keys of the sibling units' own scenes (HUD, pause, ...). */",
              "export const SIBLING_SCENES: Record<string, string> = {"]
    lines += [f"  {c['name']}: '{c['scene_key']}'," for c in cat if c["kind"] == "scene" and c["scene_key"]]
    lines += ["};", ""]
    return "\n".join(lines)


def _preloader(cls: str, key: str, nxt: str, load_lines: list[str]) -> str:
    return f"""import Phaser from 'phaser';

export class {cls} extends Phaser.Scene {{
  constructor() {{
    super('{key}');
  }}

  preload() {{
    const {{ width, height }} = this.scale;
    const bar = this.add.rectangle(width / 2 - 150, height / 2, 4, 16, 0x7cfc00).setOrigin(0, 0.5);
    this.add.rectangle(width / 2, height / 2, 304, 20).setStrokeStyle(2, 0xffffff);
    this.load.on('progress', (p: number) => {{ bar.width = 4 + 296 * p; }});
    this.load.on('loaderror', (f: any) => console.warn('[preloader] missing asset', f && f.key));
{chr(10).join(load_lines)}
  }}

  create() {{
    this.scene.start('{nxt}');
  }}

  update() {{}}
}}
"""


def _menu(cls: str, key: str, title: str, play: str, others: list[str]) -> str:
    extra = "".join(
        f"\n    this.input.keyboard?.on('keydown-{n + 1}', () => this.scene.start('{o}'));"
        for n, o in enumerate(others[:8]))
    return f"""import Phaser from 'phaser';

export class {cls} extends Phaser.Scene {{
  constructor() {{
    super('{key}');
  }}

  preload() {{}}

  create() {{
    const {{ width, height }} = this.scale;
    this.cameras.main.setBackgroundColor('#1d2b53');
    this.add.text(width / 2, height / 2 - 60, {title!r}, {{ fontSize: '40px', color: '#ffffff' }}).setOrigin(0.5);
    this.add.text(width / 2, height / 2 + 20, 'Press SPACE or click to play', {{ fontSize: '20px', color: '#ffec27' }}).setOrigin(0.5);
    const go = () => this.scene.start('{play}');
    this.input.keyboard?.once('keydown-SPACE', go);
    this.input.keyboard?.once('keydown-ENTER', go);
    this.input.once('pointerdown', go);{extra}
  }}

  update() {{}}
}}
"""


def _game_over(cls: str, key: str, back: str, others: list[str]) -> str:
    extra = "".join(
        f"\n    this.input.keyboard?.on('keydown-{n + 1}', () => this.scene.start('{o}'));"
        for n, o in enumerate(others[:8]))
    return f"""import Phaser from 'phaser';

export class {cls} extends Phaser.Scene {{
  constructor() {{
    super('{key}');
  }}

  preload() {{}}

  create(data: {{ score?: number; won?: boolean; message?: string }} = {{}}) {{
    const {{ width, height }} = this.scale;
    this.cameras.main.setBackgroundColor('#000000');
    const head = data.message || (data.won ? 'You Win!' : 'Game Over');
    this.add.text(width / 2, height / 2 - 60, head, {{ fontSize: '40px', color: '#ffffff' }}).setOrigin(0.5);
    this.add.text(width / 2, height / 2, 'Score: ' + (data.score ?? 0), {{ fontSize: '24px', color: '#ffec27' }}).setOrigin(0.5);
    this.add.text(width / 2, height / 2 + 50, 'Press SPACE or click to continue', {{ fontSize: '18px', color: '#c2c3c7' }}).setOrigin(0.5);
    const go = () => this.scene.start('{back}');
    this.input.keyboard?.once('keydown-SPACE', go);
    this.input.once('pointerdown', go);{extra}
  }}

  update() {{}}
}}
"""


def _game(cls: str, key: str, over: Optional[str], menu: Optional[str], hud_keys: list[str],
          sibling_updates: list[str], family: str = "") -> str:
    over_k = over or menu or key
    menu_k = menu or over or key
    # Keys go through a constant: sibling overlays may be re-keyed (not in the
    # plan), and scene_flow only judges quoted literal transition targets.
    launch = ("\n    for (const k of OVERLAYS) {"
              "\n      try { this.scene.launch(k); } catch (e) { console.warn('[game] overlay', k, e); }"
              "\n    }")
    stop = "\n    for (const k of OVERLAYS) { try { this.scene.stop(k); } catch (e) {} }"
    overlays = "[" + ", ".join(repr(h) for h in hud_keys) + "]"
    clock = "[" + ", ".join(repr(n) for n in sibling_updates) + "]"
    # e809757d: a physics_toy game config lists matter, but a scene only gets
    # scene.matter when its own config asks for it; the glue's
    # scene.matter.add crashed setup (the seed's hand-made scene had it).
    sup = (f"super({{ key: '{key}', physics: {{ matter: {{}} }} }});" if family == "physics_toy"
           else f"super('{key}');")
    return f"""import Phaser from 'phaser';
import {{ createSystems, Systems, SIBLING_SCENES }} from '../systems';
import * as glue from '../glue';
import {{ AddonHost, AddonRunner }} from '../addons/host';
import {{ ADDONS }} from '../addons/index';

const OVERLAYS: string[] = {overlays};
const CLOCK_SYSTEMS: string[] = {clock};

/** What glue.ts receives: the scene, every built manager, and the exits. */
export interface GameContext {{
  scene: Phaser.Scene;
  sys: Systems;
  state: Record<string, any>;
  width: number;
  height: number;
  siblingScenes: Record<string, string>;
  gameOver: (data?: {{ score?: number; won?: boolean; message?: string }}) => void;
  toMenu: () => void;
  /** Add-on host: provide(caps) / emit(event) for the installed add-ons (addons/index.ts). */
  host: AddonHost;
}}

export class {cls} extends Phaser.Scene {{
  private ctx!: GameContext;
  private ready = false;
  private ended = false;
  private addons?: AddonRunner;

  constructor() {{
    {sup}
  }}

  preload() {{}}

  create() {{
    this.ready = false;
    this.ended = false;
    const sys = createSystems(this);
    this.ctx = {{
      scene: this,
      sys,
      state: {{ score: 0 }},
      width: this.scale.width,
      height: this.scale.height,
      siblingScenes: SIBLING_SCENES,
      gameOver: (data = {{}}) => this.finish('{over_k}', data),
      toMenu: () => this.finish('{menu_k}', {{}}),
      host: undefined as any,
    }};
    this.ctx.host = new AddonHost(this, this.ctx);
    this.addons = new AddonRunner(this.ctx.host, ADDONS);{launch}
    this.events.once('shutdown', () => this.teardown());
    // Launched overlays create() on a later frame; glue.setup may talk to
    // them (a80199bd: HudOverlay.updateHud before its texts existed).
    const overlaysReady = Promise.all(OVERLAYS.map(k => new Promise<void>(res => {{
      const s: any = this.scene.get(k);
      if (!s || s.sys.settings.status >= Phaser.Scenes.RUNNING) return res();
      s.events.once('create', () => res());
      setTimeout(res, 1000);
    }})));
    overlaysReady
      .then(() => glue.setup(this.ctx))
      .then(() => {{ this.addons!.installAll(); this.ready = true; }})
      .catch((e: any) => {{ console.error('[game] glue.setup failed', e); this.ready = true; }});
  }}

  update(time: number, delta: number) {{
    if (!this.ready || this.ended) return;
    for (const n of CLOCK_SYSTEMS) {{
      const s = (this.ctx.sys as any)[n];
      if (s && typeof s.update === 'function') {{
        try {{ s.update(time, delta); }} catch (e) {{ console.error('[game] system update failed', n, e); }}
      }}
    }}
    glue.tick(this.ctx, time, delta);
    this.addons!.update(time, delta);
  }}

  private finish(target: string, data: any) {{
    if (this.ended) return;
    this.ended = true;
    this.time.delayedCall(0, () => this.scene.start(target, {{ score: this.ctx.state.score, ...data }}));
  }}

  private teardown() {{{stop}
    try {{ this.addons && this.addons.destroy(); }} catch (e) {{}}
    for (const s of Object.values(this.ctx?.sys || {{}}) as any[]) {{
      try {{ s && typeof s.destroy === 'function' && s.destroy(); }} catch (e) {{}}
    }}
  }}
}}
"""


def _main(order: list[tuple[str, str]], sibling_scenes: list[dict], boot_cls: str,
          family: str = "") -> str:
    # Aim-and-launch games stack and topple bodies, which arcade AABBs can't:
    # physics_toy scenes also get a Matter world (ctx.scene.matter).
    matter = (", matter: { gravity: { x: 0, y: 1 }, enableSleeping: true, debug: false }"
              if family == "physics_toy" else "")
    imps = [f"import {{ {cls} }} from './scenes/{cls}';" for _, cls in order]
    sib = [c["name"] for c in sibling_scenes]
    scene_list = [boot_cls] + [cls for _, cls in order if cls != boot_cls] + sib
    return f"""// GENERATED by the pipeline: game config + the full scene list.
import Phaser from 'phaser';
{chr(10).join(imps)}
import {{ {', '.join(sib) or 'SIBLING_SCENES'} }} from './systems';

const config: Phaser.Types.Core.GameConfig = {{
  type: Phaser.AUTO,
  parent: 'game',
  width: 960,
  height: 540,
  backgroundColor: '#1d2b53',
  pixelArt: true,
  physics: {{ default: 'arcade', arcade: {{ gravity: {{ x: 0, y: 0 }}, debug: false }}{matter} }},
  scale: {{ mode: Phaser.Scale.FIT, autoCenter: Phaser.Scale.CENTER_BOTH }},
  scene: [{', '.join(scene_list)}],
}};

const game = new Phaser.Game(config);
(window as any).game = game;
export default game;
"""


STUB_GLUE = """import Phaser from 'phaser';
import type { GameContext } from './scenes/GameScene';

// Placeholder until the model writes the glue: no player yet.
export function setup(ctx: GameContext): void {
  ctx.scene.add.text(ctx.width / 2, ctx.height / 2, 'glue.ts missing', { color: '#ff004d' }).setOrigin(0.5);
}

export function tick(_ctx: GameContext, _time: number, _delta: number): void {}
"""


def _safe_asset_paths(units_root: Path, load_lines: list[str]) -> list[str]:
    """Rename asset files whose names a web server cannot round-trip (spaces,
    %-escapes) and point their load lines at the new names. 12bf7d38 shipped
    'crypt%20of%20dracula.png': the server decoded %20 and 404'd."""
    from urllib.parse import unquote
    out = []
    for line in load_lines:
        m = re.search(r"(['\"])([^'\"]+\.(?:png|jpe?g|gif|webp|svg|mp3|ogg|wav|m4a|json|xml|fnt))\1", line)
        if not m or not re.search(r"[%\s]", m.group(2)) or m.group(2).startswith("http"):
            out.append(line)
            continue
        rel = m.group(2)
        d, _, name = rel.rpartition("/")
        safe = re.sub(r"[^A-Za-z0-9._-]+", "_", unquote(name)).strip("_") or "asset"
        new_rel = f"{d}/{safe}" if d else safe
        for cand in (rel, unquote(rel)):
            src = units_root / cand
            if src.is_file():
                try:
                    src.rename(units_root / new_rel)
                except OSError:
                    break
                line = line.replace(rel, new_rel)
                break
        else:
            if (units_root / new_rel).is_file():
                line = line.replace(rel, new_rel)
        out.append(line)
    return out


def synthesize(units_root: Path, frontend_plan: Optional[dict], load_lines: list[str],
               title: str = "Game", family: str = "",
               addons: Optional[list] = None) -> tuple[list[tuple[str, str]], list[dict], str]:
    """Files (unit-relative), the class catalog, and the game scene's class
    name. Paths are under integration_pass/ like the LLM-era layout.
    ``addons``: conductor.addons.select(...) output; their sources, the host
    runtime and addons/index.ts are always emitted (an empty list installs none)."""
    cat = catalog(units_root)
    load_lines = _safe_asset_paths(units_root, load_lines)
    fp = frontend_plan or {}
    scenes = [s.get("key") if isinstance(s, dict) else getattr(s, "key", None)
              for s in (fp.get("scenes") or [])]
    scenes = [s for s in scenes if s] or ["preloader", "main_menu", "game", "game_over"]
    trans = {}
    for s in fp.get("scenes") or []:
        k = s.get("key") if isinstance(s, dict) else getattr(s, "key", None)
        t = s.get("transitions_to") if isinstance(s, dict) else getattr(s, "transitions_to", [])
        trans[k] = list(t or [])
    boot = fp.get("boot") or scenes[0]
    if boot not in scenes:
        scenes.insert(0, boot)
    roles = {k: _role(k, boot) for k in scenes}
    game_k = next((k for k in scenes if roles[k] == "game"), None)
    if not game_k:
        # 75f6700d/6ac9d2d3: a plan of preloader, main_menu, game_over, victory
        # turned main_menu into the game scene, so the game had no menu and
        # the gate's bot never reached a board. Add the play scene instead.
        game_k = "game"
        scenes.append(game_k)
        roles[game_k] = "game"
        for k in scenes:
            if roles[k] == "menu":
                trans[k] = [game_k] + [t for t in trans.get(k, []) if roles.get(t) != "game_over"]
    over_k = next((k for k in scenes if roles[k] == "game_over"), None)
    menu_k = next((k for k in scenes if roles[k] == "menu"), None)
    # A sibling scene named like a generated one (5b5eb647's player_controller
    # shipped its own `GameScene`) is a competing demo scene: imported next to
    # the generated class of the same name it shadowed it, the same class was
    # registered twice and boot died on a duplicate key. The generated scene
    # owns that role, so leave the sibling one out of systems and main.
    gen_names = {"GameScene" if k == game_k else _cls(k) for k in scenes}
    dropped = [c for c in cat if c["kind"] == "scene" and c["name"] in gen_names]
    if dropped:
        print(f"[phaser_integration] dropped sibling scene(s) shadowing generated ones: "
              f"{[c['file'] for c in dropped]}")
        cat[:] = [c for c in cat if c not in dropped]
    sib_scenes = [c for c in cat if c["kind"] == "scene" and c["scene_key"]]
    taken = set(scenes)
    for c in sib_scenes:
        if c["scene_key"] in taken:
            c["scene_key"], c["rekey"] = _snake(c["name"]), True
        taken.add(c["scene_key"])
    hud_keys = [c["scene_key"] for c in sib_scenes if re.search(r"hud|overlay", c["name"], re.I)]

    files: list[tuple[str, str]] = [(SYSTEMS_REL, _systems_ts(cat, helpers(units_root, cat)))]
    order: list[tuple[str, str]] = []
    for k in scenes:
        cls = "GameScene" if k == game_k else _cls(k)
        order.append((k, cls))
        nxt = [t for t in trans.get(k, []) if t in scenes]
        role = roles[k]
        if role == "preloader":
            body = _preloader(cls, k, (nxt or [menu_k or game_k])[0], load_lines)
        elif role == "game":
            body = _game(cls, k, over_k, menu_k, hud_keys,
                         [_camel(c["name"]) for c in cat if c["kind"] == "auto" and c.get("clock_update")], family)
        elif role == "game_over":
            back = next((t for t in nxt if roles.get(t) == "menu"), None) or (nxt or [menu_k or game_k])[0]
            body = _game_over(cls, k, back, [t for t in nxt if t != back])
        else:
            play = next((t for t in nxt if roles.get(t) == "game"), None) or (nxt or [game_k])[0]
            body = _menu(cls, k, title if role == "menu" else k.replace("_", " ").title(),
                         play, [t for t in nxt if t != play])
        files.append((f"{_OWN}/scenes/{cls}.ts", body))
    boot_cls = next(c for k, c in order if k == boot)
    files.append((f"{_OWN}/main.ts", _main(order, sib_scenes, boot_cls, family)))
    # The entry point integration_pass used to have the model write. Without
    # it a fresh project fails the completeness gate before the merger adds
    # the root index.html (3dbf46ac: "NOT runnable: missing index.html").
    files.append((f"{_OWN}/index.html", _index_html(title)))
    from conductor import addons as _addons
    files += _addons.files(addons or [])
    return files, cat, "GameScene"


def _index_html(title: str) -> str:
    safe = re.sub(r"[<>&\"]", "", title or "Game")
    return (
        "<!DOCTYPE html>\n<html lang=\"en\">\n<head>\n  <meta charset=\"UTF-8\">\n"
        "  <meta name=\"viewport\" content=\"width=device-width, initial-scale=1.0\">\n"
        f"  <title>{safe}</title>\n"
        "  <style>body{margin:0;background:#111;overflow:hidden}canvas{display:block}</style>\n"
        "  <script src=\"https://cdn.jsdelivr.net/npm/phaser@3.80.1/dist/phaser.min.js\"></script>\n"
        "  <script type=\"module\" src=\"./main.ts\"></script>\n"
        "</head>\n<body></body>\n</html>\n")


def glue_prompt(cat: list[dict], texture_keys: list[str], fns: Optional[list[dict]] = None) -> str:
    """The integration_pass contract: write only glue.ts."""
    autos = [c for c in cat if c["kind"] == "auto"]
    manual = [c for c in cat if c["kind"] == "manual"]
    ents = [c for c in cat if c["kind"] == "entity"]
    scenes = [c for c in cat if c["kind"] == "scene"]

    def _desc(c: dict) -> str:
        ms = "; ".join(c["methods"][:10])
        return f"- {c['name']} ({c['file']}): {c['ctor']}" + (f" — required options: {{{', '.join(c['opts_required'])}}}" if c.get('opts_required') else "") + (f" — creates its own sprite ({', '.join(c['own_sprite_keys'])}); use .sprite, do not add another" if c.get('own_sprite_keys') else "") + (f" — methods: {ms}" if ms else "")

    parts = [
        "\n\nINTEGRATION CONTRACT (overrides every other output instruction above):",
        "The pipeline ALREADY generated main.ts, every scene, and integration_pass/systems.ts, "
        "which imports every sibling class. You write EXACTLY ONE file: "
        f"{GLUE_REL}. Any other file you emit is discarded.",
        "It must export exactly these two functions:",
        "  export async function setup(ctx: GameContext): Promise<void>   // runs once in GameScene.create()",
        "  export function tick(ctx: GameContext, time: number, delta: number): void   // every frame",
        "Imports allowed (nothing else):",
        "  import Phaser from 'phaser';",
        "  import { <ClassNames> } from './systems';",
        "  import type { GameContext } from './scenes/GameScene';",
        "GameContext = { scene, sys, state, width, height, siblingScenes, gameOver(data?), toMenu() }.",
        "ctx.state.score is reported on the game-over screen; call ctx.gameOver({ won }) to end the run.",
        "",
        "ALREADY BUILT for you as ctx.sys.<name> (do NOT construct them again; destroy() is called for you. "
        "Those marked [clock] get update(time, delta) called for you every frame; call update(...) yourself "
        "from tick() ONLY for the ones marked [you drive update], with the arguments its signature asks for):",
    ]
    seen = {}
    for c in cat:
        seen.update(c.get("shapes") or {})
    if seen:
        parts[0:0] = []
        shape_lines = ["", "DATA SHAPES these classes take/return (use exactly these field types — "
                       "a Group is not an array: iterate it with group.getChildren()):"]
        shape_lines += [f"  interface {n} {{ {b} }}" for n, b in list(seen.items())[:30]]
    else:
        shape_lines = []
    parts += [f"  ctx.sys.{_camel(c['name'])} "
              + ("[clock] " if c.get("clock_update") else "[you drive update] " if c.get("has_update") else "")
              + "— " + _desc(c)[2:] for c in autos] or ["  (none)"]
    core_m = [c for c in manual if not _OTHER_SCREEN_UI.search(c["name"])]
    other_ui = [c for c in manual if _OTHER_SCREEN_UI.search(c["name"])]
    parts += ["", "Gameplay classes that need arguments only you can supply — construct the ones this "
              "game needs in setup() and drive them from tick() if they have update() (skip helpers or "
              "duplicates the game does not use):"]
    parts += [_desc(c) for c in core_m] or ["  (none)"]
    if other_ui:
        parts += ["", "UI for OTHER screens (menus, pause, results) — the generated scenes own those "
                  "screens; do NOT build them in GameScene:"]
        parts += [f"- {c['name']} ({c['file']})" for c in other_ui]
    if ents:
        parts += ["", "Entity classes (usually spawned by a manager above; construct directly only if no manager does):"]
        parts += [_desc(c) for c in ents]
    if fns:
        parts += ["", "Helper functions and data constants the units export (import them statically from './systems' like the classes):"]
        parts += [f"- {h['sig']} ({h['file']})" for h in fns[:30]]
    if scenes:
        parts += ["", "Sibling scenes already registered (HUD overlays are launched for you); reach one with "
                  "ctx.scene.scene.get(ctx.siblingScenes.<ClassName>):"]
        parts += [f"- {c['name']} (ctx.siblingScenes.{c['name']})"
                  + (f" — methods: {'; '.join(c['methods'][:8])}" if c['methods'] else "") for c in scenes]
    # Ownership facts read from the sibling code. a80199bd's glue set world
    # gravity on top of PlayerController's own setGravityY (jumps too low to
    # reach any platform), spawned coins that no manager counted (score stuck
    # at 0), and drew its own score text over the HUD overlay's.
    facts = []
    grav = [c["name"] for c in cat if c.get("sets_gravity")]
    if grav:
        facts.append(f"- {', '.join(grav)} already apply gravity to the bodies they control: leave "
                     f"ctx.scene.physics.world.gravity at 0, or the player falls twice as fast and "
                     f"cannot reach platforms.")
    coll = [c for c in cat if c.get("collect_api")]
    owner = next((c for c in coll if c["kind"] == "auto"), coll[0] if coll else None)
    if owner:
        rel = [f"{c['name']}.{'/'.join(c['collect_api'])}" for c in coll if c is not owner]
        who = (f"ctx.sys.{_camel(owner['name'])}" if owner["kind"] == "auto"
               else f"the {owner['name']} you construct")
        facts.append(f"- Pickups and score are owned by {who}"
                     f" ({owner['name']}.{'/'.join(owner['collect_api'])}): call it from the "
                     f"player/pickup overlap callback, remove the picked sprite, and set "
                     f"ctx.state.score from it."
                     + (f" Related, call as well if they apply: {', '.join(rel)}." if rel else ""))
        if owner.get("spawns_sprites"):
            # a80199bd: the glue fed the level's gem positions to CollectibleManager,
            # which spawned its own gems, and left the level's 5 uncollectable
            # copies on screen.
            facts.append(f"- {owner['name']} spawns its own pickup sprites. Pickup sprites any other "
                         f"class created (e.g. a level's gems group) are spawn markers only: read their "
                         f"x/y, then destroy them (group.clear(true, true)) so no uncollectable "
                         f"duplicate stays on screen.")
    for c in cat:
        if c.get("hud_api") and c["kind"] == "scene":
            facts.append(f"- {c['name']} is the HUD (already running): update it with "
                         f"{'/'.join(c['hud_api'])}(...) via ctx.scene.scene.get(ctx.siblingScenes."
                         f"{c['name']}); do NOT add your own score/lives text."
                         + (f" Pass every field it shows, kept current: {{{', '.join(c['hud_fields'])}}}."
                            if c.get("hud_fields") else ""))
    drawers = [c["name"] for c in cat if c.get("draws_shapes") and c["kind"] != "scene"]
    if drawers:
        facts.append(f"- {', '.join(drawers)} draw plain rectangles/circles: do not use them to create "
                     f"anything visible. Create those entities yourself with physics.add.sprite / "
                     f"staticGroup().create(x, y, <catalog key>) and use these classes only for data.")
    if facts:
        parts += ["", "WHO OWNS WHAT (from the sibling code — do not duplicate it):"] + facts
    if texture_keys:
        parts += ["", "Loaded texture/audio keys (use these, never draw placeholder rectangles): "
                  + ", ".join(texture_keys[:40])]
    parts += [
        "",
        "In setup(): build the level through the level/map manager, create the player sprite with "
        "ctx.scene.physics.add.sprite(...) and pass it to the player controller, add colliders/overlaps "
        "between the player and the level, enemies and collectibles, follow the player with the camera, "
        "and set world gravity if the controller does not. In tick(): drive manual classes, update "
        "ctx.state.score, and call ctx.gameOver(...) on death or level completion. Use only methods "
        "listed above; guard optional managers with `if (ctx.sys.x)`.",
        "",
        *shape_lines,
        "",
        "Phaser 3 API (exact names — a wrong one throws and the play gate fails the build):",
        "  gravity: ctx.scene.physics.world.gravity.y = 900   (NOT physics.arcade.gravity)",
        "  bounds:  ctx.scene.physics.world.setBounds(0, 0, w, h); ctx.scene.cameras.main.setBounds(0, 0, w, h)",
        "  sprite:  const p = ctx.scene.physics.add.sprite(x, y, 'key'); p.setCollideWorldBounds(true)",
        "  statics: const g = ctx.scene.physics.add.staticGroup(); g.create(x, y, 'key')",
        "  contact: ctx.scene.physics.add.collider(a, b); ctx.scene.physics.add.overlap(a, b, (x, y) => {...})",
        "  camera:  ctx.scene.cameras.main.startFollow(p, true, 0.1, 0.1)",
        "  keys:    ctx.scene.input.keyboard!.createCursorKeys()",
        "  anims:   only Sprites animate: use physics.add.sprite / physics.add.staticSprite before .play(); "
        "an Image (add.image, physics.add.image/staticImage) has no .play()",
        "Construct sibling classes as written: `new ClassName(...)` with the listed arguments — "
        "never through a cast alias (`const C = ClassName as unknown as new (...) => any`).",
        "Overlap callbacks may receive their pair in EITHER order (group-vs-array overlaps swap "
        "them): identify each object (texture key, `=== player`) before destroying or damaging it "
        "(90db5834 destroyed the enemies as if they were lasers, so no kill ever scored).",
        "Do not destroy sibling managers or their groups in a 'shutdown' handler; the scene frees "
        "its own objects and a second teardown crashes the game-over transition.",
        "Anything async (e.g. await a level load) must be awaited inside setup().",
        f"Emit it as a file block: === FILE: {GLUE_REL} === followed by the complete code.",
    ]
    return "\n".join(parts) + "\n"


def _required_opts(body: str, plist: list) -> list:
    """Option-object fields the constructor reads with no default. a80199bd's
    PlayerController built its sprite from opts.x/opts.y; the glue passed
    {sprite} and the controller drove an invisible sprite at (0, 0)."""
    names = [re.split(r"[\s:?=]", re.sub(r"^(?:public|private|readonly|protected)\s+", "", p.strip()))[0]
             for p in plist[1:]]
    m = re.search(r"\bconstructor\s*\(", body)
    if not m:
        return []
    depth, i, start = 0, body.find("{", m.end()), None
    # skip to the constructor body: first "{" after the parameter list's ")"
    close = body.find(")", m.end())
    while close != -1 and body.count("(", m.end(), close) > body.count(")", m.end(), close):
        close = body.find(")", close + 1)
    i = body.find("{", close)
    start = i
    while i < len(body):
        depth += body[i] == "{"
        depth -= body[i] == "}"
        if depth == 0:
            break
        i += 1
    ctor = body[start:i]
    req = []
    for n in names:
        if not n or not re.match(r"^[A-Za-z_]\w*$", n):
            continue
        for f in re.findall(r"\b" + n + r"\.(\w+)\b(?!\s*(?:\?\?|\|\||\?|\())", ctor):
            if f not in req:
                req.append(f)
    return req


def _top_object(args: str) -> Optional[str]:
    """The first top-level `{...}` literal in a call's argument text, braces
    balanced (90db5834: the old `{[^{}]*}` matched `{ volume: 0.35 }` inside an
    onProjectileFired callback and reported width/height missing from
    `{ width, height, onProjectileFired: ... }`)."""
    start = args.find("{")
    if start < 0:
        return None
    depth = 0
    for i in range(start, len(args)):
        if args[i] == "{":
            depth += 1
        elif args[i] == "}":
            depth -= 1
            if depth == 0:
                return args[start:i + 1]
    return args[start:]


_OTHER_SCREEN_UI = re.compile(
    r"(?:Main)?Menu|Title|LevelSelect|Pause|GameOver|Victory|LevelComplete|Credits|Settings|Options|Leaderboard|Analytics",
)


_INIT_NAMES = re.compile(r"^(?:init|setup|create|start|boot|begin)\w*$", re.I)
_TICK_NAMES = re.compile(r"^(?:update|tick|step|frame|loop)\w*$", re.I)


def adapt_glue_exports(glue_src: str) -> str:
    """The prompt fixes the glue's entry points (setup/tick) but the model
    sometimes ships an equivalent pair under its own names (f9b5c58c: initRun /
    updateRun in a default export, rejected twice as UNWIRED; 39c1e015: a
    private init() re-exported in `export { init, cleanup, ... }` with no tick,
    rejected until the budget ran out). When exactly one init-like and at most
    one update-like function take ctx first, add the wrapper exports instead of
    throwing away a whole regeneration. A glue with a setup but no per-frame
    code gets an empty tick: the generated GameScene already drives every
    scene-level system each frame."""
    has_setup = re.search(r"export\s+(?:async\s+)?function\s+setup\b|export\s*\{[^}]*\bsetup\b", glue_src)
    has_tick = re.search(r"export\s+function\s+tick\b|export\s*\{[^}]*\btick\b", glue_src)
    if has_setup and has_tick:
        return glue_src
    fns = re.findall(r"(?:export\s+)?(?:async\s+)?function\s+(\w+)\s*\(\s*(\w+)\s*(?::[^,)]*)?", glue_src)
    fns += re.findall(r"(?:export\s+)?const\s+(\w+)\s*=\s*(?:async\s*)?\(\s*(\w+)\s*(?::[^,)=]*)?", glue_src)
    names = list(dict.fromkeys(n for n, a in fns))

    def pick(rx, exact):
        c = [n for n in names if rx.match(n) and n not in ("setup", "tick")]
        if len(c) > 1:
            c = [n for n in c if n in exact] or c[:0]
        return c[0] if len(c) == 1 else None

    init = pick(_INIT_NAMES, ("init", "initialize", "start", "create", "setupGame", "initGame"))
    tick = pick(_TICK_NAMES, ("update", "tick", "step", "frame", "loop", "updateGame"))
    add = ""
    if not has_setup and init:
        add += f"\nexport async function setup(ctx: GameContext): Promise<void> {{ await {init}(ctx); }}\n"
    if not has_tick and tick:
        add += f"\nexport function tick(ctx: GameContext, time: number, delta: number): void {{ {tick}(ctx, time, delta); }}\n"
    elif not has_tick and (has_setup or init):
        add += "\nexport function tick(_ctx: GameContext, _time: number, _delta: number): void {}\n"
    return glue_src + add if add else glue_src


def systems_exports(systems_src: str) -> set[str]:
    """Every name './systems' exports: `export { A, B }`, `export { X } from`, `export type { T }`,
    `export interface/const/class/function/type`."""
    names: set[str] = set()
    for body in re.findall(r"export\s+(?:type\s+)?\{([^}]*)\}", systems_src):
        for part in body.split(","):
            part = part.strip()
            if part:
                names.add(re.split(r"\s+as\s+", part)[-1].strip())
    names |= set(re.findall(
        r"export\s+(?:declare\s+)?(?:abstract\s+)?(?:interface|class|function|const|let|type|enum)\s+(\w+)", systems_src))
    return names


def repair_glue_imports(glue_src: str, systems_src: str, glue_dir: Path) -> tuple[str, int]:
    """Repoint glue.ts imports of files that do not exist to './systems' when every imported name
    is one systems.ts exports. Returns (new source, statements rewritten).

    Observed (383a1b95 Missile Command): the model imported City, Missile and the *_CONSTANTS from
    './components/city' and './systems/ammo/constants' across regens although './systems' exports
    them all; the right specifier is known, so fix it instead of burning regens."""
    exported = systems_exports(systems_src)
    if not exported:
        return glue_src, 0
    fixed = 0

    def exists(spec: str) -> bool:
        base = (glue_dir / spec)
        stem = re.sub(r"\.(?:js|ts|mjs)$", "", str(base))
        return any(Path(p).is_file() for p in (
            str(base), stem + ".ts", stem + ".js", stem + "/index.ts", stem + "/index.js"))

    def sub(m: "re.Match") -> str:
        nonlocal fixed
        spec = m.group(3)
        if spec in ("./systems", "../systems") or exists(spec):
            return m.group(0)
        bare = [n.strip().replace("type ", "").split(" as ")[0].strip()
                for n in m.group(2).split(",") if n.strip()]
        if not bare or not all(b in exported for b in bare):
            return m.group(0)
        fixed += 1
        return f"import {m.group(1) or ''}{{{m.group(2)}}} from './systems';"

    out = re.sub(r"""import\s+(type\s+)?\{([^}]*)\}\s+from\s+["'](\.{1,2}/[^"']+)["'];?""", sub, glue_src)
    return out, fixed


def shim_missing_names(glue_src: str, systems_src: str) -> tuple[str, list[str]]:
    """Names glue.ts imports from './systems' that systems.ts does not export get a local stand-in instead of a failed build.
    Returns (new source, the names shimmed).

    Observed (6654a559 Pirate Tactics Grid, ec54909a Candy Plinko): the glue imported an invented game class
    (`BattleSystem`, `CandyPlinko`) from './systems' on every regen, three re-arm rounds in a row, and the build died
    with no game at all. The model was told the exact exports each time and did not use them, so a repeat is not
    going to fix itself. The stand-in is an empty class (and type): the game boots, the glue's own fallbacks
    (`ctx.sys.battleSystem ?? new BattleSystem(scene)`) run, and the play gate and the judge decide whether it plays."""
    exported = systems_exports(systems_src)
    if not exported:
        return glue_src, []
    missing: list[str] = []

    def sub(m: "re.Match") -> str:
        keep = []
        for part in m.group(2).split(","):
            part = part.strip()
            if not part:
                continue
            name = part.replace("type ", "").split(" as ")[-1].strip()
            src = part.replace("type ", "").split(" as ")[0].strip()
            if src in exported:
                keep.append(part)
            elif name not in missing:
                missing.append(name)
        if len(keep) == len([p for p in m.group(2).split(",") if p.strip()]):
            return m.group(0)
        return f"import {m.group(1) or ''}{{ {', '.join(keep)} }} from '{m.group(3)}';" if keep else ""

    out = re.sub(r"""import\s+(type\s+)?\{([^}]*)\}\s+from\s+["'](\./systems|\.\./systems)["'];?""", sub, glue_src)
    if not missing:
        return glue_src, []
    shims = "\n".join(
        f"// stand-in: './systems' does not export {n}\ntype {n} = any;\nconst {n}: any = class {{ constructor(..._a: any[]) {{}} }};"
        for n in missing)
    last = 0
    for m in re.finditer(r"^import[^;]*;[ \t]*$", out, re.M):
        last = m.end()
    return out[:last] + "\n" + shims + out[last:], missing


def guard_unknown_calls(glue_src: str, cat: list[dict]) -> tuple[str, int]:
    """Make statement-level calls to methods a generated system does not have optional (`a.b()` ->
    `a.b?.()`). Returns (new source, calls guarded).

    Observed (cccc46db Cooking Visual Novel): the glue called ctx.sys.soundHandlers.playCorrectAnswer()
    and playIncorrectAnswer(), which do not exist, on every regen. A fire-and-forget call to a missing
    method is a missing effect, not a crash worth three regens; one whose value is used stays a defect."""
    by_sys = {_camel(c["name"]): c for c in cat if c["kind"] == "auto" and not c.get("base")}
    guarded = 0
    for sysn, c in by_sys.items():
        have = {m.split("(")[0].replace("get ", "").strip() for m in c.get("methods", [])}
        have |= set(c.get("private_members", [])) | {"constructor", "toString"}
        # The system itself, or a local alias of it (`const im = ctx.sys.inputManager`).
        names = [r"ctx\.sys\." + re.escape(sysn)] + [
            re.escape(a) for a in re.findall(
                r"(?:const|let|var)\s+(\w+)\s*=\s*ctx\.sys\." + re.escape(sysn) + r"\s*;", glue_src)]
        pat = re.compile(r"(^[ \t]*(?:await\s+)?(?:" + "|".join(names) + r")\.)(\w+)(\s*\()", re.M)

        def sub(m: "re.Match") -> str:
            nonlocal guarded
            if m.group(2) in have:
                return m.group(0)
            guarded += 1
            return f"{m.group(1)}{m.group(2)}?.("

        glue_src = pat.sub(sub, glue_src)
    return glue_src, guarded


def glue_defect(glue_src: str, cat: list[dict], systems_src: str = "") -> Optional[str]:
    """UNWIRED check for the generated layout: the glue must build the
    classes only it can build, and must not bypass ./systems."""
    if not glue_src.strip():
        return f"UNWIRED_INTEGRATION: {GLUE_REL} is missing; emit it (setup + tick)."
    problems = []
    if not re.search(r"export\s+(?:async\s+)?function\s+setup\b", glue_src):
        problems.append("it does not export `setup(ctx)`")
    if not re.search(r"export\s+function\s+tick\b", glue_src):
        problems.append("it does not export `tick(ctx, time, delta)`")
    # Units ship helpers, alternatives and other screens' UI next to the core
    # classes (e809757d: MenuUI; 27193399: SeededRng, AnalyticsPlugin, two deck
    # systems). Demanding every one in GameScene looped the regen 12 times; an
    # unused class is dead code, and missing gameplay is the play gate's call.
    # The glue must wire at least one core class, never through a cast alias.
    core = [c for c in cat if c["kind"] == "manual" and not _OTHER_SCREEN_UI.search(c["name"])]
    built = [c for c in core if re.search(r"\bnew\s+" + c["name"] + r"\s*\(", glue_src)]
    uses_sys = re.search(r"\bctx\.sys\.\w+", glue_src)
    if core and not built and not uses_sys:
        problems.append("it wires none of the gameplay classes — construct the ones this game needs "
                        "(" + "; ".join(c["ctor"] for c in core[:6]) + ")")
    for c in core:
        alias = re.search(r"(\w+)\s*=\s*" + c["name"] + r"\s+as\b", glue_src)
        if alias:
            # 45777d31: `const Controller = PlayerController as unknown as new
            # (...args: any[]) => any` hid the call from every signature check.
            problems.append(f"it aliases {c['name']} as {alias.group(1)}; call "
                            f"`new {c['name']}(...)` directly, never through a cast alias")
    # runtime loads only: `import('./systems').Foo` in a type position is
    # erased by esbuild (b94f98b3 was regenerated for one).
    if re.search(r"\bawait\s+import\s*\(|\bimport\s*\([^)]*\)\s*(?:\.then\b|;|,|\))|=\s*import\s*\(", glue_src):
        problems.append("it uses a dynamic `import(...)` — import everything statically at the top "
                        "(`import { ... } from './systems'`)")
    if systems_src:
        have = systems_exports(systems_src)
        asked = []
        for body in re.findall(r"import\s+(?:type\s+)?\{([^}]*)\}\s*from\s*['\"]\./systems(?:\.js)?['\"]", glue_src):
            asked += [re.split(r"\s+as\s+", x.strip().replace("type ", "", 1))[0].strip() for x in body.split(",") if x.strip()]
        invented = sorted({n for n in asked if n not in have})
        if invented:
            # 6 of the last swarm integration_pass failures imported classes no sibling unit wrote
            # (PlayerController, EnergyManager, CITY_CONSTANTS...); the model repeated it every round.
            def _near(n: str) -> str:
                # Same kind of name only: a class suggests classes, a CONSTANT suggests constants.
                kind = (lambda x: x.isupper() or "_" in x)
                pool = [h for h in have if kind(h) == kind(n) and not h.startswith(("create", "is"))]
                words = [w.lower() for w in re.findall(r"[A-Z][a-z0-9]+|[A-Z]+(?![a-z])", n) if len(w) > 2]
                words = [w for w in words if w not in ("system", "manager", "handler", "controller", "display", "utils", "ui")]
                cand = [h for h in sorted(pool) if any(w in h.lower() for w in words)][:3]
                return f"{n} (nearest real: {', '.join(cand)})" if cand else n
            problems.append("it imports " + ", ".join(_near(n) for n in invented) + " from './systems', which exports "
                            "none of them. Import only these: " + ", ".join(sorted(have)) + ". If the game needs "
                            "something that is not listed, write that logic inline in glue.ts instead of importing it")
    shapes = len(re.findall(r"\.add\.(?:rectangle|circle|ellipse|triangle|polygon|star)\s*\(|"
                            r"generateTexture\s*\(", glue_src))
    if shapes >= 2:
        problems.append(f"it draws {shapes} placeholder shape(s) (add.rectangle/circle/generateTexture) — "
                        f"every entity must use a loaded texture key (physics.add.sprite/staticGroup.create "
                        f"with a catalog key)")
    for var in re.findall(r"(\w+)\s*=\s*[\w.!]*\.add\.(?:image|staticImage)\s*\(", glue_src):
        if re.search(r"\b" + var + r"\s*\.\s*play\s*\(", glue_src):
            problems.append(f"it calls {var}.play() but {var} is an Image (no animations) — "
                            f"create it with physics.add.sprite/staticSprite instead")
    for c in cat:
        if c["kind"] != "manual" or not c.get("opts_required"):
            continue
        for m in re.finditer(r"\bnew\s+" + c["name"] + r"\s*\(([^;]*)", glue_src):
            lit = _top_object(m.group(1))
            if lit:
                missing = [f for f in c["opts_required"] if not re.search(r"\b" + f + r"\b", lit)]
                if missing:
                    problems.append(f"new {c['name']}(...) omits option(s) {', '.join(missing)} that its "
                                    f"constructor reads without a default ({c['ctor']}; reads "
                                    f"{', '.join(c['opts_required'])})")
    for c in cat:
        if c["kind"] not in ("manual", "auto") or not c.get("own_sprite_keys"):
            continue
        dup = [k for k in c["own_sprite_keys"]
               if re.search(r"physics\.add\.sprite\s*\([^)]*['\"`]" + re.escape(k) + r"['\"`]", glue_src)]
        if dup:
            problems.append(f"it creates a sprite with {', '.join(dup)} although {c['name']} already "
                            f"creates that sprite itself — use its .sprite instead of a second one")
    public = {m.split("(")[0].replace("get ", "") for c in cat for m in c.get("methods", [])}
    common = {"scene", "sprite", "body", "x", "y", "config", "events", "player", "state", "group",
              "active", "visible", "width", "height", "data", "id", "name", "key", "type", "score"}
    # Only accesses on a receiver that holds a sibling instance count (3dbf46ac:
    # the glue's own `w.lives` counter was flagged as Hud's private `lives`).
    by_name = {c["name"]: c for c in cat}
    by_sys = {_camel(c["name"]): c for c in cat if c["kind"] == "auto"}
    recv = {}
    for lhs, cls in re.findall(r"([\w.]+)\s*=\s*new\s+([A-Z]\w*)\s*\(", glue_src):
        if cls in by_name:
            recv[lhs] = by_name[cls]
    for lhs, sysn in re.findall(r"([\w.]+)\s*=\s*ctx\.sys\.(\w+)", glue_src):
        if sysn in by_sys:
            recv[lhs] = by_sys[sysn]
    for sysn, c in by_sys.items():
        recv[f"ctx.sys.{sysn}"] = c
    used = []
    for r_expr, c in recv.items():
        for mname in c.get("private_members", []):
            if mname in public or mname in common:
                continue
            if re.search(re.escape(r_expr) + r"\??\.\s*" + mname + r"\b", glue_src):
                used.append((mname, c["name"]))
    used = sorted(set(used))
    # Arity: calls on sibling instances must pass every required argument
    # (3dbf46ac: movement.update(controls, delta) against
    # update(body, controls, time, stunned, world) threw on body.blocked).
    arity = []
    for r_expr, c in recv.items():
        sigs = {}
        for m in c.get("methods", []):
            if m.startswith("get ") or "(" not in m:
                continue
            nm, rest = m.split("(", 1)
            ps = _split_params(rest.split(")", 1)[0]) if rest.split(")", 1)[0].strip() else []
            sigs[nm] = (sum(1 for x in ps if "?" not in x.split(":")[0] and "=" not in x
                            and not x.strip().startswith("...")), m.split("  /*")[0])
        for mm in re.finditer(re.escape(r_expr) + r"\??\.\s*(\w+)\s*\(", glue_src):
            nm = mm.group(1)
            if nm not in sigs:
                continue
            i, depth, start = mm.end(), 1, mm.end()
            while i < len(glue_src) and depth:
                depth += {"(": 1, ")": -1}.get(glue_src[i], 0)
                i += 1
            args = glue_src[start:i - 1].strip()
            n = len(_split_params(args)) if args else 0
            if n < sigs[nm][0]:
                arity.append(f"{r_expr}.{nm}(...) passes {n} argument(s); {c['name']}.{sigs[nm][1]} needs {sigs[nm][0]}")
    # Calls to methods the class does not have (2c0250a2: level.getCurrentRoom() is not a function
    # threw in glue.setup and three repair rounds never found a class that has it). A class with a
    # base class inherits methods the scan cannot see, so those are skipped.
    unknown = []
    for r_expr, c in recv.items():
        if c.get("base"):
            continue
        have = {m.split("(")[0].replace("get ", "").strip() for m in c.get("methods", [])}
        have |= set(c.get("private_members", [])) | {"constructor", "toString"}
        for mm in re.finditer(re.escape(r_expr) + r"\??\.\s*(\w+)\s*\(", glue_src):
            nm = mm.group(1)
            if nm not in have:
                unknown.append(f"{r_expr}.{nm}() (public: "
                               + ", ".join(sorted(m.split("(")[0] for m in c.get("methods", []) if not m.startswith("get ")))[:140]
                               + ")")
    if unknown:
        problems.append("it calls method(s) that the class does not have: " + "; ".join(sorted(set(unknown))[:4]))
    if arity:
        problems.append("it calls sibling methods with too few arguments: " + "; ".join(sorted(set(arity))[:4]))
    if used:
        # a80199bd: the glue read CollectibleManager's private `gems` Map as a
        # Phaser Group and threw every frame.
        problems.append("it reads private member(s) " + ", ".join(f"{c}.{n}" for n, c in used)
                        + " — use only the listed public methods, getters and constructor callbacks")
    huds = [c["name"] for c in cat if c.get("hud_api") and c["kind"] == "scene"]
    if huds and re.search(r"\.add\.(?:text|bitmapText)\s*\(", glue_src):
        problems.append(f"it draws its own HUD text although {', '.join(huds)} owns the HUD — "
                        f"update that overlay instead (a80199bd showed two overlapping HUDs)")
    bad = [s for s in re.findall(r"from\s+['\"](\.[^'\"]+)['\"]", glue_src)
           if s not in ("./systems", "./systems.js", "./scenes/GameScene", "./scenes/GameScene.js")]
    if bad:
        problems.append("it imports " + ", ".join(bad) + " — import sibling classes only from './systems'")
    if not problems:
        return None
    return (f"UNWIRED_INTEGRATION: {GLUE_REL} " + "; ".join(problems)
            + ". Only glue.ts is yours; everything else is generated.")
