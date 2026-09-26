"""An LLM-emitted design_subagent/asset_manifest must not keep dependencies on
gameplay units: that put asset_manifest after every gameplay unit, and the
asset_manifest edges then formed cycles topo_order silently dropped, so game
code was generated with no asset catalog (project 4d48e4b7)."""
from conductor.decomposer import GameDecomposer
from conductor.models import GameSystemUnit, ProjectPlan, ProjectSpec, Unit, UnitKind


def _u(uid, deps, kind=UnitKind.SERVICE, summary=""):
    return GameSystemUnit(id=uid, title=uid, kind=kind, summary=summary or uid,
                          depends_on=deps, platform="phaser", genre="platformer")


def test_llm_bookends_lead_the_dag():
    systems = [
        _u("asset_system", []),
        _u("level_system", ["asset_system"]),
        _u("player_controller", ["asset_system"], kind=UnitKind.FRONTEND),
        _u("collectibles_system", ["asset_system", "level_system"]),
        _u("design_subagent", ["level_system", "collectibles_system"]),
        _u("asset_manifest", ["design_subagent", "level_system"]),
        _u("integration_pass", ["player_controller", "level_system"], kind=UnitKind.INTEGRATION),
    ]
    out = GameDecomposer()._ensure_bookend_units(systems, "phaser+js", "platformer", False)
    by = {s.id: s for s in out}
    assert by["design_subagent"].depends_on == []
    assert by["asset_manifest"].depends_on == ["design_subagent"]
    assert "asset_manifest" in by["player_controller"].depends_on
    assert "asset_manifest" in by["level_system"].depends_on

    spec = ProjectSpec(id="t", title="t", one_liner="t", description="t" * 60,
                       platform="phaser+js", genre="platformer")
    plan = ProjectPlan(spec=spec, units=[Unit(**{k: v for k, v in s.model_dump().items() if k in Unit.model_fields}) for s in out])
    order = [u.id for u in plan.topo_order()]
    for gameplay in ("level_system", "player_controller", "collectibles_system"):
        assert order.index("asset_manifest") < order.index(gameplay)
