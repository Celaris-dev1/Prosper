"""
godot_wirer.py — deterministic Godot scene-graph assembly (the Godot merger).

Phaser builds already get a browser boot synthesized by
core/game_system_merger.py (root index.html + bundled main.js + fallback
self-playing boot). Godot had no analog: the builder ships real, coherent
GDScript in per-unit folders, but nothing flat-packs it into a res://-reachable
layout or builds a Main.tscn that actually instantiates gameplay. The old
archive BOOTS (entry points are flat, project.godot -> run/main_scene ->
Main.tscn resolves) but does not PLAY — Main.tscn is a bare Node with only the
Prosper autoload mounted, preload("res://scripts/...") paths dangle, and scripts
that compose children via `$PlayerInput`/`$ScoreLabel` have no tree to resolve.

This module is that missing step. It is a GENERIC, deterministic assembler:

  * discover   — walk units/<unit>/scripts/*.gd; read `extends`, `class_name`,
                 `@onready $Node` child lookups, and preload/load("res://").
  * flat-pack  — copy every script to a root res://scripts/<unit>/<name>.gd and
                 rewrite res:// references so they resolve from the flat root.
  * satisfy    — synthesize shim constant files for any preload("res://...")
                 target no emitted script provides (plumbing fix only; never
                 fabricates gameplay).
  * render     — synthesize res://game_root.gd (a Node2D that instantiates the
                 discovered gameplay components by their real node types) and a
                 res://Main.tscn mounting it.

The root only instantiates node types that exist in the emitted scripts — a
simple one-script build gets the same mechanical rendering as a 14-unit build.
If no emitted script drives gameplay at all, we report NOT_PLAYABLE instead of
fabricating a fake scene. The result lands in the on-disk units/ tree so the
completeness gate and a headless Godot run judge the real wired game.
"""
from __future__ import annotations

import json
import os
import re
import shutil
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

# Godot 4 binary used for the headless wiring/parse probe. Discovered in order:
# explicit env override, PATH `godot`, common install dirs. Optional — the wirer
# itself never needs the binary (it writes .gd/.tscn text); only the parse probe
# in the service gate uses it.
GODOT_BIN: Optional[str] = None
for _cand in (
    os.getenv("GODOT_BIN"),
    shutil.which("godot"),
    shutil.which("godot4"),
    "/home/prosper/bin/godot4",
    "/usr/local/bin/godot",
    "/usr/bin/godot",
):
    if _cand and Path(_cand).is_file() and os.access(_cand, os.X_OK):
        GODOT_BIN = _cand
        break

# ──────────────────────────────────────────────────────────────────────────────
# Registry of what to build the tree from.
# ──────────────────────────────────────────────────────────────────────────────

_CLASS_NAME_RE = re.compile(r"^\s*class_name\s+(\w+)", re.MULTILINE)
_EXTENDS_RE = re.compile(r"^\s*extends\s+([A-Za-z_]\w*)", re.MULTILINE)
_ONREADY_NODE_RE = re.compile(
    r"@onready\s+var\s+(\w+)\s*:\s*(\w+)\s*=\s*\$([A-Za-z0-9_/]+)"
)
# Bare `$NodeName` references (no @onready annotation) the script still needs on
# disk — e.g. `$CollisionShape2D.shape = ...`. The type is unknown, so we record
# it with a Null/None type and map it to a plain Node placeholder at render time.
_BARE_NODE_RE = re.compile(r"(?<!\.)\$([A-Za-z]\w*)\b")
_RES_RE = re.compile(r"\b(?:preload|load)\s*\(\s*\"res://([^\"]+)\"\s*\)")
_DRIVER_RE = re.compile(
    r"func\s+(_process|_physics_process)\b|move_and_slide\(\)|add_child\(|queue_free\(\)"
)

# base class -> Godot node type used when instantiating a script.
_NODE_BASE = {
    "Node": "Node", "Node2D": "Node2D", "Node3D": "Node3D",
    "CanvasItem": "CanvasItem", "Control": "Control", "CanvasLayer": "CanvasLayer",
    "CharacterBody2D": "CharacterBody2D", "RigidBody2D": "RigidBody2D",
    "Area2D": "Area2D", "StaticBody2D": "StaticBody2D",
    "Sprite2D": "Sprite2D", "Label": "Label", "ProgressBar": "ProgressBar",
    "Timer": "Timer", "AudioStreamPlayer": "AudioStreamPlayer",
    "CharacterBody3D": "CharacterBody3D", "RigidBody3D": "RigidBody3D", "StaticBody3D": "StaticBody3D",
    "Area3D": "Area3D", "VehicleBody3D": "VehicleBody3D", "Camera3D": "Camera3D", "Marker3D": "Marker3D",
    "MeshInstance3D": "MeshInstance3D", "DirectionalLight3D": "DirectionalLight3D", "OmniLight3D": "OmniLight3D",
    "SpotLight3D": "SpotLight3D", "Sprite3D": "Sprite3D", "Label3D": "Label3D",
}

# className -> the res:// of the script that declares it (for cross-unit refs).
class _Script:
    def __init__(self, path: Path, src: str, unit: str):
        self.path = path            # original filesystem path
        self.unit = unit            # owning unit dir id
        self.src = src
        self.stem = path.stem
        self.name = f"res://scripts/{unit}/{path.relative_to(unit if False else path.parent)}" if False else None
        # resolved lazily
        self.flat_rel = f"{unit}/{path.name}"
        self.res_path = f"res://scripts/{self.flat_rel}"
        self.extends = (_EXTENDS_RE.search(src).group(1) if _EXTENDS_RE.search(src) else None)
        self.class_name = (_CLASS_NAME_RE.search(src).group(1) if _CLASS_NAME_RE.search(src) else None)
        self.lookups: List[Tuple[Optional[str], str, str]] = list(_ONREADY_NODE_RE.findall(src))
        # Merge bare `$Node` refs (no @onready, or on a separate line) so the
        # renderer instantiates them as plain Nodes. Dedup by node path.
        _seen = {n for _, _, n in self.lookups}
        for _n in _BARE_NODE_RE.findall(src):
            if _n not in _seen:
                self.lookups.append((None, "Node", _n))
                _seen.add(_n)
        self.is_driver = bool(_DRIVER_RE.search(src))


def _strip_markdown(text: str) -> str:
    text = text.strip()
    if text.startswith("```"):
        lines = text.splitlines()
        end = len(lines) - 1
        while end > 0 and not lines[end].strip().startswith("```"):
            end -= 1
        text = "\n".join(lines[1:end]).strip()
    return text


