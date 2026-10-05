import tempfile
from pathlib import Path

from PIL import Image

from conductor import headroom, stats
from conductor.judging import style


def test_wilson_known_values():
    lo, hi = stats.wilson(12, 20)
    assert 0.38 < lo < 0.40 and 0.77 < hi < 0.80
    assert stats.wilson(0, 5)[0] == 0.0 and stats.wilson(5, 5)[1] == 1.0


def test_rule_of_three_and_rate():
    assert abs(stats.rule_of_three_upper(3) - 0.6316) < 1e-3
    assert stats.rate(0, 0) == "no runs" and "n=20" in stats.rate(12, 20)


def test_clearly_better_needs_separation():
    assert not stats.clearly_better((12, 20), (9, 20))
    assert stats.clearly_better((95, 100), (50, 100))


def test_headroom():
    assert headroom.too_late(600, []) is None
    assert headroom.too_late(100, [200, 300, 250]) is not None
    assert headroom.too_late(400, [200, 300, 250]) is None


def test_style_distance():
    d = Path(tempfile.mkdtemp())
    for name, col in (("a", (200, 30, 30)), ("b", (205, 35, 28)), ("c", (20, 40, 220))):
        Image.new("RGB", (64, 64), col).save(d / f"{name}.png")
    same, other = style.distance(d / "a.png", d / "b.png"), style.distance(d / "a.png", d / "c.png")
    assert same < 0.15 < other
    assert style.distance(d / "nope.png", d / "a.png") is None
    assert style.best_of([d / "c.png", d / "b.png"], d / "a.png") == same


def test_scout_block_and_off_switch(monkeypatch, tmp_path):
    from conductor.judging import scout
    assert scout.block(None) == ""
    b = scout.block({"seen": "a red grid", "already": ["a grid"], "missing": ["score"], "risks": []})
    assert "a red grid" in b and "do not rebuild" in b and "score" in b and "Visible problems" not in b
    monkeypatch.setenv("PROSPER_SCOUT", "0")
    assert scout.scout(tmp_path, "x") is None
