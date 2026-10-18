"""POST /activation/claim-launch: the in-app launch offer (code + email -> PIN -> activate)."""
import asyncio
import httpx
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from routes import activation


class _Resp:
    def __init__(self, status, data):
        self.status_code, self._d = status, data

    def json(self):
        if self._d is None:
            raise ValueError("no json")
        return self._d


def _client(monkeypatch, reply, seen):
    class FakeClient:
        def __init__(self, *a, **k): pass
        async def __aenter__(self): return self
        async def __aexit__(self, *a): return False
        async def post(self, url, json=None):
            seen.append((url, json))
            if isinstance(reply, Exception):
                raise reply
            return reply
    monkeypatch.setattr(activation.httpx, "AsyncClient", FakeClient)

    async def fake_activate(body, request):
        seen.append(("activate", body.pin))
        return {"activated": True, "tier": "pro"}
    monkeypatch.setattr(activation, "activate", fake_activate)
    app = FastAPI(); app.include_router(activation.router, prefix="/activation")
    return TestClient(app)


def test_claim_then_activate(monkeypatch):
    seen = []
    c = _client(monkeypatch, _Resp(200, {"pin": "ABCD-EFGH-JKLM", "days": 60, "left": 97}), seen)
    r = c.post("/activation/claim-launch", json={"code": "X-Y", "email": "a@b.co", "activation_server_url": "https://s.example"})
    assert r.status_code == 200 and r.json()["pin"] == "ABCD-EFGH-JKLM" and r.json()["days"] == 60 and r.json()["activated"]
    assert seen[0] == ("https://s.example/launch/claim", {"code": "X-Y", "email": "a@b.co"}) and seen[1] == ("activate", "ABCD-EFGH-JKLM")


@pytest.mark.parametrize("status,detail", [(400, "That code is not valid."), (409, "This email has already claimed the launch offer."), (410, "The launch offer is full.")])
def test_server_refusals_pass_through(monkeypatch, status, detail):
    seen = []
    c = _client(monkeypatch, _Resp(status, {"detail": detail}), seen)
    r = c.post("/activation/claim-launch", json={"code": "X", "email": "a@b.co"})
    assert r.status_code == status and r.json()["detail"] == detail
    assert all(s[0] != "activate" for s in seen)


def test_missing_fields_and_unreachable(monkeypatch):
    seen = []
    c = _client(monkeypatch, httpx.ConnectError("down"), seen)
    assert c.post("/activation/claim-launch", json={"code": " ", "email": "a@b.co"}).status_code == 400
    assert c.post("/activation/claim-launch", json={"code": "X", "email": "a@b.co"}).status_code == 503
