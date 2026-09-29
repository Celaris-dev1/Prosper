"""Scale-up add-ons: selection by size, generated files, GameScene hooks."""
import json
from pathlib import Path

from conductor import addons as A
from conductor import phaser_integration as P


def _fake_family(root: Path) -> None:
    fam = root / "side_view"
    for aid, scales, kw in (("boss", ["medium", "large"], ["boss"]),
                            ("extra_levels", ["large"], []),
                            ("secrets", ["large"], ["secret"])):
        d = fam / aid
        d.mkdir(parents=True)
        (d / "addon.json").write_text(json.dumps({
            "id": aid, "summary": aid, "scales": scales, "keywords": kw, "needs": ["player"],
            "options": {"default": {"hp": 10}, "large": {"hp": 30}}}))
        (d / "index.ts").write_text(f"export const addon = {{ id: '{aid}', needs: ['player'], install() {{}} }};\n")
    (fam / "CAPS.md").write_text("player: Phaser.Physics.Arcade.Sprite")


def test_select_by_scale_and_keywords(tmp_path, monkeypatch):
    _fake_family(tmp_path)
    monkeypatch.setattr(A, "ROOT", tmp_path)
    assert [a["id"] for a in A.select("side_view", "small")] == []
    assert [a["id"] for a in A.select("side_view", "small", "a jumping game with a secret boss")] == ["boss", "secrets"]
    assert [a["id"] for a in A.select("side_view", "medium")] == ["boss"]
    large = A.select("side_view", "large")
    assert [a["id"] for a in large] == ["boss", "extra_levels", "secrets"]
    assert large[0]["opts"] == {"hp": 30}
    assert A.select("side_view", "medium")[0]["opts"] == {"hp": 10}
    assert A.select("no_such_family", "large") == []


def test_files_and_glue_block(tmp_path, monkeypatch):
    _fake_family(tmp_path)
    monkeypatch.setattr(A, "ROOT", tmp_path)
    chosen = A.select("side_view", "medium")
    files = dict(A.files(chosen))
    assert "integration_pass/addons/host.ts" in files and "class AddonHost" in files["integration_pass/addons/host.ts"]
    idx = files["integration_pass/addons/index.ts"]
    assert "import { addon as a_boss } from './boss/index';" in idx and '[a_boss, {"hp": 10}]' in idx
    assert "integration_pass/addons/boss/index.ts" in files
    block = A.glue_block("side_view", chosen)
    assert "ctx.host.provide({ player })" in block and "player: Phaser.Physics.Arcade.Sprite" in block
    assert A.glue_block("side_view", []) == ""
    # no add-ons: the runtime and an empty list are still emitted
    empty = dict(A.files([]))
    assert "ADDONS: Array<[AddonModule, Record<string, any>]> = [\n];" in empty["integration_pass/addons/index.ts"]


def test_game_scene_hooks():
    src = P._game("GameScene", "game", "game_over", "main_menu", [], [])
    assert "import { AddonHost, AddonRunner } from '../addons/host';" in src
    assert "this.ctx.host = new AddonHost(this, this.ctx);" in src
    assert "this.addons!.installAll(); this.ready = true;" in src
    assert src.index("glue.tick(this.ctx, time, delta);") < src.index("this.addons!.update(time, delta);")
    assert "host: AddonHost;" in src


def test_shipped_addons_are_contract_consistent():
    """addon.json == index.ts needs, every host.cap() is declared, every need documented."""
    assert A.lint() == []


def test_provide_defect_names_missing_capabilities():
    chosen = [{"id": "boss", "needs": ["scene", "player", "addScore"]}]
    ok = "ctx.host.provide({ scene, player: p, // note\n addScore(n) { x(n, 1); } });"
    assert A.provide_defect(ok, chosen) == ""
    bad = A.provide_defect("h.provide({ scene, player });", chosen)
    assert "addScore" in bad and "UNWIRED_INTEGRATION" in bad
    assert "never calls" in A.provide_defect("export function setup() {}", chosen)
    # keys built elsewhere cannot be judged statically
    assert A.provide_defect("host.provide(caps);", chosen) == ""
