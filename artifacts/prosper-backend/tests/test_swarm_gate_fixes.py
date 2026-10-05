"""Gate fixes found by reading the failures of the 2D swarm."""
import asyncio
from pathlib import Path
from types import SimpleNamespace as N

from conductor import builder, verify_l1


def _units(tmp_path):
    root = tmp_path / "units"
    for u in ("life_system", "score_system", "contracts"):
        (root / u).mkdir(parents=True)
    return root


def test_import_of_a_unit_that_does_not_exist_fails_l1(tmp_path):
    root = _units(tmp_path)
    f = root / "life_system" / "systems" / "life_system"
    f.mkdir(parents=True)
    (f / "loss.ts").write_text("import { logger } from 'core_config/src/utils/logger';\nexport const x = 1;\n")
    r = verify_l1._js_import_integrity_check(N(id="life_system", platform="phaser"), root / "life_system")
    assert r.exit_code == 1
    assert "no unit named 'core_config'" in r.stdout_excerpt


def test_import_of_a_real_sibling_and_of_npm_packages_still_passes(tmp_path):
    root = _units(tmp_path)
    (root / "score_system" / "score.ts").write_text("export const s = 1;\n")
    f = root / "life_system"
    (f / "a.ts").write_text(
        "import Phaser from 'phaser';\nimport { s } from 'score_system/score';\nimport x from 'socket.io-client';\n")
    r = verify_l1._js_import_integrity_check(N(id="life_system", platform="phaser"), f)
    assert "no unit named" not in (r.stdout_excerpt or "")


def _manifest(root):
    m = root / "asset_manifest" / "assets"
    m.mkdir(parents=True)
    (m / "manifest.json").write_text('{"sourced":[{"entity_id":"enemy_fighter","local_path":"a.png"}]}')


def test_menu_buttons_drawn_as_rectangles_are_not_placeholder_art(tmp_path):
    root = tmp_path / "units"
    ui = root / "ui_system" / "systems" / "ui"
    ui.mkdir(parents=True)
    _manifest(root)
    (ui / "menus.ts").write_text(
        "export function menu(s){ const b=s.add.rectangle(1,1,2,2,0); b.setInteractive();"
        " s.add.text(1,1,'Play'); s.add.rectangle(3,3,2,2,0); }")
    u = N(id="ui_system", platform="phaser+js")
    assert builder._placeholder_art_defect(u, root / "ui_system", ["systems/ui/menus.ts"], root) is None


def test_entity_stand_ins_are_still_placeholder_art(tmp_path):
    root = tmp_path / "units"
    d = root / "enemy_system"
    d.mkdir(parents=True)
    _manifest(root)
    (d / "enemies.ts").write_text("export class E{ make(s){ s.add.rectangle(1,1,2,2,0); s.add.circle(1,1,3,0); } }")
    u = N(id="enemy_system", platform="phaser+js")
    assert "PLACEHOLDER_ART" in builder._placeholder_art_defect(u, d, ["enemies.ts"], root)
