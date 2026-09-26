from pathlib import Path
from types import SimpleNamespace as N

import pytest

import conductor.build_skills as b
import core.skill_registry as sr


@pytest.fixture(autouse=True)
def isolated_registry(tmp_path, monkeypatch):
    monkeypatch.setattr(sr, "REGISTRY_DB", tmp_path / "skills.jsonl")
    monkeypatch.setattr(sr, "_registry", None)


def _unit(uid, desc=""):
    return N(id=uid, unit_id=uid, name=uid, description=desc, platform="phaser+js", genre="platformer")


def test_seed_installs_and_is_found(tmp_path, monkeypatch):
    monkeypatch.setenv("PROSPER_SKILL_TEMPLATES_DIR", str(tmp_path))
    ids = b.ensure_seed_skills(force=True)
    assert ids
    skill = b.find_build_skill("phaser+js", "platformer", "small")
    assert skill is not None and skill.quality_score >= 9
    tpl = Path(skill.template_dir)
    assert (tpl / "index.html").exists()
    assert (tpl / "integration_pass" / "main.ts").exists()


def test_role_matching_and_context(tmp_path, monkeypatch):
    monkeypatch.setenv("PROSPER_SKILL_TEMPLATES_DIR", str(tmp_path))
    b.ensure_seed_skills(force=True)
    skill = b.find_build_skill("phaser+js", "platformer", "small")
    units = b._template_units(Path(skill.template_dir))
    assert b.match_template_unit(_unit("enemy_ai", "enemy patrol"), units) == "combat_system"
    plan = N(spec=N(platform="phaser+js", genre="platformer"), frontend_plan={"scale": "small"})
    ctx = b.build_skill_context(_unit("enemy_ai"), plan)
    assert "PROVEN TEMPLATE SKILL" in ctx and "core_config" in ctx
    assert len(ctx) <= 16000
