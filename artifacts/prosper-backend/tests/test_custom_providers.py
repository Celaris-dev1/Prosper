"""Custom providers: a user's own base URL + key + model + protocol (OpenAI or Anthropic), stored outside the repo, tried first."""
import asyncio
import json
import os
import stat
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest


@pytest.fixture
def store(tmp_path, monkeypatch):
    monkeypatch.setenv("PROSPER_CUSTOM_PROVIDERS_FILE", str(tmp_path / "providers.json"))
    monkeypatch.delenv("PROSPER_CUSTOM_PROVIDERS", raising=False)
    return tmp_path / "providers.json"


def test_add_list_remove_masks_the_key_and_keeps_the_file_private(store):
    from core import custom_providers as cp
    cp.add("my-claude", "https://api.anthropic.com/", "sk-ant-secret-1234", "claude-sonnet-4-6", "anthropic", 6)
    row = cp.listing()[0]
    assert row["api_key"] == "…1234" and "secret" not in json.dumps(cp.listing())
    assert row["base_url"] == "https://api.anthropic.com" and row["protocol"] == "anthropic" and row["slots"] == 6
    assert stat.S_IMODE(os.stat(store).st_mode) == 0o600
    assert cp.attempts() == [("my-claude", "https://api.anthropic.com", "claude-sonnet-4-6", ["sk-ant-secret-1234"])]
    assert cp.protocol_of("my-claude") == "anthropic" and cp.protocol_of("nvidia") == "openai"
    assert cp.remove("my-claude") and cp.attempts() == [] and not cp.remove("my-claude")


@pytest.mark.parametrize("name,base,key,model,proto,fragment", [
    ("nvidia", "https://x.com/v1", "k", "m", "openai", "built-in"),
    ("Bad Name", "https://x.com/v1", "k", "m", "openai", "name must"),
    ("ok-name", "ftp://x.com", "k", "m", "openai", "base_url"),
    ("ok-name", "https://x.com", "", "m", "openai", "api_key"),
    ("ok-name", "https://x.com", "k", "", "openai", "model"),
    ("ok-name", "https://x.com", "k", "m", "gemini", "protocol"),
])
def test_bad_entries_are_refused(store, name, base, key, model, proto, fragment):
    from core import custom_providers as cp
    with pytest.raises(ValueError) as e:
        cp.add(name, base, key, model, proto)
    assert fragment in str(e.value)


def test_openai_base_url_may_include_the_full_endpoint(store):
    from core import custom_providers as cp
    cp.add("pasted", "https://host.example/v1/chat/completions", "k", "m")
    assert cp.attempts()[0][1] == "https://host.example/v1"


def test_custom_provider_goes_first_and_builtins_stay_behind(store, monkeypatch):
    from core import cost_router, custom_providers as cp
    monkeypatch.setenv("XKIRO_API_KEY", "xk")
    cp.add("mine", "https://host.example/v1", "k1,k2", "big-model")
    first = cost_router.build_attempt_list("code", 0.0, 100)
    assert first[0] == ("mine", "https://host.example/v1", "big-model", ["k1", "k2"])
    assert any(a[0] == "xkiro" for a in first[1:])


def test_slots_come_from_the_entry_unless_the_env_overrides(store, monkeypatch):
    from core import custom_providers as cp, llm
    cp.add("mine", "https://host.example/v1", "k", "m", slots=7)
    monkeypatch.delenv("PROSPER_SLOTS_MINE", raising=False)
    assert llm._slot_limit("mine") == 7
    monkeypatch.setenv("PROSPER_SLOTS_MINE", "2")
    assert llm._slot_limit("mine") == 2


def test_env_json_can_define_a_provider_for_headless_setups(store, monkeypatch):
    from core import custom_providers as cp
    monkeypatch.setenv("PROSPER_CUSTOM_PROVIDERS", json.dumps([{"name": "envone", "base_url": "https://h.example/v1", "api_key": "k", "model": "m"}]))
    assert [a[0] for a in cp.attempts()] == ["envone"]


