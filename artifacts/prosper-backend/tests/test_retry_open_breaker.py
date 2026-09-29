"""An open breaker is waited out, not counted as a failed attempt."""
import asyncio
import time

import core.retry as R


def test_open_breaker_is_waited_out(monkeypatch):
    cb = R.CircuitBreaker(recovery_timeout=0.2)
    for _ in range(cb.failure_threshold):
        cb.record_failure()
    assert not cb.can_attempt()
    calls = []

    async def ok():
        calls.append(time.time())
        return "done"

    t = time.time()
    out = asyncio.run(R.retry_with_backoff(ok, max_retries=0, circuit_breaker=cb))
    assert out == "done" and len(calls) == 1 and time.time() - t >= 0.2
