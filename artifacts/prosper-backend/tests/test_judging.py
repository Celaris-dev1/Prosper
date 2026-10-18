"""Judging layer: pure logic and the play-gate hook, with the vision call stubbed."""
import json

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


def _says(first_wins):
    """A judge that prefers the real first/second build whichever letter it is shown as."""
    state = {"n": 0}

    def ask(system, prompt, images=()):
        # call 0 shows first as A; call 1 shows first as B
        first_is_a = state["n"] == 0
        state["n"] += 1
        pick = "A" if first_wins == first_is_a else "B"
        return json.dumps({"facets": {"works": pick, "visuals": pick, "feel": pick, "play": pick},
                           "defects": ["d1"], "reason": "r"})
    return ask


def test_compare_judges_both_orders_and_maps_positions_back(monkeypatch):
    monkeypatch.setattr(vision, "ask", _says(first_wins=False))
    v = blind.compare(_ev(), _ev(), "brief")
    assert v.measured and v.winner == "second" and not v.position_inconsistent
    monkeypatch.setattr(vision, "ask", _says(first_wins=True))
    assert blind.compare(_ev(), _ev()).winner == "first"


def test_a_judge_that_always_says_A_is_position_inconsistent_not_a_win(monkeypatch):
    monkeypatch.setattr(vision, "ask", lambda *a, **k: json.dumps(
        {"facets": {"works": "A", "visuals": "A", "feel": "A", "play": "A"}, "defects": [], "reason": ""}))
    v = blind.compare(_ev(), _ev())
    assert v.measured and v.winner is None and v.position_inconsistent


def test_compare_unusable_or_missing_answer_is_unmeasured_not_a_win(monkeypatch):
    monkeypatch.setattr(vision, "ask", lambda *a, **k: None)
    assert blind.compare(_ev(), _ev()).measured is False
    monkeypatch.setattr(vision, "ask", lambda *a, **k: '{"facets":{"works":"A"}}')
    assert blind.compare(_ev(), _ev()).measured is False
    assert blind.compare(Evidence(error="capture timed out"), _ev()).measured is False


def test_a_side_with_no_build_forfeits_without_a_model_call(monkeypatch):
    def boom(*a, **k):
        raise AssertionError("no call expected")
    monkeypatch.setattr(vision, "ask", boom)
    v = blind.compare(Evidence(error="no index.html"), _ev())
    assert v.forfeit and v.winner == "second" and set(v.facets.values()) == {"second"}
    assert blind.compare(_ev(), Evidence(error="no index.html")).winner == "first"
    assert blind.compare(Evidence(error="no index.html"), Evidence(error="no index.html")).measured is False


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
    monkeypatch.setattr(vision, "families", lambda: ["nara-1"])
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


def _vote_ask(by_provider):
    def ask(system, prompt, images=(), providers=None):
        v = by_provider.get(providers[0]) if providers else None
        if v is None:
            return None
        return json.dumps({"works": v, "defects": [f"defect from {providers[0]}"], "summary": "s"})
    return ask


def test_critic_votes_across_families_and_a_split_never_blocks(monkeypatch):
    monkeypatch.setattr(vision, "families", lambda: ["nara-1", "modelrouter-1"])
    monkeypatch.setattr(vision, "ask", _vote_ask({"nara-1": False, "modelrouter-1": False}))
    r = critic.review(_ev())
    assert r.works is False and r.blocking() and r.votes == {"nara-1": False, "modelrouter-1": False}
    assert len(r.defects) == 2 and r.prompt_sha == critic.PROMPT_SHA
    monkeypatch.setattr(vision, "ask", _vote_ask({"nara-1": False, "modelrouter-1": True}))
    r = critic.review(_ev())
    assert r.measured and r.works is None and not r.blocking() and "disagree" in r.reason
    monkeypatch.setattr(vision, "ask", _vote_ask({"nara-1": None, "modelrouter-1": False}))
    r = critic.review(_ev())
    assert r.works is False and r.votes["nara-1"] is None      # one family answered: accepted, marked
    monkeypatch.setattr(vision, "ask", _vote_ask({}))
    assert critic.review(_ev()).measured is False


def test_family_scripts_are_shared_per_kind_and_unknown_falls_back_to_generic():
    assert frames.script_for("racing")[0]["keys"] == ["w", "ArrowUp"]
    assert frames.script_for("grid_puzzle")[0]["type"] == "click"
    assert frames.script_for("Side_View") is frames.script_for("side_view")
    assert frames.script_for("") is None and frames.script_for("mystery") is None


def test_build_skill_score_drops_for_a_broken_review_and_ignores_unmeasured(tmp_path):
    from conductor import build_skills
    (tmp_path / "main.js").write_text("this.load.image('a','a.png');")
    base = build_skills.score_build(tmp_path, {"verdict": "playable"})
    broken = build_skills.score_build(tmp_path, {"verdict": "playable", "judge": {
        "measured": True, "works": False, "defects": ["a", "b"]}})
    assert broken <= base - 5.0
    ok = build_skills.score_build(tmp_path, {"verdict": "playable", "judge": {
        "measured": True, "works": True, "defects": ["a", "b"]}})
    assert ok == round(base - 0.5, 2)
    assert build_skills.score_build(tmp_path, {"verdict": "playable", "judge": {"measured": False}}) == base


