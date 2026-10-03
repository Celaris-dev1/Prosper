"""The shared Phaser add-ons (common_phaser): selection by template and scale, the contract lint, and the wiring of the four new seeds."""
from pathlib import Path

import pytest

from conductor import addons

SEEDS = Path(__file__).resolve().parents[1] / "conductor" / "skill_seeds"
GENRES = ["runner", "survivors", "breakout", "twinstick"]
IDS = {"leaderboard", "achievements", "daily_challenge", "accessibility"}


def test_contract_lint_is_clean():
    assert addons.lint(["common_phaser"]) == []


@pytest.mark.parametrize("genre", GENRES)
def test_small_gets_none_and_medium_gets_all_four(genre):
    t = f"phaser.{genre}.small"
    assert addons.select(genre, "small", "", template=t) == []
    assert {a["id"] for a in addons.select(genre, "medium", "", template=t)} == IDS


def test_other_phaser_templates_and_three_js_do_not_get_them():
    assert not {a["id"] for a in addons.select("platformer", "large", "", template="phaser.platformer.small")} & IDS
    assert not {a["id"] for a in addons.select("racing_3d", "large", "", template="threejs.racing_3d.small")} & IDS


@pytest.mark.parametrize("genre", GENRES)
def test_seeds_are_wired_and_mediums_carry_the_add_ons(genre):
    ip = SEEDS / f"phaser__{genre}__small/units/integration_pass/integration_pass"
    scene = (ip / "scenes/GameScene.ts").read_text()
    assert "startAddons(" in scene and "this.ad.update(" in scene and "this.ad.end(" in scene and "runSeed()" in scene
    assert (ip / "addons_glue.ts").is_file() and (ip / "addons/host.ts").is_file()
    med = SEEDS / f"phaser__{genre}__medium/units/integration_pass/integration_pass/addons"
    assert {p.name for p in med.iterdir() if p.is_dir()} == IDS
    idx = (med / "index.ts").read_text()
    assert all(i in idx for i in IDS)
    assert "daily_challenge" not in (ip / "addons/index.ts").read_text()     # the small seed installs none


def test_glue_copies_are_identical_to_the_master():
    master = (Path(addons.__file__).parent / "runtime" / "addons_glue.ts").read_text()
    for g in GENRES:
        assert (SEEDS / f"phaser__{g}__small/units/integration_pass/integration_pass/addons_glue.ts").read_text() == master
