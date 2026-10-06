from conductor import targeted_regen as tr


def _unit(tmp_path):
    (tmp_path / "scenes").mkdir()
    (tmp_path / "scenes" / "GameScene.ts").write_text("old game\n")
    (tmp_path / "scenes" / "MenuScene.ts").write_text("old menu\n")
    (tmp_path / "util.ts").write_text("old util\n")
    return tmp_path


NOTES = "LIVENESS:scenes/GameScene.ts: DEAD STUB: gameplay scene missing `update(`; REGEN_DEAD_STUB:player"


def test_record_finds_named_files():
    assert tr.record("p", "u", NOTES) == ["scenes/GameScene.ts"]


def test_only_named_file_is_rewritten_rest_kept(tmp_path):
    d = _unit(tmp_path)
    tr.record("p", "u", NOTES)
    gen = [("scenes/GameScene.ts", "new game"), ("scenes/MenuScene.ts", "new menu"), ("util.ts", "new util"), ("extra.ts", "x")]
    out, keep = tr.apply("p", "u", d, gen)
    assert dict(out) == {"scenes/GameScene.ts": "new game", "extra.ts": "x"}     # a brand-new file is still written
    assert keep == ["scenes/MenuScene.ts", "util.ts"]


def test_unit_prefix_in_notes_resolves(tmp_path):
    d = _unit(tmp_path)
    tr.record("p", "u", "u/scenes/GameScene.ts: DEAD STUB")
    assert tr.blamed("p", "u", d) == ["scenes/GameScene.ts"]


def test_full_regen_when_nothing_named_or_not_reemitted(tmp_path):
    d = _unit(tmp_path)
    tr.record("p", "u", "EMPTY_BUILD no code files")
    assert tr.apply("p", "u", d, [("a.ts", "x")]) is None
    tr.record("p", "u", NOTES)
    assert tr.apply("p", "u", d, [("util.ts", "x")]) is None          # model skipped the broken file: do not keep it


def test_switches(tmp_path, monkeypatch):
    d = _unit(tmp_path)
    tr.record("p", "u", NOTES)
    monkeypatch.setenv("PROSPER_TARGETED_REGEN", "0")
    assert tr.apply("p", "u", d, [("scenes/GameScene.ts", "x")]) is None
    monkeypatch.delenv("PROSPER_TARGETED_REGEN")
    assert tr.apply("p", "integration_pass", d, [("scenes/GameScene.ts", "x")]) is None
