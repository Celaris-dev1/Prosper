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


def test_private_init_reexported_in_a_list_gets_setup_and_empty_tick():
    from conductor import phaser_integration as phi
    src = ("function init(ctx: GameContext): void {}\nfunction cleanup(ctx: GameContext): void {}\n"
           "export {\n  init,\n  cleanup,\n};\n")
    out = phi.adapt_glue_exports(src)
    assert "export async function setup(ctx: GameContext): Promise<void> { await init(ctx); }" in out
    assert "export function tick(" in out
    assert phi.glue_defect(out, []) is None


def test_glue_with_working_setup_and_tick_is_left_alone():
    from conductor import phaser_integration as phi
    src = "export async function setup(ctx){}\nexport function tick(ctx,t,d){}\n"
    assert phi.adapt_glue_exports(src) == src


def test_two_ambiguous_init_functions_are_not_guessed():
    from conductor import phaser_integration as phi
    src = "function initA(ctx: C){}\nfunction startB(ctx: C){}\n"
    assert "setup" not in phi.adapt_glue_exports(src)


def test_generated_preloader_and_systems_are_not_placeholder_art(tmp_path):
    root = tmp_path / "units"
    _manifest(root)
    ip = root / "integration_pass"
    (ip / "integration_pass" / "scenes").mkdir(parents=True)
    (ip / "integration_pass" / "systems.ts").write_text("export {};\n")
    (ip / "integration_pass" / "scenes" / "PreloaderScene.ts").write_text(
        "const a = this.add.rectangle(1,1,1,1);\nconst b = this.add.rectangle(2,2,2,2);\n")
    (ip / "integration_pass" / "glue.ts").write_text("export function setup(){}\n")
    unit = N(id="integration_pass", platform="phaser")
    written = ["integration_pass/scenes/PreloaderScene.ts", "integration_pass/glue.ts"]
    assert builder._placeholder_art_defect(unit, ip, written, root) is None


def _cat_entry(**kw):
    base = {"name": "Level", "kind": "manual", "base": "", "ctor": "new Level(scene: Phaser.Scene)",
            "opts_required": [], "own_sprite_keys": [], "methods": ["load(n: number): void", "get size"],
            "private_members": ["scene"]}
    base.update(kw)
    return base


def test_glue_calling_a_method_the_class_lacks_is_rejected_with_the_real_list():
    from conductor import phaser_integration as phi
    glue = ("export async function setup(ctx){ const level = new Level(ctx.scene); level.getCurrentRoom(); }\n"
            "export function tick(){}\n")
    d = phi.glue_defect(glue, [_cat_entry()])
    assert d and "level.getCurrentRoom()" in d and "load" in d


def test_glue_calling_real_methods_or_guarded_ones_passes_and_inherited_classes_are_skipped():
    from conductor import phaser_integration as phi
    ok = ("export async function setup(ctx){ const level = new Level(ctx.scene); level.load(1); level.destroy?.(); }\n"
          "export function tick(){}\n")
    assert phi.glue_defect(ok, [_cat_entry()]) is None
    inh = ("export async function setup(ctx){ const level = new Level(ctx.scene); level.setDepth(3); }\n"
           "export function tick(){}\n")
    assert phi.glue_defect(inh, [_cat_entry(base="Phaser.GameObjects.Container")]) is None


def test_manager_extending_scene_is_told_to_stop_being_a_scene(tmp_path):
    u = tmp_path / "units" / "deck_management"
    u.mkdir(parents=True)
    (u / "deck.ts").write_text(
        "import { Scene } from 'phaser';\nexport class DeckManagementScene extends Scene {\n"
        "  constructor() {\n    super({ key: 'DeckManagementScene' });\n  }\n}\n")
    plan = {"boot": "preloader", "scenes": [{"key": "preloader", "transitions_to": ["game"]},
                                            {"key": "game", "transitions_to": []}]}
    r = verify_l1._scene_flow_check(N(id="deck_management", platform="phaser"), u, plan)
    assert r.exit_code == 1
    assert "do not extend Phaser.Scene" in r.stdout_excerpt


def test_scene_width_height_state_need_not_be_provided_by_the_glue():
    from conductor import addons
    chosen = [{"id": "bombs_shield", "needs": ["scene", "width", "height", "state"]}]
    assert addons.provide_defect("export function setup(ctx){}", chosen) == ""
    chosen = [{"id": "boss", "needs": ["scene", "addLevels"]}]
    assert "addLevels" in addons.provide_defect("export function setup(ctx){ ctx.host.provide({}); }", chosen)


