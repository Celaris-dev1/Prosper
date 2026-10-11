"""Paystack card payments: a signed, verified charge issues one PIN; forged, short, repeated or unpaid ones issue none."""
import hashlib
import hmac
import json
import os

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from core import bank_transfer as bank, pin_generator as pins, paystack_payments as ps
from core.bank_transfer import TERMS
from routes import paystack_payments as routes

KEY = "sk_test_unit"


@pytest.fixture(autouse=True)
def env(monkeypatch, tmp_path):
    for m in (pins, bank):
        monkeypatch.setattr(m, "get_license_dir", lambda: str(tmp_path / "lic"))
    import core.install_paths as ip
    monkeypatch.setattr(ip, "get_license_dir", lambda: str(tmp_path / "lic"))
    (tmp_path / "lic").mkdir()
    monkeypatch.setenv("PAYSTACK_SECRET_KEY", KEY); monkeypatch.setenv("PAYSTACK_USD_NGN", "1600")
    monkeypatch.setenv("PROSPER_OWNER_EMAIL", "owner@example.com")
    import core.emailer as em
    mails = []
    monkeypatch.setattr(em, "send_email", lambda to, subject, html, text: mails.append((to, subject)) or "test")
    return mails


def tx(tier="solo", term="month", amount=None, status="success", currency="NGN", renew=""):
    return {"status": status, "currency": currency, "amount": amount if amount is not None else ps.price_kobo(tier, term),
            "metadata": {"tier": tier, "term": term, "email": "a@b.co", "renew_pin": renew}, "customer": {"email": "a@b.co"}}


def caller(t):
    return lambda method, path, body=None: t


def test_price_is_converted_to_whole_naira():
    assert ps.price_kobo("solo", "month") == 25 * 1600 * 100
    assert ps.price_kobo("solo", "year") == 250 * 1600 * 100


def test_paid_charge_issues_a_pin_with_a_term(env):
    r = ps.fulfil("ref1", caller=caller(tx()), now=lambda: 1000.0)
    assert r["status"] == "paid"
    rec = pins.lookup_pin(r["pin"])
    assert rec["tier"] == "solo" and rec["paid_until"] == 1000.0 + 30 * 86400
    assert any("sale" in s for _, s in env)


def test_repeat_webhook_does_not_issue_a_second_pin():
    a = ps.fulfil("ref2", caller=caller(tx()))
    b = ps.fulfil("ref2", caller=caller(tx()))
    assert b["status"] == "duplicate" and b["pin"] == a["pin"]


def test_unpaid_or_short_or_wrong_currency_issues_nothing():
    assert ps.fulfil("r3", caller=caller(tx(status="failed")))["status"] == "not_paid"
    assert ps.fulfil("r4", caller=caller(tx(amount=100)))["status"] == "short"
    assert ps.fulfil("r5", caller=caller(tx(currency="USD")))["status"] == "short"
    assert ps.fulfil("r6", caller=caller({"status": "success", "metadata": {"tier": "gold"}}))["status"] == "unreadable"


def test_renewal_extends_the_same_pin():
    first = ps.fulfil("r7", caller=caller(tx()), now=lambda: 0.0)["pin"]
    r = ps.fulfil("r8", caller=caller(tx(renew=first)), now=lambda: 10.0)
    assert r["pin"] == first
    assert pins.lookup_pin(first)["paid_until"] == 60 * 86400
    assert ps.fulfil("r8", caller=caller(tx(renew=first)))["status"] == "duplicate"


def test_usd_mode_charges_dollars_and_needs_no_rate(monkeypatch):
    monkeypatch.setenv("PAYSTACK_CURRENCY", "USD"); monkeypatch.delenv("PAYSTACK_USD_NGN")
    seen = {}
    def fake(method, path, body=None):
        seen.update(body); return {"reference": body["reference"], "authorization_url": "https://checkout.paystack.com/x"}
    out = ps.start_checkout("solo", "a@b.co", "month", caller=fake)
    assert seen["currency"] == "USD" and seen["amount"] == 2500 and out["charge"] == "25.00"
    assert ps.fulfil("u1", caller=caller(tx(amount=2500, currency="USD")))["status"] == "paid"
    assert ps.fulfil("u2", caller=caller(tx(amount=2500, currency="NGN")))["status"] == "short"


def client():
    app = FastAPI(); app.include_router(routes.router); return TestClient(app)


def sign(raw, key=KEY):
    return hmac.new(key.encode(), raw, hashlib.sha512).hexdigest()


def test_webhook_rejects_bad_or_missing_signature_and_unset_key(monkeypatch):
    raw = json.dumps({"event": "charge.success", "data": {"reference": "x"}}).encode()
    c = client()
    assert c.post("/payments/paystack/webhook", content=raw).status_code == 401
    assert c.post("/payments/paystack/webhook", content=raw, headers={"x-paystack-signature": sign(raw, "other")}).status_code == 401
    monkeypatch.delenv("PAYSTACK_SECRET_KEY")
    assert c.post("/payments/paystack/webhook", content=raw, headers={"x-paystack-signature": sign(raw)}).status_code == 401


def test_webhook_with_good_signature_verifies_then_issues(monkeypatch):
    monkeypatch.setattr(ps, "_call", lambda method, path, body=None: tx())
    raw = json.dumps({"event": "charge.success", "data": {"reference": "w1"}}).encode()
    r = client().post("/payments/paystack/webhook", content=raw, headers={"x-paystack-signature": sign(raw)})
    assert r.status_code == 200 and r.json()["status"] == "paid"


def test_checkout_sends_naira_and_order_metadata():
    seen = {}
    def fake(method, path, body=None):
        seen.update(body); return {"reference": body["reference"], "authorization_url": "https://checkout.paystack.com/x"}
    out = ps.start_checkout("solo", "a@b.co", "month", caller=fake)
    assert seen["currency"] == "NGN" and seen["amount"] == 25 * 1600 * 100 and seen["metadata"]["tier"] == "solo"
    assert out["usd"] == "25.00" and out["ngn"] == "40000"


def test_checkout_refuses_bad_input_and_unconfigured(monkeypatch):
    with pytest.raises(ps.PaystackError): ps.start_checkout("gold", "a@b.co", caller=caller({}))
    with pytest.raises(ps.PaystackError): ps.start_checkout("solo", "nope", caller=caller({}))
    monkeypatch.delenv("PAYSTACK_USD_NGN")
    with pytest.raises(ps.PaystackError): ps.start_checkout("solo", "a@b.co", caller=caller({}))


@pytest.mark.skipif(not os.getenv("PAYSTACK_LIVE_TEST_KEY"), reason="set PAYSTACK_LIVE_TEST_KEY to a sk_test_ key to hit Paystack's test API")
def test_real_test_api_accepts_an_initialize(monkeypatch):
    monkeypatch.setenv("PAYSTACK_SECRET_KEY", os.environ["PAYSTACK_LIVE_TEST_KEY"])
    out = ps.start_checkout("solo", "test@example.com", "month")
    assert out["url"].startswith("https://checkout.paystack.com/")