def derive_manifest(units_dir: Path) -> Dict[str, Any]:
    """Inventory the emitted Godot units -> a declared assembly manifest.

    This is the Godot analog of scenes.json: a scene inventory the renderer
    files and the wiring gate validates. It NEVER invents units or scripts — it
    inventories what is on disk.
    """
    units: Dict[str, Any] = {}
    scripts: List[Dict[str, Any]] = []
    if not units_dir or not units_dir.is_dir():
        return {"schema": "prosper/godot-assembly/v1", "units": {}, "scripts": []}

    for sub in sorted(units_dir.iterdir()):
        # scripts/, scenes/ and assets/ are the assembler's OWN output. Treating them as units
        # re-discovered the flat-packed scripts on the next gate round and packed them again
        # (scripts/scripts/...), declaring every class_name twice.
        if not sub.is_dir() or sub.name in ("__pycache__", "scripts", "scenes", "assets") \
                or sub.name.startswith("."):
            continue
        script_dir = sub / "scripts"
        # LLM-emitted units ship scripts FLAT in the unit root (e.g.
        # core_gameplay/player.gd) about as often as under scripts/. The
        # previous scripts/-only read made those units invisible to the
        # manifest -> "no units" -> NOT_PLAYABLE -> endless regen loop.
        # Accept the scripts/ dir when present, else the unit root itself.
        if not script_dir.is_dir():
            script_dir = sub
        unit_scripts: List[_Script] = []
        for gd in sorted(script_dir.rglob("*.gd")):
            try:
                src = _strip_markdown(gd.read_text(encoding="utf-8", errors="replace"))
            except Exception:
                continue
            unit_scripts.append(_Script(gd, src, sub.name))
            scripts.append({
                "name": gd.stem, "unit": sub.name,
                "rel": gd.relative_to(units_dir).as_posix(),
                "extends": (_EXTENDS_RE.search(src).group(1)
                            if _EXTENDS_RE.search(src) else None),
                "class_name": (_CLASS_NAME_RE.search(src).group(1)
                               if _CLASS_NAME_RE.search(src) else None),
            })
        units[sub.name] = {
            "scripts": unit_scripts,
            "script_count": len(unit_scripts),
            "drivers": [s.stem for s in unit_scripts if s.is_driver],
            "classes": [s.class_name for s in unit_scripts if s.class_name],
        }
    return {"schema": "prosper/godot-assembly/v1", "units": units, "scripts": scripts}


# ──────────────────────────────────────────────────────────────────────────────
# Flat-pack + preload rewrite.
# ──────────────────────────────────────────────────────────────────────────────

def _flat_pack(scripts_root: Path, units: Dict[str, Any]) -> None:
    """Copy unit scripts to res://scripts/<unit>/<name>.gd and translate res://
    references inside them to match the flat layout.

    The flat layout is the ONLY res:// guarantee we own. A preload written in a
    per-unit script pointing at res://scripts/<name>.gd is ambiguous about which
    unit it meant; here we resolve it to the flat path of the script that
    owns that class_name (or that exact filename) so it compiles.
    """
    scripts_root.mkdir(parents=True, exist_ok=True)
    # class_name -> flat res path, and filename -> flat res path
    by_class: Dict[str, str] = {}
    by_name: Dict[str, str] = {}
    touched: List[Path] = []
    for uid, uni in units.items():
        for s in uni["scripts"]:
            by_name[s.stem] = s.res_path
            if s.class_name:
                by_class[s.class_name] = s.res_path
            dst = scripts_root / s.flat_rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_text(s.src, encoding="utf-8")
            touched.append(dst)

    # Rewrite res:// references inside flat-packed scripts so they resolve
    # under the flat layout. Any res://scripts/... or bare res://name.gd is
    # mapped to the flat path of the script owning that class_name/filename.
    for dst in touched:
        src = dst.read_text(encoding="utf-8", errors="replace")
        def _sub(m):
            res = m.group(1)
            stem = res.rsplit("/", 1)[-1][:-3] if res.endswith(".gd") else ""
            target = by_class.get(stem) or by_name.get(stem)
            if target:
                # `target` is already a full res:// path; m.group(1) was the
                # path AFTER the res:// prefix, so use `target` verbatim.
                kind = "preload" if m.group(0).startswith("preload") else "load"
                return f'{kind}("{target}")'
            return m.group(0)
        rewritten = _RES_RE.sub(_sub, src)
        if rewritten != src:
            dst.write_text(rewritten, encoding="utf-8")


# ──────────────────────────────────────────────────────────────────────────────
# Satisfy dangling preloads with shims.
# ──────────────────────────────────────────────────────────────────────────────

def _satisfy_dangling(scripts_root: Path, units: Dict[str, Any]) -> None:
    """Create a shim at res://scripts/<name>.gd for any res:// preload no
    emitted script provides, so the referencing script compiles.

    Plumbing only — a shim is a const-carrying RefCounted, never a gameplay
    script, and never masks a missing DRIVER (the gate reports NOT_PLAYABLE
    when no driver exists).
    """
    wanted: Dict[str, str] = {}
    for uid, uni in units.items():
        for s in uni["scripts"]:
            for m in _RES_RE.finditer(s.src):
                if m.group(1).endswith(".gd"):
                    wanted.setdefault(m.group(1), s.res_path)
    for res, origin in wanted.items():
        name = res.rsplit("/", 1)[-1]
        if (scripts_root / name).exists() or list(scripts_root.rglob(name)):
            continue
        const_name = name[:-3].replace("_", "").title()
        if not const_name:
            continue
        shim = scripts_root / name
        shim.parent.mkdir(parents=True, exist_ok=True)
        shim.write_text(
            "# Auto-synthesized by godot_wirer to satisfy a dangling res:// preload.\n"
            f"# Originated at res://{res} but no emitted script provides it.\n"
            "extends RefCounted\n"
            f"class_name {const_name}\n"
            "\n"
            "# Constant namespace only; no gameplay logic ever lives here.\n",
            encoding="utf-8",
        )


# ──────────────────────────────────────────────────────────────────────────────
# Main entry point.
# ──────────────────────────────────────────────────────────────────────────────

