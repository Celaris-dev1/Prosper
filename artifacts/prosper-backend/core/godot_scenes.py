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
            lines.append("- GAME FLOW: only `main_menu.tscn` has a title or start screen. The game scene and its "
                         "scripts must NOT build a menu, a title, a DEPLOY/PLAY/START button or a wait-for-start "
                         "state: gameplay (player, enemies, waves) begins as soon as the scene is ready. "
                         "A second start screen inside the game scene leaves the player stuck on a menu "
                         "after pressing Play (G7 a47df081).\n")
        if "main_menu" in mine:
            lines.append("- GAME FLOW: the Play/Deploy button handler must be exactly "
                         "`get_tree().change_scene_to_file(\"res://scenes/game.tscn\")` (also on Enter/Space via "
                         "ui_accept), and Quit calls `get_tree().quit()`. Do not start gameplay inside the menu "
                         "scene, and do not leave the button disabled.\n")
    if unit_id == "integration_pass":
        lines.append("- THE GAME SCENE IS THE WHOLE GAME: when the menu starts the game it switches scene to game.tscn, "
                     "which REMOVES everything the pipeline had instantiated. So `game.gd` (the root of game.tscn) must itself create the "
                     "player (the script that extends CharacterBody3D/RigidBody3D, with a CollisionShape3D and a visible mesh), the camera, "
                     "the light, the enemies/wave spawner and the HUD, and add them to the tree in `_ready()`. Nothing else creates them "
                     "(G7 a47df081: a level with no player, `no-world`).\n")
    lines.append(
        "- NODE LOOKUPS: `get_node(\"/root/Name\")` works only for a name registered under [autoload] in project.godot "
        "(the pipeline registers scripts/_prosper/bus_*.gd buses and the autoloads your unit declares). Never invent "
        "`/root/SomethingBus`: reach a sibling through a group (`get_tree().get_first_node_in_group(\"x\")`), a signal on "
        "the node you hold, or `get_parent()`. Adding children while a parent is still setting up its children fails "
        "(\"Parent node is busy setting up children\"): inside `_ready()` use `parent.add_child.call_deferred(child)`.\n")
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


def _api_is_a(api: Dict[str, Any], cls: str, base: str) -> bool:
    hops = 0
    while cls and hops < 40:
        if cls == base:
            return True
        info = api.get(cls)
        if info is None:
            return False
        cls, hops = info["p"], hops + 1
    return False


def _scene_type_problems(text: str) -> List[str]:
    """Node and resource `type=` names in a .tscn that are not Godot 4 classes of the right kind
    (OmniLight for OmniLight3D, a Node used as a sub_resource)."""
    api = _api_members()
    if not api:
        return []
    out: List[str] = []
    for kind, at, _ in _blocks(text):
        t = at.get("type")
        if not t or kind not in ("node", "sub_resource", "ext_resource"):
            continue
        base = "Node" if kind == "node" else "Resource"
        if kind == "node" and "instance" in at:
            continue
        if t in api and _api_is_a(api, t, base):
            continue
        hint = _closest_class(t, {n for n in api if _api_is_a(api, n, base)})
        if t in api:
            out.append(f"{kind} type=\"{t}\" is not a {base}" + (f"; use {hint}" if hint else ""))
        else:
            out.append(f"{kind} type=\"{t}\" is not a Godot 4 class" + (f" (did you mean {hint}?)" if hint else ""))
    return out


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
    problems.extend(_scene_type_problems(text))
    # Godot reads a .tscn top to bottom: a SubResource/ExtResource used above its own declaration is
    # "Condition !int_resources.has(id)" at load (G7 game.tscn:14).
    seen: set = set()
    for n, line in enumerate(text.splitlines(), 1):
        st = line.strip()
        m = _HEADER_RE.match(st)
        if m and m.group(1) in ("ext_resource", "sub_resource"):
            rid = _attrs(m.group(2)).get("id")
            for use in _SUBRES_USE_RE.findall(st) + _EXTRES_USE_RE.findall(st):
                if use not in seen:
                    problems.append(f"line {n}: resource \"{use}\" is used before it is declared; "
                                    f"declare every [sub_resource]/[ext_resource] above its first use")
            if rid:
                seen.add(rid)
            continue
        if st.startswith("["):
            continue
        for use in _SUBRES_USE_RE.findall(st) + _EXTRES_USE_RE.findall(st):
            if use not in seen:
                problems.append(f"line {n}: resource \"{use}\" is used before it is declared; "
                                f"declare every [sub_resource]/[ext_resource] above its first use")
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
    out = _order_resources("\n".join(lines))
    return out + ("\n" if text.endswith("\n") else "")


def _order_resources(text: str) -> str:
    """Declare every [ext_resource] and [sub_resource] above its first use.

    Godot reads a .tscn top to bottom; models write the scene tree first or a sub_resource that points at one
    declared later (G7 game.tscn, three rounds running). Resources move to the top: ext_resources, then
    sub_resources ordered so each follows the ones it references. Everything else keeps its order."""
    blocks: list = []
    for line in text.splitlines():
        if line.startswith("[") or not blocks:
            blocks.append([line])
        else:
            blocks[-1].append(line)
    head = [b for b in blocks if b[0].startswith("[gd_scene")]
    ext = [b for b in blocks if b[0].startswith("[ext_resource")]
    sub = [b for b in blocks if b[0].startswith("[sub_resource")]
    rest = [b for b in blocks if b not in head and b not in ext and b not in sub]
    if not sub and not ext:
        return text

    def rid(b):
        m = re.search(r'\bid="([^"]+)"', b[0])
        return m.group(1) if m else None

    done: set = set()
    ordered: list = []
    pending = list(sub)
    ids = {rid(b) for b in sub}
    while pending:
        progress = False
        for b in list(pending):
            deps = set(_SUBRES_USE_RE.findall("\n".join(b))) & ids
            deps.discard(rid(b))
            if deps <= done:
                ordered.append(b)
                done.add(rid(b))
                pending.remove(b)
                progress = True
        if not progress:           # a cycle: keep the rest as written
            ordered.extend(pending)
            break
    out = head + ext + ordered + rest
    return "\n".join(line for b in out for line in b)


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


