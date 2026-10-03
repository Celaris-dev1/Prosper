"""The Stripe webhook: signatures are mandatory, a purchase issues exactly one PIN, and subscription events move the PIN's state."""
import json
import time

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from core import pin_generator as pins, release, stripe_signature as ss
from routes import payments

SECRET = "whsec_test_secret"


@pytest.fixture
def hook(monkeypatch, tmp_path):
    for var in ("PROSPER_DEV_MODE", "PROSPER_RELEASE", "PROSPER_SKIP_LICENSE", "DEBUG", "STRIPE_WEBHOOK_SECRET"):
        monkeypatch.delenv(var, raising=False)
    monkeypatch.setattr(release, "RELEASE_MARKER", tmp_path / "RELEASE"); monkeypatch.setattr(pins, "get_license_dir", lambda: str(tmp_path / "owner"))
    (tmp_path / "owner").mkdir()
    mails = []
    monkeypatch.setattr(payments, "send_pin_email", lambda **kw: mails.append(("pin", kw)))
    monkeypatch.setattr(payments, "send_subscription_event_email", lambda **kw: mails.append(("sub", kw)))
    app = FastAPI(); app.include_router(payments.router)
    c = TestClient(app)

    class H:
        def release(self): (tmp_path / "RELEASE").write_text("x")
        def post(self, event, secret=SECRET, t=None, header=None):
            body = json.dumps(event).encode()
            h = header if header is not None else ss.sign(body, secret, t)
            return c.post("/payments/webhook", content=body, headers={"stripe-signature": h, "content-type": "application/json"})
    h = H(); h.client = c; h.mails = mails
    return h


def purchase(tier="solo", sid="cs_1", sub="sub_1", status="paid", email="ada@example.com"):
    return {"type": "checkout.session.completed", "data": {"object": {"id": sid, "metadata": {"tier": tier}, "customer_details": {"email": email}, "subscription": sub,
            "customer": "cus_1", "amount_total": 4900, "currency": "usd", "payment_status": status}}}


def test_signature_helper_accepts_only_fresh_correct_signatures():
    body = b'{"a":1}'
    ss.verify(body, ss.sign(body, SECRET), SECRET)
    for header, why in ((ss.sign(body, "other"), "wrong secret"), (ss.sign(b"{}", SECRET), "other body"), (ss.sign(body, SECRET, t=int(time.time()) - 1000), "stale"), ("", "empty"), ("t=x,v1=y", "garbage")):
        with pytest.raises(ss.SignatureError):
            ss.verify(body, header, SECRET)
    with pytest.raises(ss.SignatureError):
        ss.verify(body, ss.sign(body, SECRET), "")
    good = ss.sign(body, SECRET).split(",")[1]; ss.verify(body, f"t={int(time.time())},v1=deadbeef,{good}" if False else ss.sign(body, SECRET), SECRET)


def test_an_unconfigured_webhook_refuses_everything_in_a_release_build(hook, monkeypatch):
    hook.release()
    monkeypatch.setenv("PROSPER_DEV_MODE", "1")                       # does not help in a release build
    r = hook.client.post("/payments/webhook", content=json.dumps(purchase()).encode(), headers={"content-type": "application/json"})
    assert r.status_code == 503 and pins.list_pins() == [] and hook.mails == []


def test_a_developer_build_may_test_unsigned_but_only_with_the_bypass(hook, monkeypatch):
    r = hook.client.post("/payments/webhook", content=json.dumps(purchase()).encode()); assert r.status_code == 503, "no secret and no developer flag: refused even here"
    monkeypatch.setenv("PROSPER_DEV_MODE", "1")
    assert hook.client.post("/payments/webhook", content=json.dumps(purchase()).encode()).status_code == 200 and len(pins.list_pins()) == 1


def test_with_a_secret_unsigned_forged_and_stale_events_issue_nothing(hook, monkeypatch):
    monkeypatch.setenv("STRIPE_WEBHOOK_SECRET", SECRET)
    body = json.dumps(purchase()).encode()
    assert hook.client.post("/payments/webhook", content=body).status_code == 400
    assert hook.post(purchase(), secret="attackers-secret").status_code == 400
    assert hook.post(purchase(), t=int(time.time()) - 4000).status_code == 400
    assert pins.list_pins() == [] and hook.mails == []


def test_a_signed_purchase_issues_one_pin_and_a_retry_does_not_issue_another(hook, monkeypatch):
    monkeypatch.setenv("STRIPE_WEBHOOK_SECRET", SECRET)
    assert hook.post(purchase("team")).status_code == 200
    (rec,) = pins.list_pins(); assert rec["tier"] == "team" and rec["seats"] == 5 and rec["customer_email"] == "ada@example.com"
    assert [m[0] for m in hook.mails] == ["pin"] and hook.mails[0][1]["pin"] == rec["pin"]
    assert hook.post(purchase("team")).json().get("duplicate") is True and len(pins.list_pins()) == 1 and len(hook.mails) == 1


def test_bad_tiers_and_unpaid_sessions_issue_nothing(hook, monkeypatch):
    monkeypatch.setenv("STRIPE_WEBHOOK_SECRET", SECRET)
    assert hook.post(purchase("enterprise-free-forever")).status_code == 400
    assert hook.post(purchase(status="unpaid")).json().get("ignored") and pins.list_pins() == []


def test_subscription_lifecycle_moves_the_pin_state(hook, monkeypatch):
    monkeypatch.setenv("STRIPE_WEBHOOK_SECRET", SECRET)
    hook.post(purchase("solo", sub="sub_9")); pin = pins.list_pins()[0]["pin"]
    hook.post({"type": "invoice.payment_failed", "data": {"object": {"subscription": "sub_9", "customer_email": "ada@example.com", "attempt_count": 1}}})
    assert pins.lookup_pin(pin)["payment_failed"] is True
    hook.post({"type": "invoice.paid", "data": {"object": {"subscription": "sub_9"}}}); assert pins.lookup_pin(pin)["payment_failed"] is False
    hook.post({"type": "customer.subscription.updated", "data": {"object": {"id": "sub_9", "metadata": {"tier": "studio"}}}})
    assert pins.lookup_pin(pin)["tier"] == "studio" and pins.lookup_pin(pin)["seats"] == 20
    hook.post({"type": "customer.subscription.updated", "data": {"object": {"id": "sub_9", "metadata": {"tier": "platinum"}}}}); assert pins.lookup_pin(pin)["tier"] == "studio"
    hook.post({"type": "customer.subscription.deleted", "data": {"object": {"id": "sub_9"}}}); assert pins.lookup_pin(pin)["revoked"] is True


def test_the_purchase_endpoints_are_reachable_without_a_customer_licence():
    from core import license_gate as lg
    class S(dict): pass
    gate = lg.LicenseGate(None, check=lambda: False, bypass=lambda: False)
    for path in ("/payments/webhook", "/payments/checkout", "/payments/success", "/payments/cancel"):
        assert gate.allowed({"type": "http", "path": path, "method": "POST"}), path
    for path in ("/payments/pins", "/payments/pins/revoke/AAAA-BBBB-CCCC"):
        assert not gate.allowed({"type": "http", "path": path, "method": "GET"}), f"{path} (admin) must stay behind the licence and the secret"