def assemble_godot(units_dir: Path, platform: str = "", write=True,
                   required_scenes: Optional[Dict[str, str]] = None,
                   dimension: str = "2d") -> Dict[str, Any]:
    """Flat-pack + wire an approved Godot units tree into a playable archive.

    Mutates ``units_dir`` (writes res://scripts/, game_root.gd, Main.tscn) so
    the completeness gate and a headless Godot run judge the real wired game.
    Returns a small report dict with status WIRED or NOT_PLAYABLE+reason.
    """
    report: Dict[str, Any] = {
        "schema": "prosper/godot-assembly/v1",
        "status": "NOT_PLAYABLE", "reason": None,
        "wired_units": 0, "flat_packed": 0, "synthesized": [],
    }
    if not units_dir or not units_dir.is_dir():
        report["reason"] = "no units dir"
        return report
    if not (units_dir / "project.godot").is_file() and not list(units_dir.rglob("*.tscn")):
        report["reason"] = "no Godot entry points"
        return report

    manifest = derive_manifest(units_dir)
    units = manifest["units"]
    if not units:
        report["reason"] = "no units"
        return report

    scripts_root = units_dir / "scripts"

    drivers = [s for u in units.values() for s in u["scripts"] if s.is_driver]
    if not drivers:
        report["reason"] = "no gameplay driver (no _process/_physics/move/spawn)"
        return report

    # Build the class->res map BEFORE injection but AFTER we have guaranteed the
    # constants get global class_names (the *authored* constants files often lack
    # them; we inject them first so their names resolve as globals).
    _flat_pack(scripts_root, units)
    _satisfy_dangling(scripts_root, units)
    _promote_assets(units_dir)
    _ensure_icon(units_dir)
    _convert_gifs(units_dir)
    _promote_scenes(units_dir, required=set(required_scenes or ()))
    from core import godot_scenes as _gs
    report["scenes_fixed"] = _gs.fix_tree(units_dir)
    report["scenes_synthesized"] = _gs.ensure_required_scenes(units_dir, required_scenes or {}, dimension=dimension)
    report["scene_defects"] = _gs.lint_tree(units_dir)
    _ensure_constant_classes(scripts_root)
    class_map = _build_class_map_from_disk(scripts_root)
    _inject_const_bindings(scripts_root, class_map)
    report["inference_relaxed"] = _gs.relax_untyped_inference(units_dir)
    report["singletons_promoted"] = _gs.promote_singleton_classes(units_dir)
    register_autoloads(units_dir)
    report["signal_buses"] = _gs.synthesize_signal_buses(units_dir)
    if report["signal_buses"]:
        register_autoloads(units_dir)
    report["signals_added"] = _gs.complete_signal_buses(units_dir)
    report["class_names_inferred"] = _gs.infer_class_names(units_dir)
    report["autoload_defects"] = _gs.lint_autoloads(units_dir)
    report["godot3_defects"] = _gs.lint_godot3(units_dir)
    _ensure_input_map(units_dir)
    synthesized = _render_root(units_dir, scripts_root, units, required=list(required_scenes or ()),
                               dimension=dimension)
    _hide_unit_sources(units_dir)
    report["status"] = "WIRED"
    report["dimension"] = dimension
    report["wired_units"] = len([u for u in units.values() if u["script_count"] > 0])
    report["flat_packed"] = sum(len(u["scripts"]) for u in units.values())
    report["synthesized"] = synthesized
    report["drivers"] = sorted({s.stem for u in units.values() for s in u["scripts"] if s.is_driver})
    return report


# ──────────────────────────────────────────────────────────────────────────────
# Register constant scripts as global class_name (so bare CONST references work).
# ──────────────────────────────────────────────────────────────────────────────

def _ensure_constant_classes(scripts_root: Path) -> None:
    """Give every *_constants.gd a class_name so authored scripts can reference
    them as bare globals (PlayerConstants.ACCELERATION, EnemyConstants.X, ...).

    The LLM splits constants into their own file but frequently omits the
    `class_name` that globalizes it. Bare references then fail to resolve, and
    Godot's project-wide class cache (built on import) has no entry. Injecting a
    deterministic PascalCase class_name from the filename converges the archive:
    player_constants.gd -> PlayerConstants, enemy_constants.gd -> EnemyConstants.

    This is a MECHANICAL plumbing fix (the file already holds the referenced
    members); it never invents gameplay. Files that already declare their own
    class_name are left untouched.
    """
    if not scripts_root.is_dir():
        return
    for gd in scripts_root.rglob("*.gd"):
        if not gd.stem.endswith("_constants"):
            continue
        try:
            src = gd.read_text(encoding="utf-8", errors="replace")
        except Exception:
            continue
        if re.search(r"^\s*class_name\s+", src, re.MULTILINE):
            continue
        cls = _pascal(gd.stem)
        if not cls:
            continue
        # Insert the class_name line after the extends line.
        lines = src.split("\n")
        insert_at = 0
        for i, ln in enumerate(lines):
            if ln.strip().startswith("extends "):
                insert_at = i + 1
                break
        lines.insert(insert_at, f"class_name {cls}")
        gd.write_text("\n".join(lines), encoding="utf-8")


def _pascal(stem: str) -> str:
    parts = re.split(r"[_\- ]+", stem.lstrip("_"))
    cls = "".join(p[:1].upper() + p[1:] for p in parts if p)
    return cls


# ──────────────────────────────────────────────────────────────────────────────
# Bind bare class references via per-file const preload (no import-cache needed).
# ──────────────────────────────────────────────────────────────────────────────
# Godot resolves bare global class identifiers (PlayerConstants, Enemy, Player
# type annotations) through the project-wide script-class cache, which is built
# by the editor/--import and does NOT exist on the shipped ZIP. To make the
# archive playable entirely self-contained, rewrite each script that references
# a class it does not itself declare to bind it with `const NAME = preload(...)`
# at the top. A preloaded script const resolves at parse time AND doubles as the
# type: `@onready var _input: Player = $PlayerInput` becomes valid once
# `const Player = preload(...)` exists in scope, and `@export var t: EnemyConstants`
# compiles against the preloaded constants script.

class _ClassMap_(Dict[str, str]):
    pass


def _build_class_map_from_disk(scripts_root: Path) -> Dict[str, str]:
    """class_name -> flat res:// path, scanned from the assembled scripts tree.

    Reads exactly what Godot will compile so injected class_names (constants
    files we globalized) are included. PlayerConstants.gd -> PlayerConstants,
    enemy.gd -> Enemy, etc.
    """
    m: Dict[str, str] = {}
    if not scripts_root.is_dir():
        return m
    for gd in scripts_root.rglob("*.gd"):
        try:
            src = gd.read_text(encoding="utf-8", errors="replace")
        except Exception:
            continue
        cm = _CLASS_NAME_RE.search(src)
        if cm:
            rel = gd.relative_to(scripts_root.parent).as_posix()
            m[cm.group(1)] = f"res://{rel}"
    return m


# word boundary, uppercase or Pascal start (avoid matching res:// tokens/strings)
_CLASS_TOKEN = re.compile(r"(?<![A-Za-z0-9_./:])([A-Z][A-Za-z0-9_]*)\b")


def _strip_class_name(target_path: Path) -> None:
    """Remove `class_name X` from a script so its const-bound name is the sole
    binding (avoids "Class X hides a global script class")."""
    if not target_path or not target_path.is_file():
        return
    try:
        src = target_path.read_text(encoding="utf-8", errors="replace")
    except Exception:
        return
    stripped = re.sub(r"^\s*class_name\s+\w+.*$\n?", "", src, flags=re.MULTILINE)
    if stripped != src:
        target_path.write_text(stripped, encoding="utf-8")


def _declares_or_preloads(src: str, cls: str) -> bool:
    if re.search(r"^\s*class_name\s+" + re.escape(cls) + r"\b", src, re.MULTILINE):
        return True
    # already declared under that name: `const X = preload(..)`, `const X := preload(..)`,
    # `const X: Script = preload(..)`, or any var/enum/class of the same name. Injecting a second
    # `const X` gave "Constant X has the same name as a previously declared constant".
    if re.search(r"^\s*(?:const|var|enum|class|signal)\s+" + re.escape(cls) + r"\b", src, re.MULTILINE):
        return True
    return False


