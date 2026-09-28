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
