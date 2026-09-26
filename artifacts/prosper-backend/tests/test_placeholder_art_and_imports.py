"""Gameplay units must render the loaded textures, and the L1 import check
must accept TS inline `type` imports."""
import json
from pathlib import Path

from conductor.builder import _placeholder_art_defect
from conductor.models import Unit, UnitKind
from conductor.verify_l1 import _js_import_integrity_check


def _units_root(tmp_path: Path) -> Path:
    root = tmp_path / "units"
    mf = root / "asset_manifest" / "assets" / "manifest.json"
    mf.parent.mkdir(parents=True)
    mf.write_text(json.dumps({"sourced": [
        {"entity_id": "ground_top", "local_path": "assets/downloaded/ground_top/t.png"},
        {"entity_id": "player_idle", "local_path": "assets/downloaded/player_idle/p.png"},
        {"entity_id": "sfx_jump", "local_path": "assets/downloaded/sfx_jump/j.ogg"},
    ]}))
    return root


def _unit(uid="level_system"):
    return Unit(id=uid, title=uid, kind=UnitKind.SERVICE, summary="level", platform="phaser")


def test_shapes_without_texture_keys_are_a_defect(tmp_path):
    root = _units_root(tmp_path)
    d = root / "level_system"
    (d / "systems").mkdir(parents=True)
    (d / "systems" / "level.ts").write_text(
        "scene.add.rectangle(0,0,32,32,0x00ff00); scene.add.triangle(0,0,0,1,1,0,1,1,0xff0000);")
    msg = _placeholder_art_defect(_unit(), d, ["systems/level.ts"], root)
    assert msg and "ground_top" in msg and "sfx_jump" not in msg


def test_texture_keys_used_is_fine(tmp_path):
    root = _units_root(tmp_path)
    d = root / "level_system"
    (d / "systems").mkdir(parents=True)
    (d / "systems" / "level.ts").write_text(
        "platforms.create(x, y, 'ground_top'); this.add.rectangle(0,0,10,10,0); this.add.circle(0,0,3,0);")
    assert _placeholder_art_defect(_unit(), d, ["systems/level.ts"], root) is None
    # The preloader unit itself is exempt.
    assert _placeholder_art_defect(_unit("asset_system"), d, ["systems/level.ts"], root) is None


def test_ts_inline_type_import_resolves(tmp_path):
    d = tmp_path / "player_controller"
    (d / "systems").mkdir(parents=True)
    (d / "systems" / "movement.ts").write_text(
        "export interface BodyLike { x: number }\nexport class Movement {}\n")
    (d / "systems" / "factory.ts").write_text(
        "import { Movement, type BodyLike } from './movement.js';\n")
    r = _js_import_integrity_check(_unit("player_controller"), d)
    assert r.exit_code == 0, r.stdout_excerpt


def test_scene_flow_failure_names_valid_keys_and_definition(tmp_path):
    from conductor.verify_l1 import _scene_flow_check
    d = tmp_path / "core_config"
    (d / "systems").mkdir(parents=True)
    (d / "scenes").mkdir()
    (d / "systems" / "constants.ts").write_text(
        "export const SCENE_KEYS = {\n  MENU: 'menu',\n  GAME: 'game',\n} as const;\n")
    (d / "scenes" / "MenuScene.ts").write_text(
        "import { SCENE_KEYS } from '../systems/constants';\n"
        "export class MenuScene extends Phaser.Scene { constructor() { super(SCENE_KEYS.MENU); } }\n")
    plan = {"boot": "main_menu", "scenes": [{"key": "main_menu"}, {"key": "game"}]}
    r = _scene_flow_check(_unit("core_config"), d, plan)
    assert r.exit_code == 1
    assert "systems/constants.ts" in r.stdout_excerpt
    assert "game, main_menu" in r.stdout_excerpt