def _inject_const_bindings(scripts_root: Path, class_map: Dict[str, str]) -> None:
    """Add `const NAME = preload("res://...")` for every bare class reference,
    and strip the `class_name` from the target so no global shadows the const.

    Why: matching a bare cross-script class requires either Godot's global
    class cache (built by editor/`--import`, NOT present on a shipped ZIP) or a
    const preload to the flat path (self-contained, resolves at parse). We use
    the const preload. If the target ALSO declares `class_name NAME`, Godot
    errors "Class NAME hides a global script class", so we strip that class_name
    (the const binding in the consumer is then the authoritative type). A const-
    preloaded script behaves as its class, so annotations/`new()` still work.
    """
    if not class_map or not scripts_root.is_dir():
        return
    for gd in scripts_root.rglob("*.gd"):
        try:
            src = gd.read_text(encoding="utf-8", errors="replace")
        except Exception:
            continue
        # cap: don't probe classes the file itself declares/preloads or that only
        # appear inside strings/comments (a light heuristic: skip identifiers in
        # double quotes).
        body = src
        needs_dedup: Dict[str, str] = {}
        for m in _CLASS_TOKEN.finditer(body):
            cls = m.group(1)
            if cls not in class_map:
                continue
            if _declares_or_preloads(src, cls):
                continue
            # skip inside a double-quoted string
            if _inside_quoted(body, m.start()):
                continue
            needs_dedup[cls] = class_map[cls]
        if not needs_dedup:
            continue
        # Strip `class_name` from each bound target script so the const binding
        # is authoritative (no "hides a global script class" collision).
        # `res` is res://scripts/<unit>/<name>.gd; the flat file under
        # scripts_root is scripts_root/<unit>/<name>.gd (rel = "scripts/" prefix).
        for cls, res in needs_dedup.items():
            rel = res[len("res://"):]                      # scripts/player_controller/player_input.gd
            rel = rel[len("scripts/"):] if rel.startswith("scripts/") else rel  # player_controller/player_input.gd
            _strip_class_name(scripts_root / Path(rel))
        bindings = ""
        for cls in sorted(needs_dedup):
            bindings += f'const {cls} = preload("{needs_dedup[cls]}")\n'
        # insert after until first "func " or "@" line or after header comments
        lines = src.split("\n")
        idx = 0
        while idx < len(lines) and (
            lines[idx].startswith("#") or lines[idx].strip() == "" or
            lines[idx].startswith("extends ") or lines[idx].startswith("class_name ")
        ):
            idx += 1
        lines.insert(idx, bindings.rstrip("\n"))
        gd.write_text("\n".join(lines), encoding="utf-8")


def _inside_quoted(body: str, pos: int) -> bool:
    """True if character at pos is inside a double-quoted string or a comment."""
    # A class token inside a comment would be a false positive, and inside a
    # double-quoted string it's data, not a reference. Track quote state across
    # the prefix up to pos and flag comments on the same line as the token.
    before = body[:pos]
    line_start = before.rfind("\n") + 1
    in_str = False
    escape = False
    in_comment = False
    for ch in before:
        if in_comment:
            if ch == "\n":
                in_comment = False
            continue
        if in_str:
            if escape:
                escape = False
            elif ch == "\\":
                escape = True
            elif ch == '"':
                in_str = False
        else:
            if ch == '"':
                in_str = True
            elif ch == "#":
                in_comment = True
    line2 = body[line_start:pos]
    if "#" in line2:
        return True
    return in_str


# ──────────────────────────────────────────────────────────────────────────────
# Asset promotion: satisfy res://assets/... references from unit sibling assets.
# ──────────────────────────────────────────────────────────────────────────────

_GIF_LITERAL_RE = re.compile(r'"res://([^"\n]+\.gif)"')
_SCENE_LITERAL_RE = re.compile(r'"res://([^"\n]+\.tscn)"')
_EXT_PATH_RE = re.compile(r'(\[ext_resource\b[^\]\n]*?\bpath=")(res://[^"]+)(")')
_EXT_ANY_RE = re.compile(r'\[ext_resource\b[^\]\n]*\]')
_ATTR_RE = re.compile(r'\b(path|id|type)="([^"]*)"')


_DEFAULT_ICON = (
    '<svg xmlns="http://www.w3.org/2000/svg" width="128" height="128" viewBox="0 0 128 128">'
    '<rect width="128" height="128" rx="24" fill="#0b1020"/>'
    '<circle cx="64" cy="64" r="34" fill="none" stroke="#2fd4ff" stroke-width="8"/>'
    '<circle cx="64" cy="64" r="12" fill="#ff3d8b"/></svg>\n'
)


def _ensure_icon(units_dir: Path) -> None:
    """Godot projects ship res://icon.svg and models preload it (G7: Preload file res://icon.svg does
    not exist). Write a neutral default when no unit shipped one."""
    icon = Path(units_dir) / "icon.svg"
    if not icon.exists():
        icon.write_text(_DEFAULT_ICON, encoding="utf-8")


def _convert_gifs(units_dir: Path) -> int:
    """Godot cannot load .gif as a Texture2D ('No loader found for resource ... Walk_1.gif'), yet the
    asset step picks GIF sprites, so scenes that use them failed to parse and the player never
    appeared. Write a PNG (first frame) next to each GIF, decoded by headless Chromium
    (scripts/gif_to_png.cjs; there is no ffmpeg/PIL here). References are pointed at the PNG by
    _rewrite_scene_refs and the script rewrite. Returns how many PNGs exist afterwards."""
    import os as _os
    import shutil as _sh
    import subprocess as _sp
    assets = units_dir / "assets"
    if not assets.is_dir():
        return 0
    todo = [g for g in sorted(assets.rglob("*.gif")) if not g.with_suffix(".png").exists()]
    if todo and _sh.which("node"):
        env = dict(_os.environ)
        try:
            root = _sp.run(["npm", "root", "-g"], capture_output=True, text=True, timeout=15).stdout.strip()
        except Exception:
            root = ""
        if root:
            env["NODE_PATH"] = root + (_os.pathsep + env["NODE_PATH"] if env.get("NODE_PATH") else "")
        script = Path(__file__).resolve().parent.parent / "scripts" / "gif_to_png.cjs"
        try:
            _sp.run(["node", str(script)] + [str(g) for g in todo], capture_output=True, text=True,
                    timeout=120, env=env)
        except Exception:
            pass
    return sum(1 for g in assets.rglob("*.gif") if g.with_suffix(".png").is_file())


