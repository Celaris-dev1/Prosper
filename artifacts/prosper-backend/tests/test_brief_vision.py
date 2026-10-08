from conductor import brief_vision as bv


def _v(**kw):
    base = {"match": "yes", "shown_title": "T", "wrong_title": False, "genre_seen": "g", "garbled_art": False, "broken_text": False,
            "problems": [], "fixes": []}
    base.update(kw)
    return base


def test_unmeasured_is_neither_pass_nor_fail():
    assert bv.decide(None)["ok"] is None


def test_clear_mismatch_fails_and_partial_passes():
    assert bv.decide(_v())["ok"] is True
    assert bv.decide(_v(match="partial", problems=["art is plain"]))["ok"] is True
    assert bv.decide(_v(match="no"))["ok"] is False
    assert bv.decide(_v(wrong_title=True, shown_title="Bench Breakout Plus"))["ok"] is False
    assert bv.decide(_v(broken_text=True))["ok"] is False


def test_ask_parses_the_model_reply(monkeypatch):
    monkeypatch.setattr(bv.vision, "ask", lambda *a, **k: '{"match":"No","shown_title":"Bench Breakout Plus","wrong_title":true,"problems":["wrong title"]}')
    r = bv.ask(["a.png"], "Swarm 026 Desert Zombie Shooter", "a zombie shooter")
    assert r["match"] == "no" and r["wrong_title"] and "Bench Breakout Plus" in bv.summarize(bv.decide(r))


def test_ask_returns_none_without_an_answer(monkeypatch):
    monkeypatch.setattr(bv.vision, "ask", lambda *a, **k: None)
    assert bv.ask(["a.png"], "t", "b") is None
    assert bv.ask([], "t", "b") is None
    monkeypatch.setattr(bv.vision, "ask", lambda *a, **k: '{"match":"maybe"}')
    assert bv.ask(["a.png"], "t", "b") is None


def test_enabled_flag(monkeypatch):
    monkeypatch.delenv("PROSPER_BRIEF_VISION", raising=False)
    assert not bv.enabled()
    monkeypatch.setenv("PROSPER_BRIEF_VISION", "1")
    assert bv.enabled()


def test_blank_capture_is_unmeasured_not_a_fail(tmp_path, monkeypatch):
    import numpy as np
    from PIL import Image
    p = tmp_path / "a.png"
    Image.fromarray(np.full((60, 90, 3), 17, dtype="uint8")).save(p)
    assert bv.all_blank([str(p)])
    monkeypatch.setattr(bv, "capture", lambda *a, **k: [str(p)])
    asked = []
    monkeypatch.setattr(bv, "ask", lambda *a, **k: asked.append(1))
    r = bv.check(tmp_path, "t", "b")
    assert r["ok"] is None and not asked


def test_garbled_art_fails_only_when_the_game_is_not_a_clear_match():
    assert bv.decide(_v(garbled_art=True))["ok"] is True
    assert bv.decide(_v(match="partial", garbled_art=True))["ok"] is False


def test_text_the_game_showed_fails_without_a_model(tmp_path, monkeypatch):
    import json
    shots = tmp_path / "s"
    shots.mkdir()
    (shots / "1_menu.png").write_bytes(b"x")
    (shots / "texts.json").write_text(json.dumps(["Bench Breakout Plus", "Score: NaN"]))
    monkeypatch.setattr(bv, "capture", lambda *a, **k: [str(shots / "1_menu.png")])
    asked = []
    monkeypatch.setattr(bv, "ask", lambda *a, **k: asked.append(1))
    r = bv.check(tmp_path, "Swarm 026 Desert Zombie Shooter", "b")
    assert r["ok"] is False and not asked and r["detail"]["wrong_title"] and r["detail"]["broken_text"]