def _fallback_scene(units_dir: Path, key: str, title: str, dimension: str = "2d") -> None:
    scenes = units_dir / "scenes"
    scenes.mkdir(parents=True, exist_ok=True)
    if key == "game" or not _UI_SCENE_RE.search(key):
        world = "Node3D" if dimension == "3d" else "Node2D"
        # The unit shipped game.gd but forgot scenes/game.tscn (a chunk dropped it): attach the script it wrote to a node of the
        # script's own base class, instead of an empty world with no game in it (G7 integration_pass).
        script_res, base = None, world
        for gd in sorted((units_dir / "scripts").rglob(f"{key}.gd")) if (units_dir / "scripts").is_dir() else []:
            if "_prosper" in gd.parts or "_fallback" in gd.parts:
                continue
            try:
                em = re.search(r"^extends\s+(\w+)", gd.read_text(encoding="utf-8", errors="replace"), re.M)
            except Exception:
                continue
            if em and em.group(1) in _builtins()["names"] and _is_a(em.group(1), "Node"):
                script_res, base = "res://" + gd.relative_to(units_dir).as_posix(), em.group(1)
                break
        if script_res:
            body = (f'[gd_scene load_steps=2 format=3]\n\n[ext_resource type="Script" path="{script_res}" id="1"]\n\n'
                    f'[node name="{key.title().replace("_", "")}" type="{base}"]\nscript = ExtResource("1")\n')
        else:
            body = f'[gd_scene format=3]\n\n[node name="{key.title().replace("_", "")}" type="{world}"]\n'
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


def ensure_required_scenes(units_dir: Path, required: Dict[str, str], title: str = "PLAY",
                           dimension: str = "2d") -> Dict[str, str]:
    """Write a minimal valid scene for every required scene that is still missing. Returns
    {key: owner} for the ones synthesized: the caller reports them to the owners, because the
    fallback only keeps the game bootable, it is not the unit's work."""
    made: Dict[str, str] = {}
    for key, owner in (required or {}).items():
        if (units_dir / "scenes" / f"{key}.tscn").is_file():
            continue
        _fallback_scene(units_dir, key, title, dimension)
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
            _txt = p.read_text(encoding="utf-8", errors="replace")
            bad = lint_scene(_txt, units_dir) + lint_scene_types(_txt, units_dir)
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
        out = fix_scene_types(fix_scene(src), units_dir)
        if out != src:
            p.write_text(out, encoding="utf-8")
            n += 1
    return n


# ── Script-level contracts ────────────────────────────────────────────────────
# Two defects the models kept shipping that neither the scene lint nor the parse probe could
# attribute usefully: a script that names a singleton nobody registered (GameState.score with no
# such autoload or class_name), and a script attached to a node of an incompatible type
# (a CanvasLayer script on a Control). Both are checked statically so the owning unit is told
# the exact name or node instead of a generic parse failure.

_BUILTIN_CACHE: Optional[Dict[str, Any]] = None


def _builtins() -> Dict[str, Any]:
    global _BUILTIN_CACHE
    if _BUILTIN_CACHE is None:
        import json
        try:
            raw = json.loads((Path(__file__).parent / "data" / "godot_builtin_names.json").read_text())
            _BUILTIN_CACHE = {"names": set(raw.get("names", [])), "inherits": raw.get("inherits", {})}
        except Exception:
            _BUILTIN_CACHE = {"names": set(), "inherits": {}}
    return _BUILTIN_CACHE