def _promote_scenes(units_dir: Path, required: Optional[set] = None) -> None:
    """Lift every unit-owned .tscn into a root res://scenes/, then rewrite the
    references inside the promoted scenes (and the scripts that load them).

    Units ship scenes wherever they like (`<unit>/scenes/`, or next to their
    scripts in `<unit>/systems/<unit>/`), but the flat layout the assembler owns
    puts scripts at res://scripts/<unit>/ and scenes at res://scenes/. Before this
    step only `<unit>/scenes/` was promoted and no scene's own ext_resource paths
    were rewritten, so every scene pointed at scripts/scenes that no longer existed
    ("[ext_resource] referenced non-existent resource", 'Preload file
    "res://scenes/player.tscn" does not exist'), the regen loop never converged, and
    the instantiated game root ignored the scenes altogether.

    Collision policy: first unit (sorted) wins for a given file name. The
    integration unit's own scenes are skipped: the assembler renders the root scene.
    """
    scenes_root = units_dir / "scenes"
    from core import godot_scenes as _gs
    _gs.drop_fallbacks(units_dir)
    written: set = set()
    for sub in sorted(units_dir.iterdir()):
        if not sub.is_dir() or sub.name in ("__pycache__", "scenes", "scripts", "assets"):
            continue
        # the integration unit's own scenes are skipped (the assembler renders the root scene),
        # except the ones the scene manifest assigns to it: the gameplay scene is its job
        integ = sub.name.startswith("integration")
        for p in sorted(sub.rglob("*.tscn")):
            if "tests" in p.relative_to(sub).parts:
                continue
            if integ and p.stem not in (required or ()):
                continue
            dst = scenes_root / p.name
            dst.parent.mkdir(parents=True, exist_ok=True)
            # first unit wins within ONE pass; a copy promoted in an earlier round is replaced, or a
            # regenerated scene never reached the game (the owner's fix was ignored)
            if p.name not in written:
                dst.write_text(p.read_text(encoding="utf-8", errors="replace"), encoding="utf-8")
                written.add(p.name)
    _rewrite_scene_refs(units_dir)

    # Rewrite res:// scene references in the flat-packed scripts to the promoted location.
    scripts_root = units_dir / "scripts"
    if not scripts_root.is_dir():
        return
    for gd in scripts_root.rglob("*.gd"):
        try:
            src = gd.read_text(encoding="utf-8", errors="replace")
        except Exception:
            continue
        # ANY string literal naming a scene, not just load()/preload() arguments: units keep the
        # path in a const (`const METEOR := "res://scenes/meteors/meteor.tscn"`) and load it later.
        def _tsub(m):
            name = m.group(1).rsplit("/", 1)[-1]
            if (scenes_root / name).is_file():
                return f'"res://scenes/{name}"'
            return m.group(0)
        rewritten = _SCENE_LITERAL_RE.sub(_tsub, src)

        def _gsub(m):
            png = (units_dir / "assets")
            hit = next((f for f in sorted(png.rglob(m.group(1).rsplit("/", 1)[-1][:-4] + ".png"))), None) \
                if png.is_dir() else None
            return f'"res://assets/{hit.relative_to(png).as_posix()}"' if hit else m.group(0)
        rewritten = _GIF_LITERAL_RE.sub(_gsub, rewritten)
        if rewritten != src:
            gd.write_text(rewritten, encoding="utf-8")


def _rewrite_scene_refs(units_dir: Path) -> None:
    """Point every ext_resource in the promoted scenes at where the file now lives:
    scripts -> res://scripts/<unit>/<name>.gd, scenes -> res://scenes/<name>.tscn,
    everything else -> res://assets/... (matched by file name)."""
    scenes_root = units_dir / "scenes"
    if not scenes_root.is_dir():
        return
    scripts_root = units_dir / "scripts"
    assets_root = units_dir / "assets"
    by_gd: Dict[str, str] = {}
    if scripts_root.is_dir():
        for gd in sorted(scripts_root.rglob("*.gd")):
            by_gd.setdefault(gd.name, "res://scripts/" + gd.relative_to(scripts_root).as_posix())
    scenes = {p.name for p in scenes_root.rglob("*.tscn")}
    assets: Dict[str, str] = {}
    if assets_root.is_dir():
        for f in sorted(assets_root.rglob("*")):
            if f.is_file():
                assets.setdefault(f.name, "res://assets/" + f.relative_to(assets_root).as_posix())

    def _sub(m):
        name = m.group(2).rsplit("/", 1)[-1]
        if name.endswith(".gd"):
            target = by_gd.get(name)
        elif name.endswith(".tscn"):
            target = f"res://scenes/{name}" if name in scenes else None
        elif name.endswith(".gif"):
            target = assets.get(name[:-4] + ".png") or assets.get(name)   # PNG made by _convert_gifs
        else:
            target = assets.get(name)
        return m.group(1) + target + m.group(3) if target else m.group(0)

    for scene in scenes_root.rglob("*.tscn"):
        try:
            src = scene.read_text(encoding="utf-8", errors="replace")
        except Exception:
            continue
        out = _EXT_PATH_RE.sub(_sub, src)
        if out != src:
            scene.write_text(out, encoding="utf-8")


def _scene_for_scripts(scenes_root: Path) -> Dict[str, List[str]]:
    """res:// script path -> every res:// scene whose ROOT node carries that script (one controller
    script is often the root of several screens: main_menu.tscn and game_over.tscn)."""
    found: Dict[str, List[str]] = {}
    if not scenes_root.is_dir():
        return found
    for scene in sorted(scenes_root.rglob("*.tscn")):
        try:
            text = scene.read_text(encoding="utf-8", errors="replace")
        except Exception:
            continue
        ids: Dict[str, str] = {}
        for line in _EXT_ANY_RE.findall(text):
            attrs = dict(_ATTR_RE.findall(line))
            if attrs.get("type") == "Script" and attrs.get("id") and attrs.get("path"):
                ids[attrs["id"]] = attrs["path"]
        root_seen = False
        for line in text.splitlines():
            if line.startswith("[node "):
                if root_seen:
                    break            # the root node's block ended without a script
                if " parent=" in line:
                    break
                root_seen = True
                continue
            if root_seen and line.startswith("["):
                break
            m = re.match(r'\s*script\s*=\s*ExtResource\(\s*"([^"]+)"\s*\)', line)
            if root_seen and m and m.group(1) in ids:
                found.setdefault(ids[m.group(1)], []).append(f"res://scenes/{scene.name}")
                break
    return found


def _promote_assets(units_dir: Path) -> None:
    """Lift unit-owned assets (fonts, sprites, audio) into a root res://assets/.

    Unit scripts commonly reference res://assets/fonts/hud_font.ttf while the
    asset lives at units/hud_system/assets/fonts/hud_font.ttf. Promote under
    res://assets/<subdir>/<file> when a unit holds it, so load()/preload of a
    canonical res://assets path resolves against the flat root.
    """
    assets_root = units_dir / "assets"
    for sub in sorted(units_dir.iterdir()):
        if not sub.is_dir() or sub.name == "__pycache__":
            continue
        unit_assets = sub / "assets"
        if not unit_assets.is_dir():
            continue
        for p in sorted(unit_assets.rglob("*")):
            if not p.is_file():
                continue
            rel = p.relative_to(unit_assets)
            dst = assets_root / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            if not dst.exists():
                dst.write_bytes(p.read_bytes())


_INPUT_DEFAULTS = {
    "move_left": [("key", "KEY_A"), ("joy", "JOY_BUTTON_DPAD_LEFT")],
    "move_right": [("key", "KEY_D"), ("joy", "JOY_BUTTON_DPAD_RIGHT")],
    "move_up": [("key", "KEY_W"), ("joy", "JOY_BUTTON_DPAD_UP")],
    "move_down": [("key", "KEY_S"), ("joy", "JOY_BUTTON_DPAD_DOWN")],
    "pause": [("key", "KEY_ESCAPE"), ("joy", "JOY_BUTTON_START")],
}


