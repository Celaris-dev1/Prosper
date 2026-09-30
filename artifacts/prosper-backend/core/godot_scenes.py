"""Scene ownership, scene linting and scene fallbacks for assembled Godot games.

Units used to preload scenes (`main_menu.tscn`, the gameplay scene, `end_screen.tscn`) that no
unit was ever asked to build, and hand-written `.tscn` files often broke the format (nodes
without `parent=`). The regen loop then rewrote code around files that did not exist.

  manifest(units, frontend_plan)   required scene -> the ONE unit that must ship it
  lint_scene(text, project_dir)    structural defects in one .tscn
  fix_scene(text)                  the defects that have a single safe repair
  ensure_required_scenes(...)      write a minimal valid scene for any required one nobody shipped
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Dict, List, Optional

# Every Godot game gets these three; the genre's extra screens stay the units' own business.
CORE_SCENES = ("main_menu", "game", "game_over")

_UI_ID_RE = re.compile(r"ui|menu|flow|screen|interface|hud", re.I)
_UI_SCENE_RE = re.compile(r"menu|over|victory|win|pause|setting|credit|result|end|hud|select|shop", re.I)

_HEADER_RE = re.compile(r"^\[(\w+)\s*(.*)\]\s*$")
_ATTR_RE = re.compile(r'([\w/]+)=("[^"]*"|[^\s\]]+)')
_EXTRES_USE_RE = re.compile(r'ExtResource\(\s*"?([^"\)\s]+)"?\s*\)')
_SUBRES_USE_RE = re.compile(r'SubResource\(\s*"?([^"\)\s]+)"?\s*\)')


def _attrs(blob: str) -> Dict[str, str]:
    return {k: v.strip('"') for k, v in _ATTR_RE.findall(blob or "")}


def _get(unit: Any, name: str, default: str = "") -> str:
    if isinstance(unit, dict):
        return str(unit.get(name) or default)
    return str(getattr(unit, name, default) or default)


# ── ownership ────────────────────────────────────────────────────────────────

def manifest(units: List[Any], frontend_plan: Optional[dict] = None) -> Dict[str, str]:
    """{scene key: owner unit id}. Menus and end screens belong to the UI/flow unit; the gameplay
    scene belongs to integration_pass, the only unit that sees the whole game. Deterministic, so it
    needs no storage: any plan can recompute it."""
    ids = [_get(u, "id") for u in units or []]
    ui_unit = next((i for i in ids if _UI_ID_RE.search(i) and i != "integration_pass"), None)
    owner_for_ui = ui_unit or ("integration_pass" if "integration_pass" in ids else (ids[-1] if ids else ""))
    owner_for_game = "integration_pass" if "integration_pass" in ids else owner_for_ui
    keys = list(CORE_SCENES)
    boot = str((frontend_plan or {}).get("boot") or "")
    if boot and boot not in keys and re.fullmatch(r"[a-z0-9_]+", boot) and not re.search(r"boot|preload", boot):
        keys.insert(0, boot)
    out: Dict[str, str] = {}
    for k in keys:
        out[k] = owner_for_ui if (k != "game" and _UI_SCENE_RE.search(k)) else owner_for_game
    return out


FALLBACK_MARK = "; prosper-fallback-scene"


def drop_fallbacks(units_dir: Path) -> int:
    """Delete last round's stand-in scenes so a scene the owner has shipped since replaces them
    and one it still has not shipped is reported again."""
    n = 0
    root = units_dir / "scenes"
    if root.is_dir():
        for p in root.glob("*.tscn"):
            try:
                if FALLBACK_MARK in p.read_text(encoding="utf-8", errors="replace"):
                    p.unlink()
                    n += 1
            except Exception:
                pass
    return n


def scene_path(key: str) -> str:
    return f"res://scenes/{key}.tscn"


def prompt_block(unit_id: str, required: Dict[str, str]) -> str:
    """The scene contract a unit's builder prompt carries."""
    if not required:
        return ""
    mine = [k for k, o in required.items() if o == unit_id]
    lines = ["\n\nSCENE OWNERSHIP (enforced: a missing or malformed scene fails the OWNER's build):\n"]
    for k, o in required.items():
        lines.append(f"- {scene_path(k)} is shipped by `{o}`\n")
    lines.append("- Preload or load ONLY scenes on this list or scenes your own unit ships. Never "
                 "reference a scene another unit has not been assigned.\n")
    if mine:
        lines.append("- YOU MUST SHIP: " + ", ".join(f"`{k}.tscn`" for k in mine)
                     + f" (write each as `scenes/<name>.tscn` in your unit).\n")
        if "game" in mine:
            lines.append("- `game.tscn` is the world container: a Node2D (Node3D for a 3D game) root with "
                         "the level, background and walls only. Player, enemies and HUD are added by "
                         "their own units: do NOT instance them inside game.tscn.\n")
    lines.append(
        "- .tscn format (a node without `parent=` is a hard load error unless it is the FIRST node):\n"
        "```\n[gd_scene load_steps=2 format=3]\n\n"
        "[ext_resource type=\"Script\" path=\"res://scripts/<unit>/<name>.gd\" id=\"1\"]\n\n"
        "[node name=\"Root\" type=\"Control\"]\nscript = ExtResource(\"1\")\n\n"
        "[node name=\"Title\" type=\"Label\" parent=\".\"]\ntext = \"TITLE\"\n\n"
        "[node name=\"Play\" type=\"Button\" parent=\".\"]\ntext = \"PLAY\"\n```\n"
        "  Children of the root use parent=\".\"; grandchildren use parent=\"Child\" (the path from the "
        "root). Every ExtResource/SubResource id you use must be declared above the nodes.\n")
    return "".join(lines)


