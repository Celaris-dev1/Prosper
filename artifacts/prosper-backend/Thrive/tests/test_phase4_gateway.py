"""Phase 4 — live research + comms-adapter seam.

WebResearcher is exercised as pure functions over fixture HTML (no
network). Gateway/Notifier run against the real services with a fake
transport. Live-network behavior is smoke-tested separately (marked).
"""
import httpx
import pytest

from thrive.gateway import Gateway, Notifier
from thrive.tools.websearch import WebResearcher

_DDG_FIXTURE = """
<div class="result">
  <a class="result__a" href="//duckduckgo.com/l/?uddg=https%3A%2F%2Fexample.org%2Fa">Best <b>Trucks</b> 2026</a>
  <a class="result__snippet" href="...">Everything about <b>haulers</b>.</a>
</div>
<div class="result">
  <a class="result__a" href="https://direct.example.net/b">Direct Link Result</a>
  <a class="result__snippet" href="...">Snippet two &amp; more.</a>
</div>
"""

_PAGE_HTML = """
<html><head><title>Truck Facts</title>
<style>body{color:red}</style></head>
<body>
<script>trackMe()</script>
<h1>Semi Trucks</h1>
<p>Seventy percent of US freight moves by truck.</p>
</body></html>
"""


class TestWebSearchParsing:
    def test_parse_results_unwraps_ddg_redirects(self):
        out = WebResearcher.parse_results(_DDG_FIXTURE, 5)
        assert len(out) == 2
        assert out[0]["url"] == "https://example.org/a"
        assert out[0]["title"] == "Best Trucks 2026"
        assert "haulers" in out[0]["snippet"]

    def test_parse_results_passes_direct_links(self):
        out = WebResearcher.parse_results(_DDG_FIXTURE, 5)
        assert out[1]["url"] == "https://direct.example.net/b"

    def test_parse_results_caps_at_max(self):
        html = _DDG_FIXTURE * 5
        out = WebResearcher.parse_results(html, 3)
        assert len(out) <= 3

    def test_extract_text_strips_script_style(self):
        text = WebResearcher.extract_text(_PAGE_HTML)
        assert "trackMe" not in text
        assert "Semi Trucks" in text
        assert "freight" in text


class TestSearchSourcesLiveFallback:
    async def test_web_enabled_crystallizes_with_provenance(
            self, svc, monkeypatch):
        svc.settings.web_research_enabled = True

        class FakeResearcher:
            def __init__(self, timeout_s=10.0):
                pass
            def search(self, q, max_results=5):
                return [{"title": "Trucking stats",
                         "url": "https://web.example/t",
                         "snippet": "Trucks move most freight."}]
            def fetch_text(self, url):
                return "Trucks move roughly seventy percent of freight."
            def close(self):
                pass
        monkeypatch.setattr(
            "thrive.tools.websearch.WebResearcher", FakeResearcher)
        res = await svc.native_tools.search_sources("trucks freight")
        assert res["source"] == "web"
        hits = svc.memory.search("trucks freight")
        assert any(h["UNTRUSTED_DATA"] for h in hits)
        row = svc.store.one(
            "SELECT provenance FROM memory_items ORDER BY created_at "
            "DESC LIMIT 1")
        assert row["provenance"].startswith("search_sources:web")

    async def test_network_failure_falls_back_to_corpus(self, svc,
                                                        monkeypatch):
        svc.settings.web_research_enabled = True

        def boom(*a, **k):
            raise httpx.ConnectError("no network")
        monkeypatch.setattr("thrive.tools.websearch.WebResearcher.search",
                            boom)
        # seed corpus has sleep/memory content
        res = await svc.native_tools.search_sources(
            "sleep memory consolidation")
        assert res["source"].endswith("fallback") or \
            res["source"] == "corpus"

    async def test_disabled_uses_corpus_only(self, svc):
        svc.settings.web_research_enabled = False
        res = await svc.native_tools.search_sources(
            "sleep memory consolidation")
        assert res["source"] == "corpus"


class TestGatewayInbound:
    def test_status_and_goals(self, svc):
        g = Gateway(svc)
        st = g.handle_inbound("status", "op1")
        assert "reply" in st
        gl = g.handle_inbound("goals", "op1")
        assert "reply" in gl or "error" in gl

    def test_help_on_unknown(self, svc):
        g = Gateway(svc)
        r = g.handle_inbound("tell me a joke", "op1")
        assert "research" in r["reply"]

    def test_bad_input_never_raises(self, svc):
        g = Gateway(svc)
        assert isinstance(g.handle_inbound(None, ""), dict)

    def test_approve_unknown_operator_rejected(self, svc):
        g = Gateway(svc)
        r = g.handle_inbound("approve apr_nope", "ghost-op")
        assert "error" in r


class TestNotifier:
    async def test_sends_to_webhook_via_transport(self, svc):
        svc.settings.notify_webhook_url = "http://hooks.example/t"
        sent = []

        def fake_post(url, payload):
            sent.append((url, payload))
            class R:
                def raise_for_status(self):
                    pass
            return R()
        n = Notifier(svc.settings, store=svc.store, post_fn=fake_post)
        await n.goal_event({"id": "g1", "description": "d",
                            "status": "completed", "iteration": 2},
                           "goal_completed")
        assert len(sent) == 1
        assert sent[0][1]["event"] == "goal_completed"

    async def test_dead_webhook_logged_not_raised(self, svc):
        svc.settings.notify_webhook_url = "http://hooks.example/t"
        calls = {"n": 0}

        def broken(*a, **k):
            calls["n"] += 1
            raise ConnectionError("dead")
        n = Notifier(svc.settings, store=svc.store, post_fn=broken)
        await n.notify({"event": "x"})   # must not raise
        assert calls["n"] == 1

    async def test_disabled_when_no_url(self, svc):
        svc.settings.notify_webhook_url = ""
        called = {"n": 0}

        def spy(*a, **k):
            called["n"] += 1
        n = Notifier(svc.settings, post_fn=spy)
        await n.notify({"event": "x"})
        assert called["n"] == 0


class TestGatewayEndpoint:
    def test_inbound_requires_auth(self, svc):
        from fastapi.testclient import TestClient
        from thrive.api.app import create_app
        app = create_app(settings=svc.settings, services=svc)
        with TestClient(app) as c:
            r = c.post("/gateway/inbound", json={"text": "status"},
                       headers={"X-Gateway-Token": "wrong"})
            assert r.status_code == 401

    def test_inbound_gateway_token_ok(self, svc):
        from fastapi.testclient import TestClient
        from thrive.api.app import create_app
        app = create_app(settings=svc.settings, services=svc)
        with TestClient(app) as c:
            r = c.post("/gateway/inbound", json={"text": "status"},
                       headers={"X-Gateway-Token":
                                app.state.admin_token})
            assert r.status_code == 200
            assert "reply" in r.json()

    def test_inbound_session_token_ok(self, client):
        r = client.post("/gateway/inbound", json={"text": "goals"})
        assert r.status_code == 200
        assert "reply" in r.json()
