"""Judging layer: pure logic and the play-gate hook, with the vision call stubbed."""
import json
import random

from conductor.judging import blind, critic, frames, gate, vision, vision_check
from conductor.judging.frames import Evidence


def _ev(n=4, tmp=None):
    return Evidence(frames=[{"name": f"0{i}", "path": f"/tmp/f{i}.png"} for i in range(1, n + 1)])


def test_combine_broken_loses_then_feel_regression_then_visuals():
    assert blind.combine({"works": "first", "visuals": "second"}) == "first"
    assert blind.combine({"works": "tie", "feel": "first", "visuals": "second"}) == "first"
    assert blind.combine({"works": "tie", "feel": "tie", "visuals": "second"}) == "second"
    assert blind.combine({"works": "tie", "feel": "second", "visuals": "tie", "play": "second"}) == "second"
    assert blind.combine({"works": "tie", "feel": "second", "visuals": "tie", "play": "tie"}) == "tie"


def test_compare_maps_shuffled_positions_back_to_first_and_second(monkeypatch):
    # The judge says "A wins everything". Whichever build was shown as A must win.
    monkeypatch.setattr(vision, "ask", lambda *a, **k: json.dumps(
        {"facets": {"works": "A", "visuals": "A", "feel": "A", "play": "A"}, "defects": ["d1"], "reason": "r"}))
    seen = set()
    for seed in range(20):
        v = blind.compare(_ev(), _ev(), "brief", rng=random.Random(seed))
        assert v.measured and v.winner in ("first", "second")
        seen.add(v.winner)
    assert seen == {"first", "second"}  # positions really are shuffled


def test_compare_unusable_or_missing_answer_is_unmeasured_not_a_win(monkeypatch):
    monkeypatch.setattr(vision, "ask", lambda *a, **k: None)
    assert blind.compare(_ev(), _ev()).measured is False
    monkeypatch.setattr(vision, "ask", lambda *a, **k: '{"facets":{"works":"A"}}')
    assert blind.compare(_ev(), _ev()).measured is False
    assert blind.compare(Evidence(), _ev()).measured is False


def test_parse_json_handles_fences_and_prose():
    assert vision.parse_json('Sure:\n```json\n{"a": 1}\n```') == {"a": 1}
    assert vision.parse_json('thinking {not json} then {"works": false, "defects": ["x"]}')["works"] is False
    assert vision.parse_json("") is None and vision.parse_json("no json here") is None


def test_vision_check_flip_rule_and_unanswered_is_never_a_pass():
    yes_low = {"answer": True, "confidence": 0.6, "note": ""}
    yes_high = {"answer": True, "confidence": 0.8, "note": ""}
    assert vision_check.passes(None) is None
    assert vision_check.passes(yes_low) is False                 # failing check needs >= 0.7 to flip
    assert vision_check.passes(yes_high) is True
    assert vision_check.passes(yes_low, was_passing=True) is True
    assert vision_check.passes({"answer": False, "confidence": 0.9, "note": ""}) is False
    hedged = {"answer": False, "confidence": 0.3, "note": ""}
    assert vision_check.is_stuck([hedged, hedged]) is True
    assert vision_check.is_stuck([hedged]) is False


def test_critic_unmeasured_without_frames_or_answer(monkeypatch):
    assert critic.review(Evidence(error="boom")).measured is False
    monkeypatch.setattr(vision, "ask", lambda *a, **k: "I cannot")
    r = critic.review(_ev())
    assert r.measured is False and not r.blocking()


def test_critic_parses_a_review(monkeypatch):
    monkeypatch.setattr(vision, "ask", lambda *a, **k: json.dumps({
        "works": False, "defects": ["red 'glue.ts missing' text in every frame"], "polish": ["a", "b", "c", "d"],
        "principles": {"readable": {"score": 1, "reason": "x"}, "bogus": {"score": 3}},
        "biggest": {"principle": "finish", "fix": "ship glue"}, "summary": "broken"}))
    r = critic.review(_ev(), "brief")
    assert r.measured and r.blocking() and r.polish == ["a", "b", "c"]
    assert list(r.principles) == ["readable"]


def _patch_judge(monkeypatch, works):
    monkeypatch.setattr(frames, "capture", lambda units, out, **k: _ev())
    monkeypatch.setattr(vision, "ask", lambda *a, **k: json.dumps(
        {"works": works, "defects": ["player is off screen, 02"], "summary": "s",
         "biggest": {"principle": "composition", "fix": "centre the camera"}}))


def test_gate_advisory_records_but_never_changes_the_verdict(monkeypatch, tmp_path):
    monkeypatch.setenv("PROSPER_JUDGE_MODE", "advisory")
    _patch_judge(monkeypatch, works=False)
    v = {"verdict": "playable", "detail": "ok"}
    rec = gate.after_play(v, tmp_path)
    assert rec["works"] is False and v["verdict"] == "playable" and v["judge"]["mode"] == "advisory"


def test_gate_mode_fails_a_measured_broken_build_with_defects_as_detail(monkeypatch, tmp_path):
    monkeypatch.setenv("PROSPER_JUDGE_MODE", "gate")
    _patch_judge(monkeypatch, works=False)
    v = {"verdict": "playable", "detail": "ok"}
    gate.after_play(v, tmp_path)
    assert v["verdict"] == "game-error" and v["judge_failed"]
    assert "player is off screen" in v["detail"] and "centre the camera" in v["detail"]
    assert v["transcript"] == v["detail"]


def test_gate_mode_never_fails_on_an_unmeasured_review_or_a_working_build(monkeypatch, tmp_path):
    monkeypatch.setenv("PROSPER_JUDGE_MODE", "gate")
    _patch_judge(monkeypatch, works=True)
    v = {"verdict": "playable"}
    gate.after_play(v, tmp_path)
    assert v["verdict"] == "playable"
    monkeypatch.setattr(vision, "ask", lambda *a, **k: None)
    v = {"verdict": "playable"}
    gate.after_play(v, tmp_path)
    assert v["verdict"] == "playable" and v["judge"]["measured"] is False


def test_gate_off_and_non_playable_do_nothing(monkeypatch, tmp_path):
    monkeypatch.setenv("PROSPER_JUDGE_MODE", "off")
    assert gate.after_play({"verdict": "playable"}, tmp_path) is None
    monkeypatch.setenv("PROSPER_JUDGE_MODE", "gate")
    assert gate.after_play({"verdict": "no-boot"}, tmp_path) is None
