"""The glue's class catalog leaves out what the generated main.ts owns."""
from conductor import phaser_integration as P


def test_boot_classes_and_config_helpers_are_not_the_glues(tmp_path):
    # 6ac9d2d3: the glue was told to construct CoreEngine (which starts its own
    # Phaser.Game) and setup threw from inside the game scene.
    (tmp_path / "core_engine/core").mkdir(parents=True)
    (tmp_path / "core_engine/core/boot.ts").write_text(
        "import Phaser from 'phaser';\nexport class CoreEngine {\n  constructor(input: any) {}\n"
        "  start() { return new Phaser.Game({}); }\n}\n"
        "export function buildGameConfig(i: any) { return i; }\n")
    (tmp_path / "combat/c").mkdir(parents=True)
    (tmp_path / "combat/c/Enemy.ts").write_text(
        "export class EnemyManager {\n  constructor(scene: Phaser.Scene) {}\n  update() {}\n}\n"
        "export function spawnWave(n: number) { return n; }\n")
    assert [c["name"] for c in P.catalog(tmp_path)] == ["EnemyManager"]
    assert [h["name"] for h in P.helpers(tmp_path)] == ["spawnWave"]


def test_physics_toy_game_scene_gets_matter():
    assert "super({ key: 'game', physics: { matter: {} } });" in P._game(
        "GameScene", "game", "game_over", "main_menu", [], [], "physics_toy")
    assert "super('game');" in P._game("GameScene", "game", "game_over", "main_menu", [], [])


def test_glue_need_not_build_every_class_or_other_screens_ui():
    from conductor.phaser_integration import glue_defect
    cat = [{"name": n, "kind": "manual", "ctor": f"new {n}(x: number)", "methods": [],
            "private_members": []} for n in ("Slingshot", "SeededRng", "MenuUI")]
    head = "export async function setup(ctx) {\n"
    tail = "}\nexport function tick(ctx, t, d) {}\n"
    assert glue_defect(head + "const s = new Slingshot(1);\n" + tail, cat) is None
    none = glue_defect(head + "console.log(1);\n" + tail, cat)
    assert none and "wires none" in none and "MenuUI" not in none
    alias = glue_defect(head + "const S = Slingshot as any; new S(1);\n" + tail, cat)
    assert alias and "cast alias" in alias


def test_only_clock_shaped_updates_are_driven_by_the_scene():
    from conductor.phaser_integration import _clock_update, _game
    assert _clock_update("class A {\n  update(time: number, delta: number) {}\n}")
    assert _clock_update("class A {\n  update(_time: number, _delta: number) {}\n}")
    assert _clock_update("class A {\n  update() {}\n}")
    assert not _clock_update("class A {\n  update(sprite: SpriteLike, body: BodyLike, state: S) {}\n}")
    assert not _clock_update("class A {\n  update(player: Player) {}\n}")
    src = _game("GameScene", "game", "game_over", "main_menu", [], ["arenaBuilder"])
    assert "const CLOCK_SYSTEMS: string[] = ['arenaBuilder'];" in src
    assert "Object.values(this.ctx.sys)" not in src


def test_catalog_ignores_unit_folders_not_in_the_plan(tmp_path):
    import json
    from conductor import phaser_integration as PI
    for u in ("core_loop", "arena"):
        (tmp_path / u).mkdir()
        (tmp_path / u / "A.ts").write_text(f"export class {u.title().replace('_','')}Sys {{\n  constructor(scene: Phaser.Scene) {{}}\n}}\n")
    assert {d.name for d in PI._unit_dirs(tmp_path)} == {"core_loop", "arena"}
    (tmp_path / ".plan_units.json").write_text(json.dumps(["arena"]))
    assert {d.name for d in PI._unit_dirs(tmp_path)} == {"arena"}


def test_asset_files_with_unsafe_names_are_renamed_and_relinked(tmp_path):
    from conductor.phaser_integration import _safe_asset_paths
    d = tmp_path / "asset_manifest/assets/downloaded/bg"
    d.mkdir(parents=True)
    (d / "crypt%20of%20dracula.png").write_bytes(b"x")
    lines = ["this.load.image('bg', 'asset_manifest/assets/downloaded/bg/crypt%20of%20dracula.png');",
             "this.load.image('ok', 'asset_manifest/assets/downloaded/bg/ok.png');"]
    out = _safe_asset_paths(tmp_path, lines)
    assert "bg/crypt_of_dracula.png" in out[0] and (d / "crypt_of_dracula.png").is_file()
    assert out[1] == lines[1]


def test_classes_that_import_a_units_demo_boot_file_are_not_cataloged(tmp_path):
    from conductor import phaser_integration as PI
    d = tmp_path / "core_loop/systems"
    d.mkdir(parents=True)
    (d / "main.ts").write_text("import { VictoryScene } from './VictoryScene';\nexport const SCENE_KEYS = {};\n"
                               "export function createGame() { return new Phaser.Game({}); }\n")
    (d / "BootScene.ts").write_text("import { SCENE_KEYS } from './main';\n"
                                    "export class BootScene extends Phaser.Scene {\n  constructor() { super('boot'); }\n}\n")
    (d / "Arena.ts").write_text("export class Arena {\n  constructor(scene: Phaser.Scene) {}\n}\n")
    names = {c["name"] for c in PI.catalog(tmp_path)}
    assert "Arena" in names and "BootScene" not in names


def test_helpers_skip_files_that_import_a_demo_boot_file(tmp_path):
    from conductor import phaser_integration as PI
    d = tmp_path / "core_loop/systems"
    d.mkdir(parents=True)
    (d / "main.ts").write_text("export function createGame() { return new Phaser.Game({}); }\n")
    (d / "BootScene.ts").write_text("import { x } from './main';\nexport const ASSET_CATALOG = {};\n"
                                    "export function loadAll() {}\n")
    (d / "util.ts").write_text("export function clampHp(n: number) { return n; }\n")
    names = {h["sig"].split("(")[0] for h in PI.helpers(tmp_path, [])}
    assert "clampHp" in names and "loadAll" not in names
