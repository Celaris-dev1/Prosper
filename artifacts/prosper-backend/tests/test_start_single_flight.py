"""Incident: overlapping /start calls for one title decomposed twice and the later plan erased the earlier build's unit rows."""
import asyncio
from conductor.service import ConductorService


def test_concurrent_start_decomposes_once():
    svc = ConductorService.__new__(ConductorService)
    svc._building = set()
    calls = []

    async def fake_claimed(spec, options):
        calls.append(spec.id)
        await asyncio.sleep(0.05)
        return spec.id

    svc._start_build_claimed = fake_claimed

    class S:
        id, title = "p1", "T"

    async def go():
        return await asyncio.gather(svc.start_build(S(), {}), svc.start_build(S(), {}))

    assert asyncio.run(go()) == ["p1", "p1"]
    assert calls == ["p1"]


def test_failed_start_releases_claim():
    svc = ConductorService.__new__(ConductorService)
    svc._building = set()

    async def boom(spec, options):
        raise RuntimeError("x")

    svc._start_build_claimed = boom

    class S:
        id, title = "p2", "T"

    try:
        asyncio.run(svc.start_build(S(), {}))
    except RuntimeError:
        pass
    assert "p2" not in svc._building