# ── lint / fix ───────────────────────────────────────────────────────────────

def _blocks(text: str):
    """Yield (kind, attrs, header_line_index) for every [section] header."""
    for i, line in enumerate(text.splitlines()):
        m = _HEADER_RE.match(line.strip())
        if m:
            yield m.group(1), _attrs(m.group(2)), i


def lint_scene(text: str, project_dir: Optional[Path] = None) -> List[str]:
    """Structural defects in one .tscn: nodes without a parent, parents that do not exist,
    resources that are used but never declared, ext_resource files that are not on disk."""
    problems: List[str] = []
    ext_ids, sub_ids = set(), set()
    node_paths: List[str] = []
    seen_root = False
    for kind, at, _ in _blocks(text):
        if kind == "ext_resource":
            if at.get("id"):
                ext_ids.add(at["id"])
            p = at.get("path", "")
            if project_dir and p.startswith("res://") and not (Path(project_dir) / p[6:]).exists():
                problems.append(f"ext_resource {p} does not exist")
        elif kind == "sub_resource":
            if at.get("id"):
                sub_ids.add(at["id"])
        elif kind == "node":
            name = at.get("name", "?")
            if not seen_root:
                seen_root = True
                node_paths.append(".")
                if "parent" in at:
                    problems.append(f"the first node '{name}' must be the root and carry no parent=")
                continue
            parent = at.get("parent")
            if parent is None:
                problems.append(f"node '{name}' has no parent= (only the first node may omit it)")
                continue
            if parent not in node_paths:
                problems.append(f"node '{name}' has parent=\"{parent}\", which is not declared above it")
            node_paths.append(name if parent == "." else f"{parent}/{name}")
    for i in _EXTRES_USE_RE.findall(text):
        if i not in ext_ids:
            problems.append(f"ExtResource(\"{i}\") is used but never declared")
    for i in _SUBRES_USE_RE.findall(text):
        if i not in sub_ids:
            problems.append(f"SubResource(\"{i}\") is used but never declared")
    return list(dict.fromkeys(problems))


def fix_scene(text: str) -> str:
    """Give every non-root node that lacks `parent=` the root as its parent (the one repair with
    a single sensible meaning; the models leave it out of most hand-written scenes)."""
    lines = text.splitlines()
    first = True
    for i, line in enumerate(lines):
        if not line.startswith("[node "):
            continue
        if first:
            first = False
            continue
        if re.search(r"\sparent=", line):
            continue
        lines[i] = re.sub(r"(\[node name=\"[^\"]*\"(?:\s+type=\"[^\"]*\")?)", r'\1 parent="."', line, count=1)
    out = "\n".join(lines)
    return out + ("\n" if text.endswith("\n") else "")


# ── fallback scenes ──────────────────────────────────────────────────────────

