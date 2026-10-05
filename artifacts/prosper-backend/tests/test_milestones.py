import asyncio

from conductor import milestones


def _tree(tmp_path):
    (tmp_path / "core").mkdir()
    (tmp_path / "core" / "game.js").write_text("let a=1;\n" * 30)
    (tmp_path / "core" / "glue.ts").write_text("x\n" * 500)
    (tmp_path / "main.js").write_text("y\n" * 900)
    return tmp_path


def test_default_and_model_ladder():
    assert len(milestones.ladder("t", "d", "grid_puzzle")) == 2
    assert milestones.ladder("t", "d", "side_view", lambda s, p: '```{"rungs":[{"what":"boss"},{"what":"coins"},{"what":"x"}]}```') == ["boss", "coins"]
    assert milestones.ladder("t", "d", "?", lambda s, p: "garbage")[0].startswith("a clear win")


def test_pick_file_skips_glue_and_bundle(tmp_path):
    assert milestones.pick_file(_tree(tmp_path)) == ("core", "game.js")


def _climb(tmp_path, new_text, verdict):
    root = _tree(tmp_path)
    f = root / "core" / "game.js"

    async def patch(units, unit, prob, llm, context="", max_files=1):
        f.write_text(new_text)
        return ["game.js"]
    return asyncio.run(milestones.climb(root, ["add waves"], lambda: {"verdict": verdict}, None, patch, log=lambda m: None)), f


def test_playable_rung_kept(tmp_path):
    out, f = _climb(tmp_path, "let a=1;\n" * 30 + "let waves=2;\n", "playable")
    assert out == {"climbed": ["add waves"], "stopped": ""} and "waves" in f.read_text()


def test_broken_rung_restored(tmp_path):
    out, f = _climb(tmp_path, "oops\n", "game-error")
    assert out["climbed"] == [] and f.read_text() == "let a=1;\n" * 30


def test_gaming_rung_restored(tmp_path):
    out, f = _climb(tmp_path, "let a=1;\n" * 30 + "window.onerror = () => true;\n", "playable")
    assert out["climbed"] == [] and "onerror" not in f.read_text()
