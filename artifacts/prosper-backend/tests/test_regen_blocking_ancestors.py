from types import SimpleNamespace as N

from conductor.models import UnitState
from conductor.service import ConductorService


class _Store:
    def __init__(self, states):
        self.states = states

    def get_unit_state(self, pid, uid):
        return self.states.get(uid)


def test_blocking_ancestors_are_found_transitively():
    svc = ConductorService.__new__(ConductorService)
    svc.store = _Store({"asset_system": UnitState.FAILED, "core_config": UnitState.APPROVED,
                        "asset_manifest": UnitState.BLOCKED})
    plan = N(spec=N(id="p"), units=[
        N(id="integration_pass", depends_on=["asset_system", "core_config"]),
        N(id="asset_system", depends_on=["asset_manifest"]),
        N(id="asset_manifest", depends_on=[]),
        N(id="core_config", depends_on=[]),
    ])
    assert sorted(svc._blocking_ancestors(plan, ["integration_pass"])) == ["asset_manifest", "asset_system"]
    svc.store.states = {"asset_system": UnitState.APPROVED, "asset_manifest": UnitState.APPROVED}
    assert svc._blocking_ancestors(plan, ["integration_pass"]) == []
