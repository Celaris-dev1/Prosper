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


def test_fix_titles_swaps_a_copied_title_in_source_and_bundle(tmp_path):
    u = _build(tmp_path, "Bench Breakout Plus")
    (u / "main.js").write_text('x.text("Bench Breakout Plus")', encoding="utf-8")
    edits = bl.fix_titles(u, "Swarm 026 Desert Zombie Shooter", KNOWN)
    assert {e["file"] for e in edits} == {"integration_pass/scenes/MainMenuScene.ts", "main.js"}
    assert "Desert Zombie Shooter" in (u / "main.js").read_text()
    assert bl.lint(u, "Swarm 026 Desert Zombie Shooter", KNOWN)["ok"]


def test_fix_titles_replaces_a_whole_generic_leftover_and_leaves_other_text(tmp_path):
    u = _build(tmp_path, "Swarm 012", "this.add.text(1, 1, 'Press SPACE to start');\n")
    bl.fix_titles(u, "Swarm 026 Desert Zombie Shooter", KNOWN)
    src = (u / "integration_pass/scenes/MainMenuScene.ts").read_text()
    assert "Desert Zombie Shooter" in src and "Press SPACE to start" in src and "Swarm 012" not in src


def test_title_with_a_quote_stays_valid_js(tmp_path):
    u = _build(tmp_path, "Bench Breakout Plus")
    bl.fix_titles(u, 'Zombie "Run"', KNOWN)
    assert 'Zombie \\"Run\\"' in (u / "integration_pass/scenes/MainMenuScene.ts").read_text()


def test_isolate_crystals_drops_snippets_naming_another_project():
    cs = [{"title": "build ok", "text": "menu title 'Bench Breakout Plus' then a paddle"}, {"title": "tip", "text": "use arcade physics bodies"}]
    out = bl.isolate_crystals(cs, "Swarm 026 Desert Zombie Shooter", KNOWN)
    assert [c["title"] for c in out] == ["tip"]


def test_three_d_tree_is_linted_too(tmp_path):
    d = tmp_path / "units" / "ui_manager" / "systems"
    d.mkdir(parents=True)
    (d / "hud.ts").write_text("hud.textContent = `Score ${NaN} - Bench Breakout Plus`;\nconst r = new THREE.WebGLRenderer();\n", encoding="utf-8")
    r = bl.lint(tmp_path / "units", "Swarm 3D 03 Crypt of Ash", KNOWN)
    assert not r["ok"] and r["findings"][0]["check"] == "foreign-title"


def test_guard_flag(monkeypatch):
    monkeypatch.delenv("PROSPER_BRIEF_LINT", raising=False)
    monkeypatch.delenv("PROSPER_BRIEF_GUARD", raising=False)
    assert not bl.guard_enabled()
    monkeypatch.setenv("PROSPER_BRIEF_GUARD", "1")
    assert bl.guard_enabled()
