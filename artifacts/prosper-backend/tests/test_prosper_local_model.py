"""The optional local Prosper model: the OpenAI-style server (no GPU needed with an injected generator) and its one-click provider preset."""
import asyncio

import pytest
from fastapi.testclient import TestClient


def _app():
    from scripts.prosper_model import serve
    seen = {}

    def gen(prompt, max_new, temperature):
        seen.update(prompt=prompt, max_new=max_new, temperature=temperature)
        return "=== a.ts ===\nexport const a = 1;", 12, 7

    return serve.make_app(gen), seen


def test_server_answers_in_the_openai_shape_and_builds_chatml(monkeypatch):
    monkeypatch.delenv("PROSPER_MODEL_SYSTEM", raising=False)
    from scripts.prosper_model import serve
    app, seen = _app()
    c = TestClient(app)
    assert c.get("/health").json()["ok"] is True
    assert c.get("/v1/models").json()["data"][0]["id"] == "prosper-2b"
    r = c.post("/v1/chat/completions", json={"messages": [{"role": "system", "content": "S"}, {"role": "user", "content": "U"}], "max_tokens": 99999}).json()
    assert r["choices"][0]["message"]["content"].startswith("=== a.ts ===") and r["usage"]["total_tokens"] == 19
    assert seen["prompt"] == "<|im_start|>system\nS<|im_end|>\n<|im_start|>user\nU<|im_end|>\n<|im_start|>assistant\n"
    assert seen["max_new"] == serve.MAX_NEW and seen["temperature"] == 0.0


def test_default_system_prompt_only_when_none_given(monkeypatch):
    from scripts.prosper_model import serve
    monkeypatch.delenv("PROSPER_MODEL_SYSTEM", raising=False)
    p = serve.chatml([{"role": "user", "content": "Who are you?"}])
    assert p.startswith("<|im_start|>system\nYou are Prosper") and "Qwen" in p  # the prompt forbids claiming Qwen
    assert serve.chatml([{"role": "system", "content": "S"}, {"role": "user", "content": "U"}]).count("<|im_start|>system") == 1
    monkeypatch.setenv("PROSPER_MODEL_SYSTEM", "")
    assert serve.chatml([{"role": "user", "content": "U"}]).startswith("<|im_start|>user")


def test_preset_registers_prosper_local_without_a_real_key(tmp_path, monkeypatch):
    monkeypatch.setenv("PROSPER_CUSTOM_PROVIDERS_FILE", str(tmp_path / "providers.json"))
    monkeypatch.delenv("PROSPER_CUSTOM_PROVIDERS", raising=False)
    from core import custom_providers as cp
    from routes import custom_providers_api as api
    out = asyncio.run(api.register_prosper_local(api.LocalModel(skip_test=True)))
    assert out["saved"] and out["name"] == "prosper-local"
    assert cp.attempts() == [("prosper-local", "http://127.0.0.1:8081/v1", "prosper-2b", ["local"])]
    assert cp.attempts(prompt_tokens=7000) == []        # a request past its limit goes to other providers


def test_preset_reports_a_server_that_is_not_running(tmp_path, monkeypatch):
    monkeypatch.setenv("PROSPER_CUSTOM_PROVIDERS_FILE", str(tmp_path / "providers.json"))
    monkeypatch.delenv("PROSPER_CUSTOM_PROVIDERS", raising=False)
    from fastapi import HTTPException
    from routes import custom_providers_api as api
    with pytest.raises(HTTPException) as e:
        asyncio.run(api.register_prosper_local(api.LocalModel(base_url="http://127.0.0.1:9/v1")))
    assert e.value.status_code == 422 and "serve.py" in e.value.detail


def test_oversized_prompt_is_refused_cleanly():
    from scripts.prosper_model import serve
    app, _ = _app()
    r = TestClient(app).post("/v1/chat/completions", json={"messages": [{"role": "user", "content": "x" * (serve.MAX_PROMPT_CHARS + 10)}]})
    assert r.status_code == 413 and "at most" in r.json()["detail"]