def test_uninstalled_npm_package_fails_l1_but_phaser_node_and_tests_pass(tmp_path):
    root = _units(tmp_path)
    f = root / "life_system"
    (f / "schema.ts").write_text("import { z } from 'zod';\nexport const s = z.object({});\n")
    r = verify_l1._js_import_integrity_check(N(id="life_system", platform="phaser"), f)
    assert r.exit_code == 1 and "package 'zod' is not available" in r.stdout_excerpt
    (f / "schema.ts").write_text("import Phaser from 'phaser';\nimport assert from 'node:assert';\nexport const s = 1;\n")
    (f / "a.test.ts").write_text("import { test } from 'vitest';\n")
    r = verify_l1._js_import_integrity_check(N(id="life_system", platform="phaser"), f)
    assert "is not available" not in (r.stdout_excerpt or "")


def test_import_of_a_file_a_real_sibling_unit_never_wrote_fails_l1(tmp_path):
    root = _units(tmp_path)
    (root / "score_system" / "real.ts").write_text("export const r = 1;\n")
    f = root / "life_system"
    (f / "a.ts").write_text("import { logger } from 'score_system/src/utils/logger';\nexport const x = 1;\n")
    r = verify_l1._js_import_integrity_check(N(id="life_system", platform="phaser"), f)
    assert r.exit_code == 1 and "has no such file" in r.stdout_excerpt
    (f / "a.ts").write_text("import { r } from 'score_system/real';\nexport const x = r;\n")
    r = verify_l1._js_import_integrity_check(N(id="life_system", platform="phaser"), f)
    assert "has no such file" not in (r.stdout_excerpt or "")


def test_scene_owning_unit_that_invents_level_scenes_is_told_levels_are_state(tmp_path):
    u = tmp_path / "units" / "scene_management"
    u.mkdir(parents=True)
    (u / "level1.ts").write_text(
        "import { Scene } from 'phaser';\nexport class Level1 extends Scene {\n"
        "  constructor() {\n    super({ key: 'level1' });\n  }\n}\n")
    plan = {"boot": "preloader", "scenes": [{"key": "preloader", "transitions_to": ["game"]},
                                            {"key": "game", "transitions_to": []}]}
    r = verify_l1._scene_flow_check(N(id="scene_management", platform="phaser"), u, plan)
    assert r.exit_code == 1 and "state inside the declared 'game' scene" in r.stdout_excerpt
    assert "do not extend Phaser.Scene" not in r.stdout_excerpt


def test_glue_importing_names_systems_does_not_export_gets_the_real_list():
    from conductor import phaser_integration as phi
    systems = ("export { CombatSystem, PauseSystem };\nexport type { Card } from './x';\n"
               "export interface Systems {}\nexport const SCENE_KEYS = {};\n")
    assert phi.systems_exports(systems) == {"CombatSystem", "PauseSystem", "Card", "Systems", "SCENE_KEYS"}
    glue = ("import { PlayerController, CombatSystem } from './systems';\n"
            "export async function setup(ctx){ new CombatSystem(ctx.scene); }\nexport function tick(){}\n")
    d = phi.glue_defect(glue, [], systems)
    assert d and "PlayerController" in d and "CombatSystem, " in d and "inline in glue.ts" in d
    ok = glue.replace("PlayerController, ", "")
    assert phi.glue_defect(ok, [], systems) is None


def test_glob_require_fails_l1_and_js_specifier_resolves_to_ts_file(tmp_path):
    root = _units(tmp_path)
    f = root / "life_system"
    (f / "loader.ts").write_text("const s = require('./scenes/**/*Scene');\nexport const x = s;\n")
    r = verify_l1._js_import_integrity_check(N(id="life_system", platform="phaser"), f)
    assert r.exit_code == 1 and "cannot be bundled" in r.stdout_excerpt
    (f / "loader.ts").write_text("import { r } from 'score_system/sub/index.js';\nexport const x = r;\n")
    (root / "score_system" / "sub").mkdir()
    (root / "score_system" / "sub" / "index.ts").write_text("export const r = 1;\n")
    r = verify_l1._js_import_integrity_check(N(id="life_system", platform="phaser"), f)
    assert "has no such file" not in (r.stdout_excerpt or "")


def test_template_literal_require_fails_l1(tmp_path):
    root = _units(tmp_path)
    f = root / "life_system"
    (f / "loader.ts").write_text("export const l = (k: string) => new (require(`./scenes/${k}Scene`).default)();\n")
    r = verify_l1._js_import_integrity_check(N(id="life_system", platform="phaser"), f)
    assert r.exit_code == 1 and "cannot be bundled" in r.stdout_excerpt