def test_lessons_need_repeats_count_each_build_once_and_respect_the_switch(tmp_path, monkeypatch):
    from conductor.judging import lessons

    def row(pid, fam, defects, measured=True):
        return {"pid": pid, "family": fam, "review": {"measured": measured, "defects": defects}}
    ledger = tmp_path / "r.jsonl"
    rows = [row("a", "racing", ["red 'glue.ts missing' text in every frame"]),
            row("a", "racing", ["red 'glue.ts missing' text in every frame"]),      # same build again: counts once
            row("b", "racing", ["Score text is missing; no HUD at all", "player cut off at the bottom"]),
            row("c", "racing", ["Uncaught exception text on screen", "no score shown"]),
            row("d", "racing", ["whatever"], measured=False),
            row("e", "grid_puzzle", ["no score shown"])]
    ledger.write_text("\n".join(json.dumps(r) for r in rows))
    out = lessons.derive(lessons.load_rows(ledger), "racing")
    assert any("2 of 3 reviewed racing builds" in l and "HUD" in l for l in out)      # no_state_display: b and c
    assert any("error or placeholder" in l for l in out)                              # error_text: a and c
    assert not any("cut off" in l for l in out)                                       # only one build: below REPEAT_MIN
    assert lessons.derive(lessons.load_rows(ledger), "grid_puzzle") == []
    assert "LAST TIME" in lessons.block("racing", ledger)
    monkeypatch.setenv("PROSPER_JUDGE_LESSONS", "0")
    assert lessons.block("racing", ledger) == ""


def test_tree_hash_names_the_revision(tmp_path):
    (tmp_path / "index.html").write_text("a")
    h1 = gate.tree_hash(tmp_path)
    assert h1 and gate.tree_hash(tmp_path) == h1
    (tmp_path / "main.js").write_text("b")
    assert gate.tree_hash(tmp_path) != h1
    (tmp_path / "judge_frames").mkdir()
    (tmp_path / "judge_frames" / "x.json").write_text("{}")
    h2 = gate.tree_hash(tmp_path)
    (tmp_path / "judge_frames" / "y.json").write_text("{}")
    assert gate.tree_hash(tmp_path) == h2


def _patch_look(monkeypatch, score, seen=None):
    monkeypatch.setattr(frames, "capture", lambda units, out, **k: _ev())

    def ask(system, prompt, images=(), providers=None):
        if seen is not None:
            seen.append((prompt, list(images)))
        return json.dumps({"works": True, "defects": [], "summary": "s",
                           "principles": {p: {"score": score, "reason": f"{p} is thin"} for p in critic.PRINCIPLES},
                           "biggest": {"principle": "depth", "fix": "add a backdrop and shadows"}})
    monkeypatch.setattr(vision, "ask", ask)


def test_look_gate_sends_an_unfinished_working_build_to_repair_once(monkeypatch, tmp_path):
    monkeypatch.setenv("PROSPER_JUDGE_MODE", "gate")
    monkeypatch.setenv("PROSPER_LOOK_GATE", "gate")
    _patch_look(monkeypatch, 1)
    v = {"verdict": "playable"}
    rec = gate.after_play(v, tmp_path, pid="p-look")
    assert rec["look"] == 1.0 and v["verdict"] == "game-error" and v["look_failed"]
    assert "LOOK_REVIEW" in v["detail"] and "add a backdrop and shadows" in v["detail"]
    v = {"verdict": "playable"}
    gate.after_play(v, tmp_path, pid="p-look")
    assert v["verdict"] == "playable"            # one look round per build, then it ships


def test_look_gate_is_advisory_by_default_and_passes_a_finished_build(monkeypatch, tmp_path):
    monkeypatch.setenv("PROSPER_JUDGE_MODE", "gate")
    monkeypatch.delenv("PROSPER_LOOK_GATE", raising=False)
    _patch_look(monkeypatch, 1)
    v = {"verdict": "playable"}
    gate.after_play(v, tmp_path, pid="p-adv")
    assert v["verdict"] == "playable" and v["judge"]["look"] == 1.0
    monkeypatch.setenv("PROSPER_LOOK_GATE", "gate")
    _patch_look(monkeypatch, 2.5)
    v = {"verdict": "playable"}
    gate.after_play(v, tmp_path, pid="p-fine")
    assert v["verdict"] == "playable"


def test_critic_is_shown_the_family_template_as_the_last_image(monkeypatch, tmp_path):
    seen = []
    _patch_look(monkeypatch, 2, seen)
    ref = critic.reference_for("racing_3d")
    assert ref is not None and ref.is_file()
    gate.judge_build(tmp_path, "a rally", out_dir=tmp_path / "f", family="racing_3d")
    prompt, images = seen[0]
    assert images[-1] == str(ref) and "LAST image is not this game" in prompt
    seen.clear()
    gate.judge_build(tmp_path, "a rally", out_dir=tmp_path / "g", family="no_such_family")
    assert "LAST image" not in seen[0][0]


def test_judges_fall_back_to_configured_providers(tmp_path, monkeypatch):
    import json
    from conductor.judging import vision
    f = tmp_path / "providers.json"
    f.write_text(json.dumps({"river-01": {"base_url": "https://x.example/v1/", "api_key": "k", "model": "m"}}))
    monkeypatch.setattr(vision, "PROVIDERS_FILE", f)
    monkeypatch.delenv("PROSPER_JUDGE_PROVIDERS", raising=False)
    got = vision._providers()
    assert [p["name"] for p in got] == ["river-01"] and got[0]["base_url"] == "https://x.example/v1"
    monkeypatch.setenv("PROSPER_JUDGE_PROVIDERS", "river-01")
    assert [p["name"] for p in vision._providers()] == ["river-01"]
