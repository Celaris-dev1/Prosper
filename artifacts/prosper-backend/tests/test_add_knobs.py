"""The knob generator for the older Phaser seeds: every spec'd seed is wired (config.json, preloader, glue, menu, pack knobs) and the generator is idempotent."""
import json
import re
import shutil
from pathlib import Path

import pytest

from conductor.skill_seeds import add_knobs as K

SEEDS = Path(K.SEEDS)


@pytest.mark.parametrize("seed", sorted(K.SPECS))
def test_seed_is_wired(seed):
    d = SEEDS / seed
    ip = d / "units/integration_pass/integration_pass"
    cfg = json.loads((d / "units/asset_manifest/config.json").read_text())
    glue = (ip / "glue.ts").read_text()
    pre = (ip / "scenes/PreloaderScene.ts").read_text()
    menu = (ip / "scenes/MainMenuScene.ts").read_text()
    assert "export function applyKnobs" in glue and "applyKnobs(this.cache.json.get('config')" in pre and "load.json('config'" in pre
    assert "cache.json.get('config')" in menu and cfg["title"] in menu
    for k in K.SPECS[seed]["numeric"]:
        assert re.search(rf"^let {k['const']} = ", glue, flags=re.M), f"{k['const']} should be mutable"
        assert f"c.{k['key']}" in glue and k["key"] in cfg
    knobs = {x["key"]: x for x in json.loads((d / "pack.json").read_text())["knobs"]}
    assert set(knobs) == set(cfg), (set(knobs) ^ set(cfg))
    for key, v in cfg.items():
        assert knobs[key]["default"] == v and knobs[key]["name"] == knobs[key]["name"].lower()
        if "min" in knobs[key]:
            assert knobs[key]["min"] <= v <= knobs[key]["max"]


def test_generator_is_idempotent(tmp_path, monkeypatch):
    seed = "phaser__card_game__small"
    dst = tmp_path / seed
    shutil.copytree(SEEDS / seed, dst, ignore=shutil.ignore_patterns("assets", "*.png", "*.ogg", "node_modules", "phaser.min.js", "main.js"))
    monkeypatch.setattr(K, "SEEDS", tmp_path)
    snap = lambda: {str(p.relative_to(dst)): p.read_text() for p in dst.rglob("*") if p.is_file() and p.suffix in (".ts", ".json")}
    K.apply(seed, K.SPECS[seed])
    first = snap()
    K.apply(seed, K.SPECS[seed])
    assert snap() == first
    assert first["units/integration_pass/integration_pass/glue.ts"].count("export function applyKnobs") == 1
    assert first["units/integration_pass/integration_pass/scenes/PreloaderScene.ts"].count("applyKnobs(") == 1


def test_a_changed_seed_shape_fails_loudly(tmp_path, monkeypatch):
    seed = "phaser__card_game__small"
    dst = tmp_path / seed
    shutil.copytree(SEEDS / seed, dst, ignore=shutil.ignore_patterns("assets", "*.png", "*.ogg", "node_modules", "phaser.min.js", "main.js"))
    glue = dst / "units/integration_pass/integration_pass/glue.ts"
    glue.write_text(re.sub(r"(const|let) ENEMY_TURN_DELAY = [0-9]+;", "", glue.read_text()))
    monkeypatch.setattr(K, "SEEDS", tmp_path)
    with pytest.raises(ValueError, match="ENEMY_TURN_DELAY"):
        K.apply(seed, K.SPECS[seed])
