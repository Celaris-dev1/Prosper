"""The scene contract is read from Scene subclasses only."""
from conductor.service import ConductorService as C


def test_only_scene_subclasses_count(tmp_path):
    (tmp_path / "main.js").write_text(
        "var WoodBlock = class extends Block {\n  constructor(s) { super('wood', s); }\n};\n"
        "var MainMenuScene = class extends Phaser17.Scene {\n  constructor() { super('main_menu'); }\n};\n"
        "var GameScene = class extends Phaser17.Scene {\n  constructor() { super({ key: 'game' }); }\n};\n")
    assert C._scenes_from_tree(tmp_path) == ["main_menu", "game"]
