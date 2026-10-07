from pathlib import Path

from conductor import brief_lint as bl

KNOWN = {"Bench Breakout Plus", "Pipeline Test Runner 2", "Swarm 004 Cookie Restaurant"}


def _build(tmp_path, menu_title, extra=""):
    d = tmp_path / "units" / "integration_pass" / "scenes"
    d.mkdir(parents=True)
    (d / "MainMenuScene.ts").write_text(f"this.add.text(10, 10, '{menu_title}');\n{extra}", encoding="utf-8")
    return tmp_path / "units"


def test_own_title_passes(tmp_path):
    u = _build(tmp_path, "Swarm 026 Desert Zombie Shooter")
    assert bl.lint(u, "Swarm 026 Desert Zombie Shooter", KNOWN)["ok"]


def test_foreign_title_fails(tmp_path):
    u = _build(tmp_path, "Bench Breakout Plus")
    r = bl.lint(u, "Swarm 026 Desert Zombie Shooter", KNOWN)
    assert not r["ok"] and r["findings"][0]["check"] == "foreign-title"


def test_generic_swarm_name_of_another_run_fails(tmp_path):
    u = _build(tmp_path, "SWARM 007 SPACE STATION STEALTH")
    assert not bl.lint(u, "Swarm 049 Forest Roguelite", set())["ok"]


def test_title_missing(tmp_path):
    u = _build(tmp_path, "Press start")
    r = bl.lint(u, "Swarm 029 Cooking Quiz", set())
    assert any(f["check"] == "title-missing" for f in r["findings"])


def test_nan_text_fails_but_typeof_does_not(tmp_path):
    u = _build(tmp_path, "Cooking Quiz", "t.setText('wheat NaN carrot NaN');")
    assert any(f["check"] == "bad-text" for f in bl.lint(u, "Swarm 029 Cooking Quiz", set())["findings"])
    u2 = _build(tmp_path / "b", "Cooking Quiz", "if (typeof x === 'undefined') {}")
    assert bl.lint(u2, "Swarm 029 Cooking Quiz", set())["ok"]


def test_runtime_texts(tmp_path):
    u = _build(tmp_path, "Cooking Quiz")
    r = bl.lint(u, "Swarm 029 Cooking Quiz", KNOWN, runtime_texts=["Pipeline Test Runner 2", "Score: 10"])
    assert any(f["check"] == "runtime-foreign-title" for f in r["findings"])