def _hide_unit_sources(units_dir: Path) -> None:
    """Make Godot ignore the per-unit source trees.

    The assembler COPIES scripts to res://scripts/<unit>/ and scenes to res://scenes/,
    but the originals stay in units/<unit>/... inside the same project. Godot scans the
    whole project, so every `class_name` was declared twice ("Class X hides a global
    script class") and stale scenes/imports were picked up. A `.gdignore` file makes
    Godot skip a directory (and keeps it out of the web export)."""
    keep = {"scripts", "scenes", "assets", "addons", ".godot"}
    for sub in sorted(units_dir.iterdir()):
        if sub.is_dir() and sub.name not in keep and not sub.name.startswith("."):
            try:
                (sub / ".gdignore").write_text("", encoding="utf-8")
            except OSError:
                pass


def main_scene_source(dimension: str = "2d") -> str:
    """Main.tscn that mounts the assembled game root (res://game_root.gd)."""
    world = "Node3D" if dimension == "3d" else "Node2D"
    return (
        "[gd_scene load_steps=3 format=3]\n"
        "\n"
        "[ext_resource type=\"Script\" path=\"res://main.gd\" id=\"1_prosper\"]\n"
        "[ext_resource type=\"Script\" path=\"res://game_root.gd\" id=\"2_root\"]\n"
        "\n"
        "[node name=\"Main\" type=\"Node\"]\n"
        "script = ExtResource(\"1_prosper\")\n"
        "\n"
        f"[node name=\"Game\" type=\"{world}\" parent=\".\"]\n"
        "script = ExtResource(\"2_root\")\n"
        "\n"
    )


def _autoload_script_paths(units_dir: Path) -> set:
    """res:// paths of the scripts the root project.godot registers as autoloads."""
    out: set = set()
    cfg = units_dir / "project.godot"
    if not cfg.is_file():
        return out
    in_auto = False
    for line in cfg.read_text(encoding="utf-8", errors="replace").splitlines():
        st = line.strip()
        if st.startswith("["):
            in_auto = st == "[autoload]"
        elif in_auto:
            m = _AUTOLOAD_ENTRY_RE.match(line)
            if m and m.group(3).endswith(".gd"):
                out.add("res://" + m.group(3))
    return out


def _install_probe(units_dir: Path) -> None:
    """Copy the pipeline-owned state reporter the play gate reads (window.__prosper)."""
    src = Path(__file__).parent / "godot_templates" / "prosper_probe.gd"
    dst = units_dir / "scripts" / "_prosper" / "prosper_probe.gd"
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_text(src.read_text(encoding="utf-8"), encoding="utf-8")


_AUTOLOAD_ENTRY_RE = re.compile(r'^\s*([A-Za-z_]\w*)\s*=\s*"(\*?)res://([^"]+)"\s*$')


def register_autoloads(units_dir: Path) -> List[str]:
    """Give the root project.godot a real [autoload] section.

    Units declare singletons in their own project.godot ([autoload] InputConfig=...,
    checked at boot by project_scaffold/boot.gd), but the root project.godot the
    pipeline writes is a fixed template with no [autoload] section (only a
    `config/autoload/Prosper` line Godot 4 does not read), so every declared
    singleton was dropped. Merge them into the root file, mapping each script to
    where the flat layout put it, and register the Prosper boot script properly.
    Returns the registered autoload names."""
    if not units_dir or not (units_dir / "project.godot").is_file():
        return []
    root = units_dir / "project.godot"
    try:
        text = root.read_text(encoding="utf-8")
    except Exception:
        return []
    scripts_root = units_dir / "scripts"
    by_gd: Dict[str, str] = {}
    if scripts_root.is_dir():
        for gd in sorted(scripts_root.rglob("*.gd")):
            by_gd.setdefault(gd.name, "res://scripts/" + gd.relative_to(scripts_root).as_posix())

    wanted: Dict[str, str] = {}
    _install_probe(units_dir)
    wanted["ProsperProbe"] = "*res://scripts/_prosper/prosper_probe.gd"
    for bus in sorted((units_dir / "scripts" / "_prosper").glob("bus_*.gd")) if (units_dir / "scripts" / "_prosper").is_dir() else []:
        wanted[bus.stem[len("bus_"):]] = f"*res://scripts/_prosper/{bus.name}"
    if (units_dir / "main.gd").is_file():
        wanted["Prosper"] = "*res://main.gd"
    from core import godot_scenes as _gs_sing
    for _n, _p in _gs_sing.promoted_singletons(units_dir).items():
        wanted.setdefault(_n, "*" + _p)
    for sub in sorted(units_dir.iterdir()):
        cfg = sub / "project.godot"
        if not sub.is_dir() or not cfg.is_file() or sub.name.startswith("integration"):
            continue
        in_auto = False
        for line in cfg.read_text(encoding="utf-8", errors="replace").splitlines():
            if line.strip().startswith("["):
                in_auto = line.strip() == "[autoload]"
                continue
            m = _AUTOLOAD_ENTRY_RE.match(line) if in_auto else None
            if not m:
                continue
            name, star, path = m.group(1), m.group(2), m.group(3)
            target = by_gd.get(path.rsplit("/", 1)[-1]) if path.endswith(".gd") else None
            if target:
                wanted.setdefault(name, f"{star or '*'}{target}")
            elif (units_dir / path).is_file():
                wanted.setdefault(name, f"{star or '*'}res://{path}")

    if not wanted:
        return []
    # Drop the unread legacy line; replace an existing [autoload] block IN PLACE (so a second run
    # is byte-identical), otherwise add one before [display] (or at the end).
    block = ["[autoload]", ""] + [f'{k}="{v}"' for k, v in wanted.items()] + [""]
    out: List[str] = []
    skip = False
    placed = False
    for line in text.splitlines():
        st = line.strip()
        if st.startswith("config/autoload/"):
            continue
        if st.startswith("["):
            skip = st == "[autoload]"
            if skip:
                if not placed:
                    out.extend(block)
                    placed = True
                continue
            if st == "[display]" and not placed:
                out.extend(block)
                placed = True
        if skip:
            continue
        out.append(line)
    if not placed:
        out.extend([""] + block)
    root.write_text("\n".join(out).rstrip("\n") + "\n", encoding="utf-8")
    return list(wanted)


_ACTION_USE_RE = re.compile(
    r"""(?:Input\s*\.\s*(?:is_action_pressed|is_action_just_pressed|is_action_just_released|is_action_released|"""
    r"""get_action_strength|get_action_raw_strength)|\bevent\s*\.\s*is_action(?:_pressed|_released)?|"""
    r"""\bis_action(?:_pressed|_released)?)\s*\(\s*["']([A-Za-z_]\w*)["']""")
_AXIS_USE_RE = re.compile(r"""Input\s*\.\s*get_(?:vector|axis)\s*\(([^)]*)\)""")

# Physical keycodes (Godot 4) and mouse buttons for the action names models commonly use. Anything else
# is registered unbound: a missing action is an error on every frame, an unbound one is just inert.
_KEYS = {"move_left": [65, 4194319], "move_right": [68, 4194321], "move_up": [87, 4194320],
         "move_down": [83, 4194322], "pause": [4194305], "jump": [32], "dash": [4194325], "sprint": [4194325],
         "boost": [4194325], "interact": [69], "use": [69], "reload": [82], "crouch": [67], "special": [81],
         "ability": [81], "fire": [74], "shoot": [74], "attack": [74], "primary": [74],
         # 3D movement names models use instead of move_up/move_down (G7: move_forward/move_back had no keys at all)
         "move_forward": [87, 4194320], "move_back": [83, 4194322], "move_backward": [83, 4194322],
         "forward": [87, 4194320], "back": [83, 4194322], "backward": [83, 4194322], "left": [65, 4194319],
         "right": [68, 4194321], "strafe_left": [65, 4194319], "strafe_right": [68, 4194321],
         "ascend": [32], "descend": [4194325]}