class _Anthropic(BaseHTTPRequestHandler):
    seen = {}

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        _Anthropic.seen = {"path": self.path, "key": self.headers.get("x-api-key"), "ver": self.headers.get("anthropic-version"),
                           "auth": self.headers.get("Authorization"), "body": body}
        events = [
            {"type": "message_start", "message": {"usage": {"input_tokens": 11, "output_tokens": 1}}},
            {"type": "content_block_delta", "delta": {"type": "text_delta", "text": "po"}},
            {"type": "content_block_delta", "delta": {"type": "text_delta", "text": "ng"}},
            {"type": "message_delta", "delta": {"stop_reason": "end_turn"}, "usage": {"output_tokens": 5}},
            {"type": "message_stop"},
        ]
        self.send_response(200)
        self.send_header("content-type", "text/event-stream")
        self.end_headers()
        for ev in events:
            self.wfile.write(f"event: {ev['type']}\ndata: {json.dumps(ev)}\n\n".encode())

    def log_message(self, *a):
        pass


def test_anthropic_protocol_uses_messages_api_with_x_api_key_and_streams():
    srv = HTTPServer(("127.0.0.1", 0), _Anthropic)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        from core import llm
        msgs = [{"role": "system", "content": "be brief"}, {"role": "user", "content": "ping"}]
        text, tokens = asyncio.run(llm._try_call_anthropic(
            key="sk-ant-x", base_url=f"http://127.0.0.1:{srv.server_port}", model="claude-x", messages=msgs,
            temperature=0.2, max_tokens=64, json_mode=False, timeout=10))
    finally:
        srv.shutdown()
    seen = _Anthropic.seen
    assert text == "pong" and tokens == 16
    assert seen["path"] == "/v1/messages" and seen["key"] == "sk-ant-x" and seen["ver"] and seen["auth"] is None
    assert seen["body"]["system"] == "be brief" and seen["body"]["messages"] == [{"role": "user", "content": "ping"}]
    assert seen["body"]["max_tokens"] == 64 and seen["body"]["stream"] is True


def test_caller_follows_the_protocol(store):
    from core import custom_providers as cp, llm
    cp.add("anth", "https://h.example", "k", "m", "anthropic")
    cp.add("oai", "https://h.example/v1", "k", "m", "openai")
    assert llm._caller_for("anth") is llm._try_call_anthropic
    assert llm._caller_for("oai") is llm._try_call and llm._caller_for("nvidia") is llm._try_call


def test_main_chain_keeps_an_anthropic_provider_but_the_tool_bridge_can_tell_it_apart(store):
    from core import cost_router, custom_providers as cp
    cp.add("anth", "https://h.example", "k", "m", "anthropic")
    chain = cost_router.build_attempt_list("code", 0.0)
    assert chain[0][0] == "anth"
    assert [a[0] for a in chain if cp.protocol_of(a[0]) != "anthropic"] == [a[0] for a in chain[1:]]


def test_max_prompt_tokens_leaves_a_capped_provider_out_of_big_requests(store):
    from core import custom_providers as cp
    cp.add("small-cap", "https://host.example/v1", "k", "m")
    cp.add("roomy", "https://host.example/v1", "k", "m")
    data = json.loads(store.read_text())
    data["small-cap"]["max_prompt_tokens"] = 7000
    store.write_text(json.dumps(data))
    assert [a[0] for a in cp.attempts(2000)] == ["small-cap", "roomy"]
    assert [a[0] for a in cp.attempts(9000)] == ["roomy"]
    assert [a[0] for a in cp.attempts()] == ["small-cap", "roomy"]


def test_unit_override_still_goes_ahead_of_custom_providers(store, monkeypatch):
    from core import cost_router, custom_providers as cp
    monkeypatch.setenv("HCN_API_KEY", "hk")
    cp.add("mine", "https://host.example/v1", "k1", "big-model")
    tok = cost_router.FIRST_PROVIDER_OVERRIDE.set("hcn")
    try:
        names = [a[0] for a in cost_router.build_attempt_list("code", 0.0, 100)]
    finally:
        cost_router.FIRST_PROVIDER_OVERRIDE.reset(tok)
    assert names[0] == "hcn" and "mine" in names[1:]
    assert cost_router.build_attempt_list("code", 0.0, 100)[0][0] == "mine"
