"""Bank-transfer payments: an alert pays exactly the order it names, forged or odd alerts pay nothing, a renewal extends, an expired term locks."""
import time

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from core import bank_transfer as bank, pin_generator as pins
from core import activation_server
from routes import bank_payments


def alert(amount, sender="Grey <no-reply@grey.co>", dkim="grey.co", subject="You received money", mid="<m1@grey.co>", extra=""):
    auth = f"Authentication-Results: mx.google.com; dkim=pass header.i=@{dkim} header.s=x; spf=pass\n" if dkim else ""
    return (f"From: {sender}\nTo: owner@example.com\nSubject: {subject}\nMessage-ID: {mid}\n{auth}Content-Type: text/plain\n\n"
            f"You have received ${amount} from Ada Lovelace.\n{extra}\n").encode()


@pytest.fixture(autouse=True)
def env(monkeypatch, tmp_path):
    monkeypatch.setattr(pins, "get_license_dir", lambda: str(tmp_path / "lic")); monkeypatch.setattr(bank, "get_license_dir", lambda: str(tmp_path / "lic"))
    (tmp_path / "lic").mkdir()
    for k in ("BANK_REQUIRE_DKIM", "BANK_ALERT_SENDERS", "BANK_CREDIT_WORDS"):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setenv("PROSPER_OWNER_EMAIL", "owner@example.com")
    mails = []
    import core.emailer as em
    monkeypatch.setattr(em, "send_email", lambda to, subject, html, text: mails.append((to, subject, text)) or "test")
    return mails


def fmt(o):
    return f"{o['amount_cents'] / 100:,.2f}"


def test_order_gets_unique_amount_above_price():
    seen = set()
    for _ in range(30):
        o = bank.create_order("solo", "a@b.co")
        assert 4900 < o["amount_cents"] < 5000 and o["amount_cents"] not in seen
        seen.add(o["amount_cents"])


def test_trusted_alert_pays_order_issues_pin_and_notifies_both(env):
    o = bank.create_order("team", "ada@example.com", "year")
    assert o["amount_cents"] // 100 in range(2490, 2500)                       # ten months of $249
    r = bank.process_alert(bank.parse_alert(alert(fmt(o))))
    assert r["status"] == "paid"
    rec = pins.lookup_pin(r["pin"])
    assert rec["tier"] == "team" and rec["seats"] == 5 and rec["customer_email"] == "ada@example.com"
    assert rec["paid_until"] > time.time() + 360 * 86400
    assert bank.get_order(o["id"])["status"] == "paid"
    assert any(to == "ada@example.com" for to, _, _ in env) and any(to == "owner@example.com" and "sale" in s for to, s, _ in env)


def test_same_alert_twice_pays_once():
    o = bank.create_order("solo", "a@b.co")
    a = bank.parse_alert(alert(fmt(o)))
    assert bank.process_alert(a)["status"] == "paid"
    assert bank.process_alert(a)["status"] == "duplicate"
    assert len(pins.list_pins()) == 1


def test_forged_alert_pays_nothing():
    o = bank.create_order("solo", "a@b.co")
    for raw in (alert(fmt(o), dkim=""),                                         # no DKIM pass recorded
                alert(fmt(o), dkim="evil.com", mid="<m2>"),                     # passes DKIM, but for someone else's domain
                alert(fmt(o), sender="x <no-reply@grey.co.evil.com>", mid="<m3>")):   # lookalike sender
        assert bank.process_alert(bank.parse_alert(raw))["status"] == "ignored"
    assert bank.get_order(o["id"])["status"] == "pending" and not pins.list_pins()


def test_balance_and_debit_lines_are_not_the_payment():
    o = bank.create_order("solo", "a@b.co")
    # the order's amount appears only as a balance, and the mail is not a credit: nothing is paid
    raw = alert("1.00", subject="Statement", extra=f"Your balance is ${fmt(o)}").replace(b"received", b"sent")
    assert bank.process_alert(bank.parse_alert(raw))["status"] == "ignored"
    assert not pins.list_pins()


def test_unmatched_deposit_is_kept_and_owner_told(env):
    bank.create_order("solo", "a@b.co")
    assert bank.process_alert(bank.parse_alert(alert("49.00", mid="<u1>")))["status"] == "unmatched"   # fees ate the cents
    assert bank.list_orders()["unmatched"] and any("matches no order" in s for _, s, _ in env)


