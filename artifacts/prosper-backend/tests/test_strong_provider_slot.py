import asyncio

from core import cost_router, llm


def test_named_provider_stays_first_when_its_slot_is_busy(monkeypatch):
    async def go():
        sem = asyncio.Semaphore(1)
        await sem.acquire()                                    # nvidia-01's only slot is taken
        monkeypatch.setattr(llm, "_slot", lambda name: sem if name == "nvidia-01" else None)
        chain = [("nvidia-01", "", "m", []), ("mistral-01", "", "m", [])]
        assert [a[0] for a in llm._free_first(chain)] == ["mistral-01", "nvidia-01"]      # default: busy goes last
        tok = cost_router.FIRST_PROVIDER_OVERRIDE.set("nvidia-01")
        try:
            assert [a[0] for a in llm._free_first(chain)] == ["nvidia-01", "mistral-01"]  # named: waited for
        finally:
            cost_router.FIRST_PROVIDER_OVERRIDE.reset(tok)
    asyncio.run(go())
