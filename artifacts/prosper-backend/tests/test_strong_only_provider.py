"""B2 integration_pass: 95 of 167 calls fell through to codestral/agnes although vyce-1 was named, and those models invented the methods."""
import asyncio
from types import SimpleNamespace

from conductor import builder as b
from core import cost_router


def test_only_provider_trims_the_chain(monkeypatch):
    monkeypatch.setenv("PROSPER_FIRST_PROVIDER", "")
    seen = []
    real = cost_router.build_attempt_list

    def spy(*a, **k):
        seen.append([x[0] for x in real(*a, **k)])
        return real(*a, **k)

    tok = cost_router.ONLY_PROVIDER.set("mistral-01")
    try:
        chain = real("code")
    finally:
        cost_router.ONLY_PROVIDER.reset(tok)
    names = {a[0] for a in chain}
    assert names <= {"mistral-01"}


def test_strong_unit_sets_only_provider(monkeypatch):
    monkeypatch.setenv("PROSPER_STRONG_PROVIDER", "vyce-1")
    monkeypatch.delenv("PROSPER_STRONG_ONLY", raising=False)
    got = {}

    async def fake_impl(self, plan, unit, registry, root):
        got["only"] = cost_router.ONLY_PROVIDER.get()
        got["first"] = cost_router.FIRST_PROVIDER_OVERRIDE.get()
        return "done"

    monkeypatch.setattr(b.UnitBuilder, "_build_impl", fake_impl)
    ub = b.UnitBuilder.__new__(b.UnitBuilder)
    plan = SimpleNamespace(spec=SimpleNamespace(id="p"))
    asyncio.run(ub.build(plan, SimpleNamespace(id="integration_pass"), None, None))
    assert got["first"] == "vyce-1" and got["only"].split(",")[0] == "vyce-1"
    assert "mistral-01" not in got["only"] and "nara-1" not in got["only"]
    assert cost_router.ONLY_PROVIDER.get() == ""               # reset afterwards
    got.clear()
    asyncio.run(ub.build(plan, SimpleNamespace(id="core_gameplay"), None, None))
    assert got["only"] == ""
