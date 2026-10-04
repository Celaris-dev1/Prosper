"""An interrupted build submitted again keeps its plan and its approved units."""
import asyncio
from types import SimpleNamespace as NS

from conductor.service import ConductorService
from conductor.models import UnitState


class FakeStore:
    def __init__(self, plan, states):
        self.plan, self.states, self.saved, self.events = plan, states, 0, []

    def get_plan(self, pid):
        return self.plan

    def all_unit_states(self, pid):
        return dict(self.states)

    def save_plan(self, plan):
        self.saved += 1

    def set_unit_state(self, pid, uid, st):
        self.states[uid] = st

    def append_event(self, ev):
        self.events.append(ev)


def _service(plan, states):
    svc = ConductorService.__new__(ConductorService)
    svc.store, svc._building, svc.decomposed = FakeStore(plan, states), set(), 0

    async def decompose(spec):
        svc.decomposed += 1
        return NS(spec=spec, units=[NS(id="a"), NS(id="b")])

    async def run_build(plan, options):
        return True
    svc._decompose, svc._run_build = decompose, run_build
    svc._retire_stale_units = lambda plan: None
    return svc


def _run(svc):
    async def go():
        await svc.start_build(NS(id="p1", title="T"), {})
        await asyncio.sleep(0)
    asyncio.run(go())


def test_resume_keeps_approved_units_and_skips_the_decomposer():
    plan = NS(spec=NS(id="p1"), units=[NS(id="a"), NS(id="b"), NS(id="c")])
    svc = _service(plan, {"a": UnitState.APPROVED, "b": UnitState.BUILDING, "c": UnitState.PENDING})
    _run(svc)
    assert svc.decomposed == 0 and svc.store.saved == 0
    assert svc.store.states["a"] == UnitState.APPROVED
    assert svc.store.states["b"] == UnitState.PENDING          # an in-flight unit is rebuilt


def test_no_resume_when_nothing_was_approved_or_when_complete(monkeypatch):
    plan = NS(spec=NS(id="p1"), units=[NS(id="a"), NS(id="b")])
    svc = _service(plan, {"a": UnitState.PENDING, "b": UnitState.BUILDING})
    _run(svc)
    assert svc.decomposed == 1
    svc = _service(plan, {"a": UnitState.APPROVED, "b": UnitState.APPROVED})
    _run(svc)
    assert svc.decomposed == 1                                  # a finished build resubmitted is a fresh build


def test_resume_can_be_turned_off(monkeypatch):
    monkeypatch.setenv("PROSPER_AUTO_RESUME", "0")
    plan = NS(spec=NS(id="p1"), units=[NS(id="a"), NS(id="b")])
    svc = _service(plan, {"a": UnitState.APPROVED, "b": UnitState.PENDING})
    _run(svc)
    assert svc.decomposed == 1