def test_unmet_addons_are_named_and_dropped_from_a_generated_build(tmp_path):
    from conductor import addons
    chosen = [{"id": "boss", "needs": ["scene", "addLevels"], "opts": {}},
              {"id": "hud_pack", "needs": ["scene", "width"], "opts": {}}]
    glue = "export function setup(ctx){ ctx.host.provide({ other: 1 }); }\nexport function tick(){}\n"
    bad = addons.unmet_addons(glue, chosen)
    assert [a["id"] for a in bad] == ["boss"]
    d = tmp_path / "addons"
    (d / "boss").mkdir(parents=True)
    (d / "boss" / "index.ts").write_text("x")
    (d / "hud_pack").mkdir()
    addons.drop_addons(d, chosen, bad)
    assert not (d / "boss").exists() and (d / "hud_pack").exists()
    idx = (d / "index.ts").read_text()
    assert "hud_pack" in idx and "boss" not in idx
    ok = "export function setup(ctx){ ctx.host.provide({ addLevels: 1 }); }\nexport function tick(){}\n"
    assert addons.unmet_addons(ok, chosen) == []


def test_glue_imports_of_missing_files_repoint_to_systems(tmp_path):
    from conductor import phaser_integration as phi
    glue_dir = tmp_path / "integration_pass"
    (glue_dir / "scenes").mkdir(parents=True)
    (glue_dir / "scenes" / "GameScene.ts").write_text("export type GameContext = {};\n")
    systems = "export { City, Missile };\nexport { AMMO_CONSTANTS } from '../../ammo_system/c';\n"
    glue = ("import Phaser from 'phaser';\n"
            "import { GameContext } from './scenes/GameScene';\n"
            "import { City } from './components/city';\n"
            "import type { Missile } from './components/missile';\n"
            "import { AMMO_CONSTANTS } from './systems/ammo/constants';\n"
            "import { Nope } from './components/nope';\n")
    out, n = phi.repair_glue_imports(glue, systems, glue_dir)
    assert n == 3
    assert "import { City } from './systems';" in out
    assert "import type { Missile } from './systems';" in out
    assert "import { AMMO_CONSTANTS } from './systems';" in out
    assert "./scenes/GameScene" in out and "./components/nope" in out


def test_statement_calls_to_missing_system_methods_become_optional():
    from conductor import phaser_integration as phi
    cat = [{"name": "SoundHandlers", "kind": "auto", "methods": ["playButtonClick()", "stopSound()"],
            "private_members": []}]
    glue = ("export function setup(ctx) {\n"
            "  ctx.sys.soundHandlers.playButtonClick();\n"
            "  ctx.sys.soundHandlers.playCorrectAnswer();\n"
            "  const x = ctx.sys.soundHandlers.playIncorrectAnswer();\n}\n")
    out, n = phi.guard_unknown_calls(glue, cat)
    assert n == 1
    assert "playCorrectAnswer?.();" in out
    assert "playButtonClick();" in out
    assert "const x = ctx.sys.soundHandlers.playIncorrectAnswer();" in out
    assert phi.glue_defect(out, cat) is None or "does not have" in phi.glue_defect(out, cat)


def test_guard_covers_local_aliases_of_a_system():
    from conductor import phaser_integration as phi
    cat = [{"name": "InputManager", "kind": "auto", "methods": ["getCursors()"], "private_members": []}]
    glue = "const im = ctx.sys.inputManager;\nim.setDragHandler(fn);\nim.getCursors();\n"
    out, n = phi.guard_unknown_calls(glue, cat)
    assert n == 1 and "im.setDragHandler?.(fn);" in out and "im.getCursors();" in out


def test_missing_systems_names_get_stand_ins():
    """6654a559 / ec54909a: glue imported an invented class from './systems' three regens running."""
    from conductor import phaser_integration as phi
    systems = "export class GridSystem {}\nexport class UnitSystem {}\nexport function createSystems() {}\n"
    glue = ("import Phaser from 'phaser';\nimport { GridSystem, UnitSystem, BattleSystem } from './systems';\n"
            "const b: BattleSystem = ctx.sys.battleSystem ?? new BattleSystem(scene);\n")
    out, names = phi.shim_missing_names(glue, systems)
    assert names == ["BattleSystem"]
    assert "import { GridSystem, UnitSystem } from './systems';" in out
    assert "type BattleSystem = any;" in out and "const BattleSystem: any = class" in out
    assert out.index("const BattleSystem") > out.index("from './systems'")
    # nothing to shim: untouched
    ok = "import { GridSystem } from './systems';\nlet a = 1;\n"
    assert phi.shim_missing_names(ok, systems) == (ok, [])


def test_import_with_only_missing_names_is_dropped():
    from conductor import phaser_integration as phi
    systems = "export class GridSystem {}\n"
    out, names = phi.shim_missing_names("import { Nope } from './systems';\nlet a = 1;\n", systems)
    assert names == ["Nope"] and "from './systems'" not in out.split("// stand-in")[0]