_MOUSE = {"fire": 1, "shoot": 1, "attack": 1, "primary": 1, "secondary_fire": 2, "aim": 2, "secondary": 2}
_JOY = {"move_forward": 12, "move_back": 13, "move_left": 14, "move_right": 15, "move_up": 12, "move_down": 13, "pause": 6, "jump": 0, "fire": 2,
        "shoot": 2, "attack": 2, "dash": 5, "interact": 3}


def _input_action_line(action: str) -> str:
    events = []
    for code in _KEYS.get(action, []):
        events.append(
            f"Object(InputEventKey,\"resource_local_to_scene\":false,\"device\":-1,"
            f"\"window_id\":0,\"alt_pressed\":false,\"shift_pressed\":false,"
            f"\"ctrl_pressed\":false,\"meta_pressed\":false,\"pressed\":false,"
            f"\"keycode\":{code},\"physical_keycode\":{code},"
            f"\"key_label\":0,\"unicode\":0,\"location\":0,\"echo\":false,"
            f"\"script\":null)")
    if action in _MOUSE:
        events.append(
            f"Object(InputEventMouseButton,\"resource_local_to_scene\":false,\"device\":-1,"
            f"\"window_id\":0,\"alt_pressed\":false,\"shift_pressed\":false,\"ctrl_pressed\":false,"
            f"\"meta_pressed\":false,\"button_mask\":0,\"position\":Vector2(0, 0),"
            f"\"global_position\":Vector2(0, 0),\"factor\":1.0,\"button_index\":{_MOUSE[action]},"
            f"\"canceled\":false,\"pressed\":true,\"double_click\":false,\"script\":null)")
    if action in _JOY:
        events.append(
            f"Object(InputEventJoypadButton,\"resource_local_to_scene\":false,"
            f"\"device\":-1,\"button_index\":{_JOY[action]},\"pressure\":0.0,"
            f"\"pressed\":false,\"script\":null,\"axis_value\":0.0)")
    return f'{action}={{"deadzone":0.5,"events":[{",".join(events)}]}}\n'


def _used_input_actions(units_dir: Path) -> List[str]:
    """Action names the scripts read, in first-use order, plus the baseline movement/pause set."""
    found: List[str] = ["move_left", "move_right", "move_up", "move_down", "pause"]
    scripts = Path(units_dir) / "scripts"
    for gd in sorted(scripts.rglob("*.gd")) if scripts.is_dir() else []:
        if "_prosper" in gd.parts:
            continue
        try:
            text = gd.read_text(encoding="utf-8", errors="replace")
        except Exception:
            continue
        for name in _ACTION_USE_RE.findall(text):
            found.append(name)
        for args in _AXIS_USE_RE.findall(text):
            found.extend(re.findall(r"""["']([A-Za-z_]\w*)["']""", args))
    out: List[str] = []
    for n in found:
        if n not in out and not n.startswith("ui_"):
            out.append(n)
    return out


def _ensure_input_map(units_dir: Path) -> None:
    """Register every InputMap action the scripts use in project.godot.

    Authored scripts read `Input.is_action_pressed("jump")` / `("fire")` / `get_vector(...)`, but no unit
    declares InputMap events, so every frame logs "InputMap action doesn't exist" (G7 a47df081: the game
    ran and the gate read the log spam as a crash). The old version added a fixed five and skipped an
    existing [input] section; this one adds each missing action with a sensible default binding and
    leaves the project's own actions alone."""
    if not units_dir:
        return
    proj = units_dir / "project.godot"
    if not proj.is_file():
        return
    try:
        src = proj.read_text(encoding="utf-8")
    except Exception:
        return
    have = set()
    in_input = False
    for line in src.splitlines():
        st = line.strip()
        if st.startswith("["):
            in_input = st == "[input]"
        elif in_input:
            m = re.match(r"([A-Za-z_]\w*)\s*=", st)
            if m:
                have.add(m.group(1))
    used = _used_input_actions(units_dir)
    # An action declared with no events (`move_forward={"deadzone":0.5,"events":[]}`) is dead: the player reads it
    # and nothing ever presses it (G7: W/S bound to nothing). Give it the default binding.
    empty = [m.group(1) for m in re.finditer(r'^([A-Za-z_]\w*)=\{"deadzone":[\d.]+,"events":\[\]\}[ \t]*$', src, re.M)
             if m.group(1) in used and "InputEvent" in _input_action_line(m.group(1))]
    for name in empty:
        src = re.sub(r'^' + re.escape(name) + r'=\{"deadzone":[\d.]+,"events":\[\]\}[ \t]*$',
                     lambda _m, n=name: _input_action_line(n).rstrip("\n"), src, count=1, flags=re.M)
    missing = [a for a in used if a not in have]
    if not missing:
        if empty:
            proj.write_text(src, encoding="utf-8")
        return
    block = "".join(_input_action_line(a) + "\n" for a in missing)
    if "[input]" in src:
        src = src.replace("[input]\n", "[input]\n\n" + block, 1)
    else:
        src = src.rstrip("\n") + "\n\n[input]\n\n" + block
    proj.write_text(src, encoding="utf-8")


# ──────────────────────────────────────────────────────────────────────────────
# Root + Main.tscn rendering.
# ──────────────────────────────────────────────────────────────────────────────

