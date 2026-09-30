"""Assemble a Godot seed the way a build does (flat-pack, scene contract, 3D root) into a directory
that can be exported and played: the seed's units/ tree plus the root project.godot and main.gd the
pipeline scaffolds around every build.

    python -m conductor.skill_seeds.assemble_godot_seed conductor/skill_seeds/godot__arena_3d__small OUT_DIR
"""
from __future__ import annotations

import shutil
import sys
from pathlib import Path
from types import SimpleNamespace

ROOT_PROJECT = """[application]

config/name="Prosper Game"
run/main_scene="res://Main.tscn"
config/autoload/Prosper="*res://main.gd"

[display]

window/size/viewport_width=960
window/size/viewport_height=540
window/stretch/mode="canvas_items"

[rendering]

renderer/rendering_method="gl_compatibility"
environment/defaults/default_clear_color=Color(0.1, 0.1, 0.12, 1)
"""
ROOT_MAIN = "extends Node\n# Prosper boot autoload.\n"


def assemble(seed_dir: Path, out_dir: Path, dimension: str = "3d") -> dict:
    from core import godot_scenes as gs
    from core.godot_wirer import assemble_godot

    out_dir = Path(out_dir)
    if out_dir.exists():
        shutil.rmtree(out_dir)
    shutil.copytree(Path(seed_dir) / "units", out_dir)
    (out_dir / "project.godot").write_text(ROOT_PROJECT, encoding="utf-8")
    (out_dir / "main.gd").write_text(ROOT_MAIN, encoding="utf-8")
    ids = sorted(p.name for p in out_dir.iterdir() if p.is_dir())
    required = gs.manifest([SimpleNamespace(id=i) for i in ids])
    return assemble_godot(out_dir, "godot", required_scenes=required, dimension=dimension)


if __name__ == "__main__":
    rep = assemble(Path(sys.argv[1]), Path(sys.argv[2]))
    print({k: rep.get(k) for k in ("status", "reason", "wired_units", "scenes_synthesized", "scene_defects",
                                   "autoload_defects", "godot3_defects")})
