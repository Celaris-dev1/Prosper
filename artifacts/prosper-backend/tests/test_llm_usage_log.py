"""The LLM usage log: one line per provider attempt, tagged with the build, off unless asked for, and never able to break a call."""
import asyncio
import json

import pytest

from core import llm


def run(coro):
    return asyncio.run(coro)


@pytest.fixture
def wired(monkeypatch, tmp_path):
    log = tmp_path / "usage.jsonl"
    monkeypatch.setenv("PROSPER_LLM_USAGE_LOG", str(log))
    monkeypatch.setattr(llm.cost_router, "build_attempt_list", lambda *a, **k: [("p1", "http://x", "m1", ["k"]), ("p2", "http://y", "m2", ["k"])])
    monkeypatch.setattr(llm.response_cache, "get", lambda *a, **k: None)
    monkeypatch.setattr(llm.response_cache, "set", lambda *a, **k: None)
    return log


def lines(log):
    return [json.loads(x) for x in log.read_text().splitlines()]


def test_failure_then_fallback_success_are_both_logged_with_the_build(wired, monkeypatch):
    async def fake(**kw):
        if kw["model"] == "m1":
            raise RuntimeError("500 no channel")
        return "hello world", 42
    async def no_retry(fn, **kw):
        kw.pop("max_retries", None); kw.pop("base_delay", None); kw.pop("max_delay", None); kw.pop("circuit_breaker", None)
        return await fn(**kw)
    monkeypatch.setattr(llm, "_try_call", fake); monkeypatch.setattr(llm, "retry_with_backoff", no_retry)
    llm.CURRENT_BUILD.set("b123")
    assert run(llm.llm_call("hi")) == "hello world"
    rows = lines(wired)
    assert [(r["provider"], r["ok"]) for r in rows] == [("p1", False), ("p2", True)]
    assert rows[0]["error"].startswith("RuntimeError") and rows[1]["tokens"] == 42 and rows[1]["out_chars"] == 11
    assert all(r["build"] == "b123" and r["seconds"] >= 0 for r in rows)


def test_off_by_default_and_unwritable_path_never_breaks(monkeypatch, tmp_path):
    monkeypatch.delenv("PROSPER_LLM_USAGE_LOG", raising=False)
    llm._log_usage(provider="p", ok=True)                                     # no file, no error
    monkeypatch.setenv("PROSPER_LLM_USAGE_LOG", str(tmp_path / "missing" / "dir" / "x.jsonl"))
    llm._log_usage(provider="p", ok=True)                                     # cannot write: swallowed