_CLASS_NAME_RE = re.compile(r"^\s*class_name\s+(\w+)", re.M)
_EXTENDS_RE = re.compile(r'^\s*extends\s+("[^"]+"|[\w.]+)', re.M)
_DECL_RE = re.compile(r"\b(?:const|var|enum|class|func|signal|static func)\s+(\w+)")
_PARAM_RE = re.compile(r"\bfunc\s+\w+\s*\(([^)]*)\)")
_FOR_RE = re.compile(r"\bfor\s+(\w+)\s+in\b")
_MEMBER_USE_RE = re.compile(r"(?<![\w.$%@\"'/])([A-Z][A-Za-z0-9]*[a-z][A-Za-z0-9]*)\s*\.\s*[A-Za-z_]")
_STRING_RE = re.compile(r'"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'')


def _strip_code(src: str) -> str:
    out = []
    for line in src.splitlines():
        line = _STRING_RE.sub('""', line)
        out.append(line.split("#", 1)[0])
    return "\n".join(out)


def _script_files(units_dir: Path) -> List[Path]:
    root = units_dir / "scripts"
    return sorted(root.rglob("*.gd")) if root.is_dir() else []


def _root_autoloads(units_dir: Path) -> set:
    cfg = units_dir / "project.godot"
    names: set = set()
    if not cfg.is_file():
        return names
    in_auto = False
    for line in cfg.read_text(encoding="utf-8", errors="replace").splitlines():
        st = line.strip()
        if st.startswith("["):
            in_auto = st == "[autoload]"
        elif in_auto and "=" in st:
            names.add(st.split("=", 1)[0].strip())
    return names


# ── signal-bus synthesis ─────────────────────────────────────────────────────

_BUS_SIG_RE = re.compile(r"\b([A-Z][A-Za-z0-9]*)\s*\.\s*([a-z_][A-Za-z0-9_]*)\s*\.\s*(emit|connect|disconnect|is_connected)\b")
_BUS_STR_RE = re.compile(r"\b([A-Z][A-Za-z0-9]*)\s*\.\s*(emit_signal|connect|disconnect)\s*\(\s*\"([A-Za-z_]\w*)\"")


def _call_args(code: str, open_idx: int) -> List[str]:
    """Top-level arguments of the call whose '(' is at open_idx."""
    depth, args, cur, i = 0, [], [], open_idx
    while i < len(code):
        ch = code[i]
        if ch in "([{":
            depth += 1
            if depth > 1:
                cur.append(ch)
        elif ch in ")]}":
            depth -= 1
            if depth == 0:
                tail = "".join(cur).strip()
                if tail:
                    args.append(tail)
                return args
            cur.append(ch)
        elif ch == "," and depth == 1:
            args.append("".join(cur).strip())
            cur = []
        elif ch == '"':
            j = code.find('"', i + 1)
            j = len(code) - 1 if j < 0 else j
            cur.append(code[i:j + 1])
            i = j
        else:
            cur.append(ch)
        i += 1
    return args


def synthesize_signal_buses(units_dir: Path) -> Dict[str, str]:
    """Write scripts/_prosper/bus_<Name>.gd for every singleton the units use as a signal bus
    (`Name.some_signal.emit(...)`, `.connect(...)`, `Name.emit_signal("x")`) but nobody defines.

    Models invent `Events` / `SignalBus` / `EventBus` and never ship it (G4 core_gameplay, G5
    hud and integration). The prompt forbids it and is ignored, so the pipeline provides the
    bus: every signal the units touch is declared, with as many parameters as the widest
    emit() passes. Returns {Name: res:// path}; the caller registers them as autoloads."""
    missing = set()
    for names in lint_autoloads(units_dir).values():
        missing.update(names)
    if not missing:
        return {}
    signals: Dict[str, Dict[str, int]] = {}
    for p in _script_files(units_dir):
        try:
            raw = p.read_text(encoding="utf-8", errors="replace")
            code = _strip_code(raw)
            raw = re.sub(r"#[^\n\"']*(?=\n)", "", raw)  # comments out, strings kept
        except Exception:
            continue
        for m in _BUS_SIG_RE.finditer(code):
            bus, sig, how = m.group(1), m.group(2), m.group(3)
            if bus not in missing:
                continue
            width = signals.setdefault(bus, {}).setdefault(sig, 0)
            if how == "emit":
                open_idx = code.find("(", m.end())
                if open_idx >= 0:
                    signals[bus][sig] = max(width, len(_call_args(code, open_idx)))
        for m in _BUS_STR_RE.finditer(raw):
            bus, how, sig = m.group(1), m.group(2), m.group(3)
            if bus not in missing:
                continue
            width = signals.setdefault(bus, {}).setdefault(sig, 0)
            if how == "emit_signal":
                open_idx = raw.rfind("(", 0, m.end())
                args = _call_args(raw, open_idx)
                signals[bus][sig] = max(width, max(len(args) - 1, 0))
    out_dir = Path(units_dir) / "scripts" / "_prosper"
    written: Dict[str, str] = {}
    for bus, sigs in sorted(signals.items()):
        if not sigs:
            continue
        out_dir.mkdir(parents=True, exist_ok=True)
        lines = ["extends Node", f"# Generated by the pipeline: units use {bus} as a signal bus, nobody shipped it.", ""]
        for sig, n in sorted(sigs.items()):
            lines.append(f"signal {sig}" + (f"({', '.join(f'a{i}' for i in range(n))})" if n else ""))
        (out_dir / f"bus_{bus}.gd").write_text("\n".join(lines) + "\n", encoding="utf-8")
        written[bus] = f"res://scripts/_prosper/bus_{bus}.gd"
    return written


def complete_signal_buses(units_dir: Path) -> Dict[str, List[str]]:
    """Declare the signals other scripts use on a bus script that exists but lacks them.

    A unit ships events.gd (an autoload or class_name script) with its own signals while other
    units emit or connect `Events.shake_requested` (G7: "Cannot find member shake_requested in
    base events.gd"). Append `signal x(a0, ...)` for each missing one; never touch a name the
    script already defines as a var, const or func. Returns {script: [signals added]}."""
    root = Path(units_dir)
    cfg = root / "project.godot"
    bus_script: Dict[str, Path] = {}
    if cfg.is_file():
        in_auto = False
        for line in cfg.read_text(encoding="utf-8", errors="replace").splitlines():
            st = line.strip()
            if st.startswith("["):
                in_auto = st == "[autoload]"
            elif in_auto:
                m = re.match(r'([A-Za-z_]\w*)\s*=\s*"\*?res://([^"]+)"', st)
                if m and (root / m.group(2)).is_file():
                    bus_script[m.group(1)] = root / m.group(2)
    scripts = _script_files(root)
    for p in scripts:
        try:
            for n in _CLASS_NAME_RE.findall(p.read_text(encoding="utf-8", errors="replace")):
                bus_script.setdefault(n, p)
        except Exception:
            pass
    used: Dict[str, Dict[str, int]] = {}
    for p in scripts:
        try:
            raw = p.read_text(encoding="utf-8", errors="replace")
        except Exception:
            continue
        code = _strip_code(raw)
        raw = re.sub(r"#[^\n\"']*(?=\n)", "", raw)
        for m in _BUS_SIG_RE.finditer(code):
            bus, sig, how = m.group(1), m.group(2), m.group(3)
            if bus not in bus_script:
                continue
            width = used.setdefault(bus, {}).setdefault(sig, 0)
            if how == "emit":
                oi = code.find("(", m.end())
                if oi >= 0:
                    used[bus][sig] = max(width, len(_call_args(code, oi)))
        for m in _BUS_STR_RE.finditer(raw):
            bus, how, sig = m.group(1), m.group(2), m.group(3)
            if bus not in bus_script:
                continue
            width = used.setdefault(bus, {}).setdefault(sig, 0)
            if how == "emit_signal":
                args = _call_args(raw, raw.rfind("(", 0, m.end()))
                used[bus][sig] = max(width, max(len(args) - 1, 0))
    added: Dict[str, List[str]] = {}
    for bus, sigs in used.items():
        path = bus_script[bus]
        text = path.read_text(encoding="utf-8", errors="replace")
        have = set(re.findall(r"^\s*(?:signal|var|const|func|static var|enum)\s+(\w+)", text, re.M))
        new = [(sg, n) for sg, n in sorted(sigs.items()) if sg not in have]
        if not new:
            continue
        lines = [f"signal {sg}" + (f"({', '.join(f'a{i}' for i in range(n))})" if n else "") for sg, n in new]
        path.write_text(text.rstrip("\n") + "\n\n# Declared by the pipeline: other units use these on this bus.\n"
                        + "\n".join(lines) + "\n", encoding="utf-8")
        added[path.relative_to(root).as_posix()] = [sg for sg, _ in new]
    return added


def lint_autoloads(units_dir: Path) -> Dict[str, List[str]]:
    """{script path relative to the project: [names used as a singleton but never defined]}.

    A name counts as defined when it is a Godot class/singleton/enum, a class_name in any script,
    a registered autoload, or declared in the using script itself."""
    scripts = _script_files(units_dir)
    texts: Dict[Path, str] = {}
    for p in scripts:
        try:
            texts[p] = p.read_text(encoding="utf-8", errors="replace")
        except Exception:
            continue
    known = set(_builtins()["names"]) | _root_autoloads(units_dir)
    for t in texts.values():
        known.update(_CLASS_NAME_RE.findall(t))
    found: Dict[str, List[str]] = {}
    for p, raw in texts.items():
        code = _strip_code(raw)
        local = set(_DECL_RE.findall(code)) | set(_FOR_RE.findall(code))
        for params in _PARAM_RE.findall(code):
            for part in params.split(","):
                nm = part.split(":")[0].split("=")[0].strip()
                if nm:
                    local.add(nm)
        bad = []
        for name in _MEMBER_USE_RE.findall(code):
            if name not in known and name not in local and name not in bad:
                bad.append(name)
        if bad:
            found[p.relative_to(units_dir).as_posix()] = bad
    return found


def _script_base(units_dir: Path, res_path: str, classes: Dict[str, Path], depth: int = 0) -> Optional[str]:
    """The native class a script ultimately extends, following class_name / path chains."""
    if depth > 8:
        return None
    p = units_dir / res_path[6:] if res_path.startswith("res://") else Path(res_path)
    try:
        m = _EXTENDS_RE.search(_strip_code(p.read_text(encoding="utf-8", errors="replace")))
    except Exception:
        return None
    if not m:
        return "RefCounted"
    base = m.group(1)
    if base.startswith('"'):
        return _script_base(units_dir, base.strip('"'), classes, depth + 1)
    if base in classes:
        return _script_base(units_dir, "res://" + classes[base].relative_to(units_dir).as_posix(),
                            classes, depth + 1)
    return base.split(".")[0]


def _is_a(node_type: str, base: str) -> bool:
    inh = _builtins()["inherits"]
    t, hops = node_type, 0
    while t and hops < 40:
        if t == base:
            return True
        t, hops = inh.get(t), hops + 1
    return False


def lint_scene_types(text: str, units_dir: Path, classes: Optional[Dict[str, Path]] = None) -> List[str]:
    """Nodes whose attached script extends a class the node is not (Godot refuses the assignment)."""
    if classes is None:
        classes = {}
        for p in _script_files(units_dir):
            try:
                for n in _CLASS_NAME_RE.findall(p.read_text(encoding="utf-8", errors="replace")):
                    classes.setdefault(n, p)
            except Exception:
                pass
    inh = _builtins()["inherits"]
    scripts: Dict[str, str] = {}
    problems: List[str] = []
    cur: Optional[Dict[str, str]] = None
    for line in text.splitlines():
        m = _HEADER_RE.match(line.strip())
        if m:
            at = _attrs(m.group(2))
            cur = at if m.group(1) == "node" else None
            if m.group(1) == "ext_resource" and at.get("id") and at.get("path", "").endswith(".gd"):
                scripts[at["id"]] = at["path"]
            continue
        if cur is None or not line.startswith("script"):
            continue
        sm = re.match(r'script\s*=\s*ExtResource\(\s*"?([^"\)\s]+)"?\s*\)', line)
        ntype = cur.get("type")
        if not sm or not ntype or ntype not in inh and ntype != "Node" or sm.group(1) not in scripts:
            continue
        base = _script_base(units_dir, scripts[sm.group(1)], classes)
        if base and base in _builtins()["names"] and not _is_a(ntype, base):
            problems.append(f"node '{cur.get('name', '?')}' is a {ntype} but its script "
                            f"{scripts[sm.group(1)].rsplit('/', 1)[-1]} extends {base}; "
                            f"make the node a {base} or change the script to extend {ntype}")
    return problems


def fix_scene_types(text: str, units_dir: Path, classes: Optional[Dict[str, Path]] = None) -> str:
    """Widen a node to the class its script extends when the node's type is a base class of it.

    `[node name="Arena" type="Node"]` carrying a script that extends Node3D is refused by Godot; the script's
    class is the one the code was written for, and it inherits the node's type, so the node becomes that class.
    A script that extends something unrelated to the node's type is left for the lint."""
    if classes is None:
        classes = {}
        for p in _script_files(units_dir):
            try:
                for n in _CLASS_NAME_RE.findall(p.read_text(encoding="utf-8", errors="replace")):
                    classes.setdefault(n, p)
            except Exception:
                pass
    scripts: Dict[str, str] = {}
    lines = text.splitlines()
    for line in lines:
        m = _HEADER_RE.match(line.strip())
        if m and m.group(1) == "ext_resource":
            at = _attrs(m.group(2))
            if at.get("id") and at.get("path", "").endswith(".gd"):
                scripts[at["id"]] = at["path"]
    header_i, header_at = None, None
    changed = False
    for i, line in enumerate(lines):
        m = _HEADER_RE.match(line.strip())
        if m:
            header_i, header_at = (i, _attrs(m.group(2))) if m.group(1) == "node" else (None, None)
            continue
        if header_i is None or not line.startswith("script"):
            continue
        sm = re.match(r'script\s*=\s*ExtResource\(\s*"?([^"\)\s]+)"?\s*\)', line)
        ntype = header_at.get("type")
        if not sm or not ntype or sm.group(1) not in scripts:
            continue
        base = _script_base(units_dir, scripts[sm.group(1)], classes)
        if base and base != ntype and base in _builtins()["names"] and _is_a(base, ntype):
            lines[header_i] = lines[header_i].replace(f'type="{ntype}"', f'type="{base}"', 1)
            changed = True
    if not changed:
        return text
    return "\n".join(lines) + ("\n" if text.endswith("\n") else "")


# ── Godot 3 syntax the models keep writing ────────────────────────────────────
# (pattern, what Godot 4 wants). Checked on comment- and string-stripped code.
_GODOT3 = [
    (re.compile(r"^\s*extends\s+(KinematicBody2D|KinematicBody)\b", re.M), "extends CharacterBody2D / CharacterBody3D"),
    (re.compile(r"^\s*extends\s+Spatial\b", re.M), "extends Node3D"),
    (re.compile(r"^\s*extends\s+(RigidBody|StaticBody|Area|Camera|MeshInstance|CollisionShape)\b(?!\dD)", re.M),
     "the 3D class name ends in 3D (RigidBody3D, Area3D, Camera3D, ...)"),
    (re.compile(r"^\s*(remote|master|puppet|remotesync|mastersync|puppetsync)\s+func\b", re.M),
     "@rpc annotations instead of remote/master/puppet func"),
    (re.compile(r"\bNetworkedMultiplayer(ENet|Peer)\b"), "ENetMultiplayerPeer / WebSocketMultiplayerPeer"),
    (re.compile(r"\byield\s*\("), "await"),
    (re.compile(r"^\s*(export|onready)\s+(var|\()|^\s*export\s*\(", re.M), "@export / @onready annotations"),
    (re.compile(r"\bsetget\b"), "property setters/getters (set: / get:)"),
    (re.compile(r"^\s*tool\s*$", re.M), "@tool"),
    (re.compile(r"\bconnect\(\s*\"[^\"]*\"\s*,\s*(self|[A-Za-z_]\w*)\s*,\s*\""), "signal.connect(callable)"),
    (re.compile(r"\bget_tree\(\)\.network_peer\b|\bis_network_master\(\)|\bget_network_unique_id\(\)"),
     "multiplayer.multiplayer_peer / is_multiplayer_authority() / multiplayer.get_unique_id()"),
]


_API_CACHE: Optional[Dict[str, Any]] = None
_CONST_USE_RE = re.compile(r"(?<![\w.$%@])([A-Z][A-Za-z0-9]*[a-z][A-Za-z0-9]*)\.([A-Z][A-Z0-9_]*)\b(?!\s*\()")


def _api_members() -> Dict[str, Any]:
    """{class: {"p": parent, "m": set(enum values + constants)}} from the Godot extension API."""
    global _API_CACHE
    if _API_CACHE is None:
        import json
        try:
            raw = json.loads((Path(__file__).parent / "data" / "godot_api_members.json").read_text())
            _API_CACHE = {k: {"p": v.get("p", ""), "m": set(v.get("m", []))} for k, v in raw["classes"].items()}
        except Exception:
            _API_CACHE = {}
    return _API_CACHE


def _class_has_member(api: Dict[str, Any], cls: str, name: str) -> bool:
    hops = 0
    while cls and hops < 40:
        info = api.get(cls)
        if info is None:
            return True  # not an engine class we know: stay silent
        if name in info["m"]:
            return True
        cls, hops = info["p"], hops + 1
    return False


def lint_engine_constants(units_dir: Path) -> Dict[str, List[str]]:
    """{script: [Class.CONSTANT references that do not exist in Godot 4, with the closest real name]}."""
    import difflib
    api = _api_members()
    if not api:
        return {}
    scripts = _script_files(units_dir)
    user_classes: set = set()
    texts: Dict[Path, str] = {}
    for p in scripts:
        try:
            t = p.read_text(encoding="utf-8", errors="replace")
        except Exception:
            continue
        texts[p] = t
        user_classes.update(_CLASS_NAME_RE.findall(t))
    found: Dict[str, List[str]] = {}
    for p, raw in texts.items():
        code = _strip_code(raw)
        local = set(_DECL_RE.findall(code))
        bad: List[str] = []
        for cls, const in _CONST_USE_RE.findall(code):
            if cls in user_classes or cls in local or cls not in api or _class_has_member(api, cls, const):
                continue
            pool: List[str] = []
            c, hops = cls, 0
            while c and hops < 40 and c in api:
                pool.extend(api[c]["m"])
                c, hops = api[c]["p"], hops + 1
            near = difflib.get_close_matches(const, pool, n=1, cutoff=0.6)
            # The constant often exists, on a different class (EMISSION_SHAPE_SPHERE lives on
            # ParticleProcessMaterial, not GPUParticles3D): name the owner.
            dim = "3D" if cls.endswith("3D") else ("2D" if cls.endswith("2D") else "")
            owners = sorted((k for k, v in api.items() if const in v["m"] and not k.startswith(("Editor", "Open", "XR"))),
                            key=lambda k: (bool(dim) and k.endswith("2D" if dim == "3D" else "3D"), k))[:3]
            if near:
                hint = f"; did you mean {cls}.{near[0]}?"
            elif owners:
                hint = "; the constant exists on " + ", ".join(owners)
            else:
                hint = ""
            msg = f"`{cls}.{const}` does not exist in Godot 4" + hint
            if msg not in bad:
                bad.append(msg)
        if bad:
            found[p.relative_to(units_dir).as_posix()] = bad
    return found


_TYPE_USE_RE = re.compile(
    r"(?::\s*|->\s*|\bas\s+|\bis\s+|\bextends\s+|Array\[\s*)([A-Z][A-Za-z0-9]*[a-z][A-Za-z0-9]*)\b"
    r"|(?<![\w.$%@])([A-Z][A-Za-z0-9]*[a-z][A-Za-z0-9]*)(?:\.new)?\s*\(")
_CONST_RE = re.compile(r"^\s*const\s+(\w+)\s*(?::\s*[\w\[\]]+\s*)?(?::?=)\s*(.+)$", re.M)
_CALL_RE = re.compile(r"(?<![\w.])([A-Za-z_]\w*)\s*\(")
# Calls Godot can evaluate at parse time, so they are fine on the right of a `const`.
_CONST_CALLS = {"preload", "Vector2", "Vector2i", "Vector3", "Vector3i", "Vector4", "Vector4i", "Color",
                "Rect2", "Rect2i", "Transform2D", "Transform3D", "Basis", "Quaternion", "Plane", "AABB",
                "NodePath", "StringName", "Array", "Dictionary", "PackedStringArray", "PackedInt32Array",
                "PackedFloat32Array", "PackedVector2Array", "PackedVector3Array", "PackedColorArray",
                "int", "float", "str", "bool", "deg_to_rad", "rad_to_deg", "abs", "min", "max", "clamp",
                "sqrt", "pow", "floor", "ceil", "round", "sign", "lerp", "range", "len"}


# Names models invent or carry over from Godot 3 whose Godot 4 class shares no spelling.
_CLASS_ALIASES = {
    "SkyMaterial": "ProceduralSkyMaterial", "ProceduralSky": "ProceduralSkyMaterial", "PanoramaSky": "PanoramaSkyMaterial",
    "PointLight3D": "OmniLight3D", "PointLight": "OmniLight3D", "OmniLight": "OmniLight3D",
    "Spatial": "Node3D", "KinematicBody": "CharacterBody3D", "KinematicBody3D": "CharacterBody3D",
    "KinematicBody2D": "CharacterBody2D", "Particles": "GPUParticles3D", "Particles2D": "GPUParticles2D",
    "CPUParticles3DMaterial": "ParticleProcessMaterial", "ParticlesMaterial": "ParticleProcessMaterial",
    "SpatialMaterial": "StandardMaterial3D", "ProceduralSky": "ProceduralSkyMaterial",
    "WorldEnvironment3D": "WorldEnvironment", "Camera": "Camera3D", "Area": "Area3D",
    "RigidBody": "RigidBody3D", "StaticBody": "StaticBody3D", "CollisionShape": "CollisionShape3D",
    "MeshInstance": "MeshInstance3D", "DirectionalLight": "DirectionalLight3D", "SpotLight": "SpotLight3D",
    "AudioStreamPlayer2D3D": "AudioStreamPlayer3D", "PoolVector3Array": "PackedVector3Array",
    "IcosahedronMesh": "SphereMesh", "OctahedronMesh": "SphereMesh", "DodecahedronMesh": "SphereMesh",
    "BoxGeometry": "BoxMesh", "SphereGeometry": "SphereMesh", "CylinderGeometry": "CylinderMesh",
    "PlaneGeometry": "PlaneMesh", "TorusGeometry": "TorusMesh", "CapsuleGeometry": "CapsuleMesh",
    "ConeMesh": "CylinderMesh", "ConeGeometry": "CylinderMesh", "CubeMesh": "BoxMesh", "Mesh3D": "MeshInstance3D",
    "PhysicsRayQueryResult3D": "Dictionary", "PhysicsRayQueryResult2D": "Dictionary",
    "RayCastResult": "Dictionary", "ParticleMaterial": "ParticleProcessMaterial",
}


def _closest_class(name: str, names: set) -> Optional[str]:
    """Closest Godot class: known alias first, then the same CamelCase words reordered, then spelling."""
    import difflib
    if name in _CLASS_ALIASES and (_CLASS_ALIASES[name] in names or _CLASS_ALIASES[name] in ("Dictionary", "Array")):
        return _CLASS_ALIASES[name]
    words = sorted(re.findall(r"[A-Z][a-z0-9]*|\d+", name))
    for n in sorted(names):
        if sorted(re.findall(r"[A-Z][a-z0-9]*|\d+", n)) == words:
            return n
    near = difflib.get_close_matches(name, sorted(names), n=1, cutoff=0.75)
    return near[0] if near else None


def lint_types_and_consts(units_dir: Path) -> Dict[str, List[str]]:
    """{script: [unknown type names, and `const` values Godot cannot evaluate at parse time]}.

    A type is known when it is a Godot class, a class_name, an autoload, or declared in the script
    (const/enum/class); an unknown one is usually a Godot 3 or invented name (ProcessParticleMaterial
    for ParticleProcessMaterial)."""
    import difflib
    names = set(_builtins()["names"])
    if not names:
        return {}
    autoloads = _root_autoloads(units_dir)
    texts: Dict[Path, str] = {}
    for p in _script_files(units_dir):
        try:
            texts[p] = p.read_text(encoding="utf-8", errors="replace")
        except Exception:
            continue
    known = names | autoloads | {"Variant", "void"}
    for t in texts.values():
        known.update(_CLASS_NAME_RE.findall(t))
    # What the project itself defines: class_names, autoloads and PascalCase script names, so an
    # invented `GameEvents` can point at the `Events` bus that exists instead of "Godot 3 syntax".
    mine: Dict[str, str] = {}
    for p, t in texts.items():
        if "_prosper" in p.parts:
            continue
        rel = p.relative_to(units_dir).as_posix()
        for n in _CLASS_NAME_RE.findall(t):
            mine[n] = rel
        mine.setdefault("".join(w.capitalize() for w in p.stem.split("_")), rel)
    for a_name in autoloads:
        mine.setdefault(a_name, "project.godot [autoload]")
    found: Dict[str, List[str]] = {}
    for p, raw in texts.items():
        if "_prosper" in p.parts or "_fallback" in p.parts:
            continue
        code = _strip_code(raw)
        local = set(_DECL_RE.findall(code))
        bad: List[str] = []
        for a, b in _TYPE_USE_RE.findall(code):
            t = a or b
            if t in known or t in local:
                continue
            near = _closest_class(t, names)
            if near:
                msg = f"type `{t}` does not exist in Godot 4; did you mean {near}?"
            else:
                twin = next((m for m in sorted(mine, key=len) if len(m) > 3 and m != t and (m in t or t in m)), None) \
                    or (difflib.get_close_matches(t, list(mine), n=1, cutoff=0.7) or [None])[0]
                msg = (f"type `{t}` is not defined: no Godot 4 class, class_name or autoload has that name"
                       + (f"; this project defines `{twin}` ({mine[twin]}), use that name, or declare `class_name {t}`"
                          if twin else "; declare `class_name " + t + "` in a script or stop using it"))
            if msg not in bad:
                bad.append(msg)
        for name, rhs in _CONST_RE.findall(code):
            rhs = rhs.strip()
            why = None
            for call in _CALL_RE.findall(rhs):
                if call not in _CONST_CALLS and call not in known:
                    why = f"calls {call}()"
                    break
            if why is None:
                for au in autoloads:
                    if re.search(r"(?<![\w.])" + re.escape(au) + r"\s*\.", rhs):
                        why = f"reads the autoload {au}"
                        break
            if why:
                bad.append(f"`const {name}` {why}, which Godot cannot evaluate at parse time; use `var` "
                           f"(or a literal / preload) instead")
        if bad:
            found[p.relative_to(units_dir).as_posix()] = bad
    return found


def lint_godot3(units_dir: Path) -> Dict[str, List[str]]:
    """{script path: [Godot 3 constructs and their Godot 4 replacements]}."""
    found: Dict[str, List[str]] = {}
    for p in _script_files(units_dir):
        if "_prosper" in p.parts or "_fallback" in p.parts:
            continue
        try:
            code = _strip_code(p.read_text(encoding="utf-8", errors="replace"))
        except Exception:
            continue
        hits = []
        for rx, want in _GODOT3:
            m = rx.search(code)
            if m:
                hits.append(f"`{m.group(0).strip()[:40]}` is Godot 3; use {want}")
        if hits:
            found[p.relative_to(units_dir).as_posix()] = hits
    for path, msgs in lint_engine_constants(units_dir).items():
        found.setdefault(path, []).extend(msgs)
    for path, msgs in lint_types_and_consts(units_dir).items():
        found.setdefault(path, []).extend(msgs)
    return found


# `var x := expr` is a Godot 4 parse error when expr has no static type. Models write it for values that
# come out of preload().new(), instantiate(), get_node(), $Path and group lookups; `var x = expr` is always legal.
_UNTYPED_INIT = re.compile(r"^(?P<lead>[ \t]*(?:@onready[ \t]+|@export[^\n]*?[ \t]+)?var[ \t]+\w+)[ \t]*:=[ \t]*(?P<rhs>[^\n]*)$", re.M)


_PRELOAD_TYPED = re.compile(r'(?P<lead>\b(?:var|const)\s+\w+\s*:\s*)(?P<typ>\w+)(?P<mid>\s*=\s*preload\(\s*"(?P<path>[^"]+)"\s*\))')


def fix_preload_types(text: str) -> str:
    """`var s: PackedScene = preload("x.gd")` is a type error: the type follows what the file is.

    The contract tells models to write `: PackedScene` for preloaded scenes and they apply it to everything they preload
    (G7: Bolt script assigned to a PackedScene). .tscn/.scn -> PackedScene, .gd -> GDScript."""
    def sub(m):
        path, typ = m.group("path"), m.group("typ")
        want = "PackedScene" if path.endswith((".tscn", ".scn")) else "GDScript" if path.endswith(".gd") else None
        if want and typ in ("PackedScene", "GDScript", "Script", "Resource") and typ != want:
            return f"{m.group('lead')}{want}{m.group('mid')}"
        return m.group(0)
    return _PRELOAD_TYPED.sub(sub, text)


def relax_untyped_inference(units_dir: Path) -> List[str]:
    """Rewrite every `var x := <expression>` to `var x = <expression>` in the unit scripts.

    `:=` needs a statically known type, and models write it for indexing into untyped constants, method chains on
    untyped variables, get_node results and more (G7: `var count := DRONES_PER_WAVE[n]`, `var dir := (a.global_position - b.global_position).normalized()`);
    `=` is always valid. Lines that already cast (`as Type`) keep their type. Returns the files changed."""
    changed: List[str] = []
    for gd in sorted(Path(units_dir).rglob("*.gd")):
        if "_prosper" in gd.parts or ".godot" in gd.parts:
            continue
        try:
            src = gd.read_text(encoding="utf-8", errors="replace")
        except Exception:
            continue
        out = fix_preload_types(_UNTYPED_INIT.sub(
            lambda m: m.group(0) if re.search(r"\bas\s+\w+\s*(?:#.*)?$", m.group("rhs")) else f"{m.group('lead')} = {m.group('rhs')}",
            src))
        if out != src:
            gd.write_text(out, encoding="utf-8")
            changed.append(gd.name)
    return changed


# ── Singleton classes ─────────────────────────────────────────────────────────
# Models write `GameManager.register_enemy(self)` and `GameEvents.add_score(1)` as if those scripts were
# autoloads, but ship them as plain `class_name` scripts with instance functions. Godot refuses ("Cannot call
# non-static function on the class directly") and a regeneration round did not fix it three times running (G7).
# The unit's intent is a singleton: register the script as an autoload and drop its class_name (a class_name equal to
# an autoload name is an error). Skipped whenever the class is also instantiated or used as a type.

_SINGLETON_FILE = "scripts/_prosper/promoted_singletons.json"


def promoted_singletons(units_dir: Path) -> Dict[str, str]:
    """{autoload name: res:// path} promoted earlier in this assembly (kept so later register_autoloads calls keep them)."""
    import json as _json
    f = Path(units_dir) / _SINGLETON_FILE
    try:
        return dict(_json.loads(f.read_text(encoding="utf-8"))) if f.is_file() else {}
    except Exception:
        return {}


def promote_singleton_classes(units_dir: Path) -> Dict[str, str]:
    """Promote node scripts that other scripts call through their class name; returns {name: res path} for new ones."""
    import json as _json
    root = Path(units_dir)
    scripts_root = root / "scripts"
    if not scripts_root.is_dir():
        return {}
    files = [p for p in sorted(scripts_root.rglob("*.gd")) if "_prosper" not in p.parts]
    texts: Dict[Path, str] = {}
    for p in files:
        try:
            texts[p] = p.read_text(encoding="utf-8", errors="replace")
        except Exception:
            pass
    # Each assembly re-copies the unit's scripts, which brings `class_name X` back for a script promoted to an autoload in an
    # earlier assembly: strip it again, or the class and the autoload collide ("Class X hides a global script class", G7 Mech).
    for _name, _res in promoted_singletons(root).items():
        _f = root / _res[len("res://"):] if _res.startswith("res://") else None
        if _f is not None and _f.is_file():
            try:
                _t = _f.read_text(encoding="utf-8", errors="replace")
                _n = re.sub(r"^class_name\s+" + re.escape(_name) + r"[ \t]*\n?", "", _t, count=1, flags=re.M)
                if _n != _t:
                    _f.write_text(_n, encoding="utf-8")
            except Exception:
                pass
    already = set(promoted_singletons(root))
    cfg = root / "project.godot"
    if cfg.is_file():
        in_auto = False
        for line in cfg.read_text(encoding="utf-8", errors="replace").splitlines():
            st = line.strip()
            if st.startswith("["):
                in_auto = st == "[autoload]"
            elif in_auto:
                m = re.match(r"([A-Za-z_]\w*)\s*=", st)
                if m:
                    already.add(m.group(1))
    promoted: Dict[str, str] = {}
    for p, text in texts.items():
        cm = re.search(r"^class_name\s+(\w+)", text, re.M)
        em = re.search(r"^extends\s+(\w+)", text, re.M)
        if not cm or not em or cm.group(1) in already:
            continue
        name, base = cm.group(1), em.group(1)
        if base not in _builtins()["names"] or not _is_a(base, "Node"):
            continue
        members = set(re.findall(r"^func\s+([A-Za-z]\w*)", text, re.M)) | set(re.findall(r"^var\s+([A-Za-z]\w*)", text, re.M)) \
            | set(re.findall(r"^signal\s+([A-Za-z]\w*)", text, re.M))
        static_fns = set(re.findall(r"^static\s+func\s+([A-Za-z]\w*)", text, re.M))
        used_members = set()
        blocked = False
        # the script's own body: `var x: GameEvents`, `GameEvents.new()` or `is GameEvents` stop working once class_name is dropped
        _own = re.sub(r"^class_name[^\n]*\n?", "", _strip_code(text), count=1, flags=re.M)
        if re.search(r"\b" + re.escape(name) + r"\s*\.\s*new\b", _own) or \
                re.search(r"(?::[ \t]*|->[ \t]*|\bas[ \t]+|\bis[ \t]+|Array\[[ \t]*)" + re.escape(name) + r"\b", _own):
            continue
        for q, other in texts.items():
            if q == p:
                continue
            code = _strip_code(other)
            if re.search(r"\b" + re.escape(name) + r"\s*\.\s*new\b", code) or \
                    re.search(r"(?::[ \t]*|->[ \t]*|\bas[ \t]+|\bis[ \t]+|Array\[[ \t]*)" + re.escape(name) + r"\b", code):
                blocked = True
                break
            for m in re.finditer(r"\b" + re.escape(name) + r"\s*\.\s*([A-Za-z]\w*)", code):
                if m.group(1) in members and m.group(1) not in static_fns:
                    used_members.add(m.group(1))
        if blocked or not used_members:
            continue
        new = re.sub(r"^class_name\s+" + re.escape(name) + r"[ \t]*\n?", "", text, count=1, flags=re.M)
        p.write_text(new, encoding="utf-8")
        promoted[name] = "res://" + p.relative_to(root).as_posix()
    if promoted:
        allp = promoted_singletons(root)
        allp.update(promoted)
        f = root / _SINGLETON_FILE
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(_json.dumps(allp, indent=1), encoding="utf-8")
    return promoted


def infer_class_names(units_dir: Path) -> List[str]:
    """Give a script its `class_name` when other scripts use that name as a global and the filename says whose it is.

    A regeneration drops `class_name Fx` from fx.gd while player.gd still writes `Fx.spawn(...)` (G7 core_gameplay, round
    after round). fx.gd -> Fx, game_state.gd -> GameState: when exactly one script matches the undefined name by stem and
    has no class_name yet, declare it. Returns "name -> file" for each one added."""
    root = Path(units_dir)
    undefined = lint_autoloads(root)
    wanted = {n for names in undefined.values() for n in names}
    if not wanted:
        return []
    by_name: Dict[str, List[Path]] = {}
    for p in _script_files(root):
        pas = "".join(part[:1].upper() + part[1:] for part in p.stem.split("_"))
        by_name.setdefault(pas, []).append(p)
    added: List[str] = []
    for name in sorted(wanted):
        cands = by_name.get(name, [])
        if len(cands) != 1:
            continue
        p = cands[0]
        try:
            text = p.read_text(encoding="utf-8", errors="replace")
        except Exception:
            continue
        if re.search(r"^class_name\s", text, re.M):
            continue
        p.write_text(f"class_name {name}\n" + text, encoding="utf-8")
        added.append(f"{name} -> {p.relative_to(root).as_posix()}")
    return added


def uninstantiated_bodies(units_dir: Path) -> List[str]:
    """Physics-body scripts (CharacterBody*/RigidBody*/VehicleBody3D) that no other script references.

    Used as evidence when the play gate finds no body in the scene: the player script exists, nobody creates it."""
    root = Path(units_dir)
    texts: Dict[Path, str] = {}
    for p in _script_files(root):
        try:
            texts[p] = p.read_text(encoding="utf-8", errors="replace")
        except Exception:
            pass
    out: List[str] = []
    for p, text in texts.items():
        em = re.search(r"^extends\s+(\w+)", text, re.M)
        if not em or not re.match(r"(CharacterBody|RigidBody|VehicleBody)", em.group(1)):
            continue
        cn = re.search(r"^class_name\s+(\w+)", text, re.M)
        refs = [re.escape(p.name)] + ([r"\b" + re.escape(cn.group(1)) + r"\b"] if cn else [])
        if any(re.search("|".join(refs), t) for q, t in texts.items() if q != p):
            continue
        out.append(f"res://{p.relative_to(root).as_posix()} (extends {em.group(1)}" + (f", class_name {cn.group(1)}" if cn else "") + ")")
    return out
