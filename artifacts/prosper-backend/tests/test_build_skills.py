"""Build skills: a playable build is snapshotted into a scale-aware template
skill, saved in the GameSkillRegistry, and fed back into unit prompts."""
from pathlib import Path

import pytest

import core.skill_registry as sr
from conductor import build_skills as bs
from conductor.models import ProjectPlan, ProjectSpec, Unit, UnitKind


@pytest.fixture(autouse=True)
def isolated_registry(tmp_path, monkeypatch):
    monkeypatch.setattr(sr, "REGISTRY_DB", tmp_path / "skills.jsonl")
    monkeypatch.setattr(sr, "_registry", None)
    monkeypatch.setenv("PROSPER_SKILL_TEMPLATES_DIR", str(tmp_path / "templates"))
    # These tests cover build-saved skills; keep the committed seeds out.
    monkeypatch.setattr(bs, "SEEDS_DIR", tmp_path / "no-seeds")
    yield


def _plan(scale="small", genre="platformer", pid="p1"):
    spec = ProjectSpec(id=pid, title=f"Coin Runner {pid}", one_liner="coin runner",
                       description="x" * 60,
                       platform="phaser+js", genre=genre)
    units = [Unit(id="player_controller", title="Player", kind=UnitKind.FRONTEND,
                  summary="player", platform="phaser", genre=genre)]
    return ProjectPlan(spec=spec, units=units, frontend_plan={"scale": scale})


def _game(root: Path, with_assets=True) -> Path:
    units = root / "units"
    (units / "player_controller").mkdir(parents=True)
    (units / "player_controller" / "PlayerController.js").write_text(
        "export class PlayerController { update() { /* jump */ } }")
    (units / "index.html").write_text("<script type=module src=./main.js></script>")
    (units / "main.js").write_text(
        "class GameScene extends Phaser.Scene { preload() { this.load.image('player', "
        "'asset_manifest/assets/downloaded/player/p.png'); } }")
    if with_assets:
        d = units / "asset_manifest" / "assets" / "downloaded" / "player"
        d.mkdir(parents=True)
        (d / "p.png").write_bytes(b"\x89PNG fake")
    (units / "server.log").write_text("noise")
    return units


def test_save_find_and_inject(tmp_path):
    units = _game(tmp_path / "g1")
    plan = _plan()
    sid = bs.save_build_skill(plan, units, play_verdict={"verdict": "playable", "scene_keys": ["game"]})
    assert sid
    tpl = Path(bs.templates_root()) / "phaser__platformer__small"
    assert (tpl / "main.js").is_file()
    assert (tpl / "asset_manifest/assets/downloaded/player/p.png").is_file()
    assert not (tpl / "server.log").exists()
    assert (tpl / "SKILL.json").is_file()

    skill = bs.find_build_skill("phaser+js", "platformer", "small")
    assert skill is not None and skill.id == sid and skill.quality_score >= 5

    # Reloads from disk (the registry is a JSONL file).
    sr._registry = None
    ctx = bs.build_skill_context(plan.units[0], plan)
    assert "PROVEN TEMPLATE SKILL" in ctx
    assert "PlayerController.js" in ctx
    assert "downloaded/player/p.png" in ctx


def test_nearest_scale_and_genre_preference(tmp_path):
    bs.save_build_skill(_plan("small", pid="a"), _game(tmp_path / "a"),
                        play_verdict={"verdict": "playable"})
    bs.save_build_skill(_plan("large", pid="b"), _game(tmp_path / "b"),
                        play_verdict={"verdict": "playable"})
    bs.save_build_skill(_plan("medium", genre="shooter", pid="c"), _game(tmp_path / "c"),
                        play_verdict={"verdict": "playable"})
    assert bs.find_build_skill("phaser", "platformer", "mmo").scale == "large"
    assert bs.find_build_skill("phaser", "platformer", "medium").genre == "platformer"
    assert bs.find_build_skill("godot", "platformer", "small") is None
    # Scaling hint when the tiers differ.
    plan = _plan("mmo")
    assert "scale the template's content" in bs.build_skill_context(plan.units[0], plan)


def test_worse_build_does_not_replace_slot(tmp_path):
    good = bs.save_build_skill(_plan(pid="good"), _game(tmp_path / "good"),
                               play_verdict={"verdict": "playable", "scene_keys": ["a", "b"]})
    same = bs.save_build_skill(_plan(pid="bad"), _game(tmp_path / "bad", with_assets=False),
                               play_verdict={"verdict": "not-playable"})
    assert same == good
    assert bs.find_build_skill("phaser", "platformer", "small").project_id == "good"


def test_shared_jsonl_round_trips_between_registries(tmp_path, monkeypatch):
    """core.skill_registry and memory.skill share one JSONL; neither may drop
    the other's records or fields when it rewrites the file."""
    import asyncio
    import json
    from memory import skill as ms

    db = sr.REGISTRY_DB
    db.write_text(json.dumps({"id": "manual1", "name": "Godot FSM", "description": "d",
                              "code_snippet": "x", "language": "gdscript",
                              "tags": ["godot"], "source": "manual"}) + "\n")
    bs.save_build_skill(_plan(), _game(tmp_path / "g"), play_verdict={"verdict": "playable"})
    rows = {r["id"]: r for r in map(json.loads, db.read_text().splitlines())}
    assert rows["manual1"]["tags"] == ["godot"] and rows["manual1"]["language"] == "gdscript"

    mreg = ms.SkillRegistry(db_path=db)
    asyncio.run(mreg.load())
    assert len(mreg._skills) == 2  # the template skill is visible to /skills
    asyncio.run(mreg._flush())
    sr._registry = None
    assert bs.find_build_skill("phaser", "platformer", "small") is not None
    rows = list(map(json.loads, db.read_text().splitlines()))
    tpl = next(r for r in rows if r.get("task_type") == bs.TASK_TYPE)
    assert tpl["template_dir"] and tpl["scale"] == "small" and "template" in tpl["tags"]