_MENU_GD = '''extends Control
# Fallback main menu written by the assembler because no unit shipped main_menu.tscn.

func _ready() -> void:
\tvar bg := ColorRect.new()
\tbg.color = Color(0.07, 0.08, 0.14)
\tbg.set_anchors_preset(Control.PRESET_FULL_RECT)
\tadd_child(bg)
\tvar center := CenterContainer.new()
\tcenter.set_anchors_preset(Control.PRESET_FULL_RECT)
\tadd_child(center)
\tvar box := VBoxContainer.new()
\tcenter.add_child(box)
\tvar title := Label.new()
\ttitle.text = "%s"
\ttitle.add_theme_font_size_override("font_size", 48)
\tbox.add_child(title)
\tvar play := Button.new()
\tplay.text = "PLAY"
\tplay.pressed.connect(hide)
\tbox.add_child(play)
\tplay.grab_focus()
'''

_END_GD = '''extends Control
# Fallback end screen written by the assembler because no unit shipped this scene.

func _ready() -> void:
\tvar bg := ColorRect.new()
\tbg.color = Color(0.0, 0.0, 0.0, 0.75)
\tbg.set_anchors_preset(Control.PRESET_FULL_RECT)
\tadd_child(bg)
\tvar center := CenterContainer.new()
\tcenter.set_anchors_preset(Control.PRESET_FULL_RECT)
\tadd_child(center)
\tvar box := VBoxContainer.new()
\tcenter.add_child(box)
\tvar title := Label.new()
\ttitle.text = "%s"
\ttitle.add_theme_font_size_override("font_size", 48)
\tbox.add_child(title)
\tvar again := Button.new()
\tagain.text = "PLAY AGAIN"
\tagain.pressed.connect(func(): get_tree().reload_current_scene())
\tbox.add_child(again)
'''


def _fallback_scene(units_dir: Path, key: str, title: str) -> None:
    scenes = units_dir / "scenes"
    scenes.mkdir(parents=True, exist_ok=True)
    if key == "game" or not _UI_SCENE_RE.search(key):
        body = f'[gd_scene format=3]\n\n[node name="{key.title().replace("_", "")}" type="Node2D"]\n'
    else:
        gd_dir = units_dir / "scripts" / "_fallback"
        gd_dir.mkdir(parents=True, exist_ok=True)
        gd = gd_dir / f"{key}.gd"
        label = title if key == "main_menu" else ("VICTORY" if re.search(r"victory|win", key) else "GAME OVER")
        gd.write_text((_MENU_GD if key == "main_menu" else _END_GD) % label, encoding="utf-8")
        body = (f'[gd_scene load_steps=2 format=3]\n\n'
                f'[ext_resource type="Script" path="res://scripts/_fallback/{key}.gd" id="1"]\n\n'
                f'[node name="{key.title().replace("_", "")}" type="Control"]\nscript = ExtResource("1")\n')
    (scenes / f"{key}.tscn").write_text(body + FALLBACK_MARK + "\n", encoding="utf-8")


def ensure_required_scenes(units_dir: Path, required: Dict[str, str], title: str = "PLAY") -> Dict[str, str]:
    """Write a minimal valid scene for every required scene that is still missing. Returns
    {key: owner} for the ones synthesized: the caller reports them to the owners, because the
    fallback only keeps the game bootable, it is not the unit's work."""
    made: Dict[str, str] = {}
    for key, owner in (required or {}).items():
        if (units_dir / "scenes" / f"{key}.tscn").is_file():
            continue
        _fallback_scene(units_dir, key, title)
        made[key] = owner
    return made


def lint_tree(units_dir: Path) -> Dict[str, List[str]]:
    """{scene file name: [defects]} for every promoted scene under res://scenes/."""
    found: Dict[str, List[str]] = {}
    root = units_dir / "scenes"
    if not root.is_dir():
        return found
    for p in sorted(root.rglob("*.tscn")):
        try:
            bad = lint_scene(p.read_text(encoding="utf-8", errors="replace"), units_dir)
        except Exception:
            continue
        if bad:
            found[p.name] = bad
    return found


def fix_tree(units_dir: Path) -> int:
    """Apply fix_scene to every promoted scene; returns how many files changed."""
    n = 0
    root = units_dir / "scenes"
    if not root.is_dir():
        return 0
    for p in sorted(root.rglob("*.tscn")):
        try:
            src = p.read_text(encoding="utf-8", errors="replace")
        except Exception:
            continue
        out = fix_scene(src)
        if out != src:
            p.write_text(out, encoding="utf-8")
            n += 1
    return n