def _render_root(units_dir: Path, scripts_root: Path, units: Dict[str, Any],
                 required: Optional[List[str]] = None, dimension: str = "2d") -> List[str]:
    """Emit res://game_root.gd (a Node2D that instantiates discovered gameplay)
    and res://Main.tscn mounting it. Only node types observed on disk are used.

    Generic assembly: every emitted script whose `extends` base is a Godot node
    type (Node, Node2D, CharacterBody2D, Area2D, ...) is instantiated by its own
    script at runtime and attached to a per-unit container Node2D under
    GameRoot. Scripts extending RefCounted/Object (constants, signals, validators)
    are skipped — they are data, not tree nodes. For each instantiated node, the
    `@onready $Node` child lookups the script's own source declares are created
    as placeholder children so `$PlayerInput`/`$ScoreLabel`/etc resolve. The
    result is deterministic and role-agnostic: block-breaker, platformer, or
    shooter all get a tree that actually contains their real scripts, instead of
    the old hardcoded player_input/hud/enemy name matching that left most builds
    as empty `pass` stubs.
    """
    d3 = dimension == "3d"
    world = "Node3D" if d3 else "Node2D"
    L: List[str] = []
    L.append(f"extends {world}")
    L.append("class_name GameRoot")
    L.append("")
    L.append("# Deterministically assembled by core/godot_wirer (Prosper).")
    L.append("# Instantiates every emitted node-based gameplay script into a")
    L.append("# per-unit container; data scripts (RefCounted) are skipped.")
    L.append("")

    L.append("func _ready() -> void:")
    L.append("\t_wire_units()")
    L.append("")
    L.append("# Load a script, instantiate it, and name the instance. Returns")
    L.append("# null if the script is missing or does not produce a Node.")
    L.append("func _load_child(res_path: String, node_name: String) -> Node:")
    L.append("\tvar s: GDScript = load(res_path)")
    L.append("\tif not s:")
    L.append("\t\treturn null")
    L.append("\tif not s.can_instantiate():")
    L.append("\t\tpush_warning('Cannot instantiate: ' + res_path)")
    L.append("\t\treturn null")
    L.append("\tvar inst = s.new()")
    L.append("\tif not is_instance_of(inst, Node):")
    L.append("\t\treturn null")
    L.append("\tinst.name = node_name")
    L.append("\treturn inst")
    L.append("")
    L.append("# Instantiate a unit's own scene (its nodes, textures and children come with it).")
    L.append("func _load_scene(res_path: String, node_name: String) -> Node:")
    L.append("\tvar ps = load(res_path)")
    L.append("\tif not (ps is PackedScene):")
    L.append("\t\treturn null")
    L.append("\tvar inst = ps.instantiate()")
    L.append("\tif inst == null:")
    L.append("\t\treturn null")
    L.append("\tinst.name = node_name")
    L.append("\t# A Control under a plain Node2D sits at (0,0) with no layout (menus were clipped off the")
    L.append("\t# left edge). Anchor it to the whole viewport, deferred: before it is in the tree the")
    L.append("\t# viewport size is unknown and the preset computes a zero-sized rect.")
    L.append("\tif inst is Control:")
    L.append("\t\tinst.call_deferred('set_anchors_and_offsets_preset', Control.PRESET_FULL_RECT)")
    L.append("\t# Every screen used to show at once, so the game opened on its Game Over screen. End-state")
    L.append("\t# and overlay screens start hidden; the unit's own flow shows them when it needs them.")
    L.append("\tvar lowered := node_name.to_lower()")
    L.append("\tfor word in ['game_over', 'gameover', 'victory', 'win', 'end_screen', 'pause', 'settings', 'credits']:")
    L.append("\t\tif lowered.contains(word) and inst is CanvasItem:")
    L.append("\t\t\tinst.visible = false")
    L.append("\t\t\tbreak")
    L.append("\treturn inst")
    L.append("")
    L.append("func _wire_units() -> void:")
    L.append("\t# UI screens live under a CanvasLayer: a Control under a plain Node2D has an empty parent")
    L.append("\t# rect, so its anchors collapse to zero size and menus were clipped off the left edge.")
    L.append("\tvar _ui := CanvasLayer.new()")
    L.append("\t_ui.name = 'UI'")
    L.append("\tadd_child(_ui)")

    wired = 0
    _placed: set = set()
    scene_for = _scene_for_scripts(units_dir / "scenes")
    # A script registered as an autoload already has its one instance: never add a second to the tree.
    _auto = _autoload_script_paths(units_dir)
    for uid in sorted(units):
        node_scripts = [s for s in units[uid]["scripts"] if s.extends in _NODE_BASE and s.res_path not in _auto]
        if not node_scripts:
            continue
        var_c = f"_c_{uid}".replace("-", "_")
        L.append(f"\tvar {var_c} := {world}.new()")
        L.append(f"\t{var_c}.name = {uid!r}")
        _ci = 0
        for s in node_scripts:
            ntype = _NODE_BASE[s.extends]
            var_n = f"_n_{uid}_{s.stem}_{_ci}".replace("-", "_")
            _ci += 1
            _scenes = scene_for.get(s.res_path)
            if _scenes:
                # the unit authored scene(s) for this script: instantiate each whole, named after its file
                for _sc in _scenes:
                    _placed.add(_sc)
                    _sn = f"{var_n}_{Path(_sc).stem}".replace("-", "_")
                    L.append(f"\tvar {_sn} = _load_scene({_sc!r}, {Path(_sc).stem!r})")
                    L.append(f"\tif {_sn}:")
                    L.append(f"\t\tif {_sn} is Control:")
                    L.append(f"\t\t\t_ui.add_child({_sn})")
                    L.append("\t\telse:")
                    L.append(f"\t\t\t{var_c}.add_child({_sn})")
                    wired += 1
                continue
            L.append(f"\tvar {var_n} = _load_child({s.res_path!r}, {s.stem!r})")
            L.append(f"\tif {var_n}:")
            for _var, typ, node in s.lookups[:8]:
                real = typ if typ in _NODE_BASE else "Node"
                _lc_name = f"_lc{_ci}"
                _ci += 1
                L.append(f"\t\tvar {_lc_name} := {real}.new()")
                L.append(f"\t\t{_lc_name}.name = {node!r}")
                L.append(f"\t\tif not {var_n}.has_node({node!r}):")
                L.append(f"\t\t\t{var_n}.add_child({_lc_name})")
            L.append(f"\t\t{var_c}.add_child({var_n})")
            wired += 1
        L.append(f"\tadd_child({var_c})")
        L.append("")

    # Required scenes no script roots (the gameplay scene, a fallback menu) are mounted directly.
    for key in required or []:
        sc = f"res://scenes/{key}.tscn"
        if sc in _placed or not (units_dir / "scenes" / f"{key}.tscn").is_file():
            continue
        L.append(f"\tvar _req_{key} = _load_scene({sc!r}, {key!r})")
        L.append(f"\tif _req_{key}:")
        L.append(f"\t\tif _req_{key} is Control:")
        L.append(f"\t\t\t_ui.add_child(_req_{key})")
        L.append("\t\telse:")
        L.append(f"\t\t\tadd_child(_req_{key})")
        L.append(f"\t\t\tmove_child(_req_{key}, 0)   # the world draws behind every unit")
        wired += 1
    L.append("")

    if d3:
        L.append("\tcall_deferred('_ensure_3d_view')")
        L.append("")
        L.append("# A 3D game that ships no camera or light would render a black frame; add the minimum so the")
        L.append("# world is visible. Units that supply their own Camera3D / Light3D are left alone.")
        L.append("func _ensure_3d_view() -> void:")
        L.append("\tif get_viewport().get_camera_3d() == null:")
        L.append("\t\tvar cam := Camera3D.new()")
        L.append("\t\tcam.name = 'ProsperCamera'")
        L.append("\t\tcam.position = Vector3(0, 8, 14)")
        L.append("\t\tadd_child(cam)")
        L.append("\t\tcam.look_at(Vector3.ZERO)")
        L.append("\t\tcam.current = true")
        L.append("\tif find_children('*', 'Light3D', true, false).is_empty():")
        L.append("\t\tvar sun := DirectionalLight3D.new()")
        L.append("\t\tsun.name = 'ProsperLight'")
        L.append("\t\tsun.rotation_degrees = Vector3(-50, 30, 0)")
        L.append("\t\tadd_child(sun)")
        L.append("")
    game_root = units_dir / "game_root.gd"
    game_root.write_text("\n".join(L) + "\n", encoding="utf-8")

    (units_dir / "Main.tscn").write_text(main_scene_source(dimension), encoding="utf-8")
    return ["game_root.gd", "Main.tscn"]