def test_expired_order_is_not_paid():
    o = bank.create_order("solo", "a@b.co", now=lambda: time.time() - 10 * 86400)
    assert bank.process_alert(bank.parse_alert(alert(fmt(o))))["status"] == "unmatched"


def test_owner_confirm_and_renewal_extends_term():
    o = bank.create_order("solo", "a@b.co")
    pin = bank.confirm_order(o["id"])["pin"]
    first = pins.lookup_pin(pin)["paid_until"]
    r = bank.create_order("solo", "a@b.co", renew_pin=pin)
    assert bank.process_alert(bank.parse_alert(alert(fmt(r), mid="<r1>")))["status"] == "paid"
    assert pins.lookup_pin(pin)["paid_until"] == pytest.approx(first + 30 * 86400, abs=5)
    assert len(pins.list_pins()) == 1


def test_bad_orders_refused():
    for args in (("nope", "a@b.co"), ("solo", "not-an-email"), ("solo", "a@b.co", "week"), ("solo", "a@b.co", "month", "AAAA-BBBB-CCCC")):
        with pytest.raises(bank.BankError):
            bank.create_order(*args)


def test_parse_amount_shapes():
    assert bank.amounts_in("You received $1,249.37 today") == [124937]
    assert bank.amounts_in("Amount: 49.05 USD") == [4905]
    assert bank.amounts_in("USD 49.5\nBalance: $900.00\nFee $2.00") == [4950]


def test_poll_inbox_reads_with_peek_and_pays(monkeypatch):
    monkeypatch.setenv("IMAP_USER", "u"); monkeypatch.setenv("IMAP_PASSWORD", "p")
    o = bank.create_order("solo", "a@b.co")
    raw = alert(fmt(o))

    class Box:
        calls = []
        def login(self, *a): pass
        def select(self, *a, **k): self.calls.append(("select", k))
        def search(self, *a): return "OK", [b"1"]
        def fetch(self, n, spec): self.calls.append(("fetch", spec)); return "OK", [(b"1 (BODY[] {9}", raw), b")"]
        def logout(self): pass
    box = Box()
    res = bank.poll_inbox(imap_factory=lambda: box)
    assert res[0]["status"] == "paid" and ("fetch", "(BODY.PEEK[])") in box.calls and ("select", {"readonly": True}) in box.calls


def test_routes_and_admin_fail_closed(monkeypatch):
    monkeypatch.setenv("BANK_ACCOUNT_NUMBER", "123"); monkeypatch.setenv("BANK_ROUTING", "456"); monkeypatch.delenv("PROSPER_SECRET_KEY", raising=False)
    app = FastAPI(); app.include_router(bank_payments.router); c = TestClient(app)
    assert c.get("/payments/bank/info").json()["configured"]
    r = c.post("/payments/bank/order", json={"tier": "solo", "email": "a@b.co"}).json()
    assert r["pay_to"]["account_number"] == "123" and "pin" not in r
    assert "pin" not in c.get(f"/payments/bank/order/{r['id']}").json()
    assert c.get("/payments/bank/orders").status_code == 503                    # no admin secret configured: closed, not open
    monkeypatch.setenv("PROSPER_SECRET_KEY", "s3cret")
    assert c.get("/payments/bank/orders").status_code == 401
    assert c.post(f"/payments/bank/orders/{r['id']}/confirm", headers={"X-Prosper-Secret": "s3cret"}).json()["status"] == "paid"
    monkeypatch.delenv("BANK_ACCOUNT_NUMBER")
    assert c.post("/payments/bank/order", json={"tier": "solo", "email": "a@b.co"}).status_code == 503


def test_activation_refuses_an_ended_term():
    from cryptography.hazmat.primitives.asymmetric import rsa
    from cryptography.hazmat.primitives import serialization
    pem = rsa.generate_private_key(public_exponent=65537, key_size=2048).private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption())
    t = [time.time()]
    c = TestClient(activation_server.create_app(pem, now=lambda: t[0]))
    pin = bank.confirm_order(bank.create_order("solo", "a@b.co")["id"])["pin"]
    ok = c.post("/activate", json={"pin": pin, "machine_id": "m1", "customer_name": "Ada"})
    assert ok.status_code == 200
    tok = ok.json()["token"]
    assert c.post("/verify", json={"token": tok}).json()["valid"]
    t[0] += 40 * 86400                                                          # past 30 days + 3 days' grace
    assert not c.post("/verify", json={"token": tok}).json()["valid"]
    assert c.post("/activate", json={"pin": pin, "machine_id": "m2", "customer_name": "Ada"}).status_code == 403
