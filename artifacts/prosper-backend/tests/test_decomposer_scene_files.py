"""A non-scene system must not declare files under scenes/: the builder wrote a Phaser Scene for it and scene_flow parked the unit."""
from conductor.decomposer import GameDecomposer
from conductor.models import GameSystemUnit, UnitKind


def _unit(uid, files):
    return GameSystemUnit(id=uid, title=uid, kind=UnitKind.SERVICE, summary="s", platform="phaser+js", genre="shooter",
                          output_files=files, deliverables=list(files))


PLAN = {"engine": "phaser", "scenes": [{"key": "main_menu"}, {"key": "game"}, {"key": "game_over"}]}


def test_service_files_under_scenes_move_to_the_unit_folder():
    u = _unit("projectile_system", ["src/scenes/projectile_system.js", "src/scenes/projectile_physics.js", "tests/projectile.test.js"])
    out = GameDecomposer._demote_non_scene_files([u], "phaser+js", PLAN)[0]
    assert out.output_files == ["systems/projectile_system/projectile_system.js", "systems/projectile_system/projectile_physics.js", "tests/projectile.test.js"]
    assert out.deliverables == out.output_files


def test_a_real_scene_file_keeps_its_place():
    u = _unit("menu_system", ["src/scenes/main_menu.js", "src/scenes/GameOverScene.js", "src/scenes/helper.js"])
    out = GameDecomposer._demote_non_scene_files([u], "phaser+js", PLAN)[0]
    assert out.output_files == ["src/scenes/main_menu.js", "src/scenes/GameOverScene.js", "systems/menu_system/helper.js"]


def test_integration_pass_and_other_engines_are_left_alone():
    ip = _unit("integration_pass", ["src/scenes/anything.js"])
    assert GameDecomposer._demote_non_scene_files([ip], "phaser+js", PLAN)[0].output_files == ["src/scenes/anything.js"]
    g = _unit("combat", ["scenes/combat.tscn"])
    assert GameDecomposer._demote_non_scene_files([g], "godot+gdscript", PLAN)[0].output_files == ["scenes/combat.tscn"]


def test_ammo_is_not_an_mmo():
    from conductor.decomposer import GameDecomposer
    d = GameDecomposer.__new__(GameDecomposer)
    desc = ("A small desert zombie shooter game: a survivor shoots hordes of zombies "
            "from a top-down view, ammo and reload, health pickups, wave counter.")
    assert d._classify_scale(desc, "shooter", False, 0)["name"] != "mmo"
    assert d._classify_scale("an MMO with thousands of players", "rpg", True, 2000)["name"] == "mmo"
