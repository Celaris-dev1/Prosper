"""Pay for Prosper by card through Paystack.

The customer sees dollars. Paystack on this account only accepts NGN (USD is not enabled for the merchant), so the dollar price is converted
to naira at a rate the owner sets (PAYSTACK_USD_NGN) and the customer is shown both numbers before paying.

The flow: initialize a transaction (amount in kobo, a reference we make up, the order in metadata) -> the customer pays on Paystack's page ->
Paystack calls our webhook (charge.success) -> we check the signature, then ask Paystack's API again (GET /transaction/verify/<reference>) and
only then issue the PIN. The verify call means a forged or replayed webhook cannot create a PIN on its own. Fulfilment is keyed on the
reference, so a retried webhook never issues two PINs.

Environment:
  PAYSTACK_SECRET_KEY   sk_live_... (sk_test_... while testing). Never committed. Without it nothing here works and the webhook refuses.
  PAYSTACK_CURRENCY     NGN (default) or USD. Set USD only after Paystack has enabled USD on the account; then the customer is charged dollars.
  PAYSTACK_USD_NGN      (NGN mode only) naira per dollar the customer is charged (required; e.g. 1600). Set it a little above the market rate to cover fees and drift.
  PROSPER_PUBLIC_URL    where the customer returns after paying (default https://prosper.omumail.co)
"""
from __future__ import annotations

import hashlib
import hmac
import json
import os
import re
import secrets
import threading
import time
import urllib.error
import urllib.request
from typing import Callable, Optional

from core import pin_generator as pins
from core.bank_transfer import PRICES_USD, TERMS, _notify_owner

API = "https://api.paystack.co"
_lock = threading.RLock()


class PaystackError(Exception):
    pass


def _key() -> str:
    return os.getenv("PAYSTACK_SECRET_KEY", "").strip()


def currency() -> str:
    """USD once Paystack has enabled it on the account (the customer pays dollars, Paystack settles naira). Until then NGN."""
    return "USD" if os.getenv("PAYSTACK_CURRENCY", "NGN").upper() == "USD" else "NGN"


def configured() -> bool:
    return bool(_key() and (currency() == "USD" or _rate()))


def _rate() -> float:
    try:
        return float(os.getenv("PAYSTACK_USD_NGN", "0"))
    except ValueError:
        return 0.0


def price_usd_cents(tier: str, term: str) -> int:
    return PRICES_USD[tier] * TERMS[term][1] * 100


def price_kobo(tier: str, term: str) -> int:
    """The amount to charge in the smallest unit of currency(). USD: the cents. NGN: dollars at the owner's rate, in whole naira."""
    if currency() == "USD":
        return price_usd_cents(tier, term)
    return int(round(price_usd_cents(tier, term) / 100 * _rate())) * 100


def _call(method: str, path: str, body: Optional[dict] = None) -> dict:
    req = urllib.request.Request(API + path, method=method, data=json.dumps(body).encode() if body is not None else None,
                                 headers={"Authorization": f"Bearer {_key()}", "Content-Type": "application/json", "User-Agent": "curl/8.5.0"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            out = json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        try:
            out = json.loads(e.read().decode())
        except Exception:
            out = {"status": False, "message": f"HTTP {e.code}"}
    except Exception as e:
        raise PaystackError(f"Could not reach Paystack: {e}")
    if not out.get("status"):
        raise PaystackError(out.get("message") or "Paystack refused the request")
    return out["data"]


def _done_path():
    from pathlib import Path
    from core.install_paths import get_license_dir
    return Path(get_license_dir()) / "paystack_done.json"


def _done() -> dict:
    try:
        return json.loads(_done_path().read_text())
    except Exception:
        return {}


def _mark_done(reference: str, pin: str) -> None:
    d = _done(); d[reference] = pin
    p = _done_path(); p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(".tmp"); tmp.write_text(json.dumps(d)); os.replace(tmp, p)


def start_checkout(tier: str, email_addr: str, term: str = "month", renew_pin: str = "", caller: Callable = None) -> dict:
    tier = (tier or "").lower(); term = (term or "month").lower()
    if tier not in PRICES_USD:
        raise PaystackError(f"Unknown plan {tier!r}. Valid: {sorted(PRICES_USD)}")
    if term not in TERMS:
        raise PaystackError(f"Unknown term {term!r}. Valid: {sorted(TERMS)}")
    email_addr = (email_addr or "").strip()
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email_addr):
        raise PaystackError("A valid email address is required: the PIN is sent there.")
    renew_pin = (renew_pin or "").strip().upper()
    if renew_pin and pins.lookup_pin(renew_pin) is None:
        raise PaystackError("That PIN was not found, so it cannot be renewed.")
    if not configured():
        raise PaystackError("Card payment is not set up on this server yet.")
    ref = "prosper_" + secrets.token_hex(10)
    kobo = price_kobo(tier, term)
    data = (caller or _call)("POST", "/transaction/initialize", {
        "email": email_addr, "amount": kobo, "currency": currency(), "reference": ref,
        "callback_url": os.getenv("PROSPER_PUBLIC_URL", "https://prosper.omumail.co").rstrip("/") + "/payments/paystack/return",
        "metadata": {"tier": tier, "term": term, "renew_pin": renew_pin, "email": email_addr, "usd_cents": price_usd_cents(tier, term)}})
    return {"reference": data["reference"], "url": data["authorization_url"], "usd": f"{price_usd_cents(tier, term) / 100:.2f}", "charge": f"{kobo / 100:.2f}" if currency() == "USD" else f"{kobo / 100:.0f}", "currency": currency(), "ngn": f"{kobo / 100:.0f}" if currency() == "NGN" else None}


def signature_ok(raw: bytes, header: str) -> bool:
    """Paystack signs the raw body with HMAC-SHA512 and the secret key. No key set means nothing is trusted."""
    k = _key()
    if not k or not header:
        return False
    return hmac.compare_digest(hmac.new(k.encode(), raw, hashlib.sha512).hexdigest(), header.strip().lower())


def fulfil(reference: str, caller: Callable = None, now: Callable[[], float] = time.time) -> dict:
    """Verify with Paystack, then issue or extend the PIN. Safe to call many times for one reference."""
    with _lock:
        sid = f"paystack:{reference}"
        done = _done().get(reference) or (pins.find_pin_by_session_id(sid) or {}).get("pin")
        if done:
            return {"status": "duplicate", "pin": done}
        tx = (caller or _call)("GET", f"/transaction/verify/{reference}")
        if tx.get("status") != "success":
            return {"status": "not_paid", "paystack_status": tx.get("status")}
        meta = tx.get("metadata") or {}
        tier = str(meta.get("tier", "")).lower(); term = str(meta.get("term", "")).lower()
        if tier not in PRICES_USD or term not in TERMS:
            _notify_owner("Prosper: Paystack payment with unreadable order", f"Reference {reference} succeeded but its metadata is not a known plan: {meta!r}. Resolve by hand.")
            return {"status": "unreadable"}
        if tx.get("currency") != currency() or int(tx.get("amount", 0)) < price_kobo(tier, term) * 0.98:
            _notify_owner("Prosper: Paystack payment is short", f"Reference {reference}: paid {tx.get('amount')} {tx.get('currency')}, plan {tier}/{term} needs {price_kobo(tier, term)} {currency()} minor units. No PIN issued.")
            return {"status": "short"}
        email_addr = str(meta.get("email") or (tx.get("customer") or {}).get("email") or "")
        renew = str(meta.get("renew_pin") or "").upper()
        days = TERMS[term][0]; t = now()
        usd_cents = price_usd_cents(tier, term)
        if renew and pins.lookup_pin(renew):
            pin = renew
            start = max(t, float((pins.lookup_pin(pin) or {}).get("paid_until") or 0))
            pins.set_paid_until(pin, start + days * 86400, tier=tier)
            new_customer = False
        else:
            pin = pins.record_pin(tier=tier, customer_email=email_addr, stripe_session_id=sid, amount_cents=usd_cents, currency="usd")
            pins.set_paid_until(pin, t + days * 86400)
            new_customer = True
        _mark_done(reference, pin)
    try:
        if new_customer:
            from core.emailer import send_pin_email
            send_pin_email(to=email_addr, pin=pin, tier=tier, seats=pins.TIER_SEATS.get(tier, 1))
        else:
            from core.emailer import send_subscription_event_email
            send_subscription_event_email(to=email_addr, subject="Your Prosper licence is renewed", body_html=f"<p>Thank you. Your licence <code>{pin}</code> is paid for another {days} days.</p>")
    except Exception as e:
        print(f"⚠️  customer email failed ({e}); PIN {pin} is saved and visible to the owner")
    _notify_owner(f"Prosper sale: {tier} {term} ${usd_cents / 100:,.2f}",
                  f"A {'renewal' if not new_customer else 'new customer'} paid by card (Paystack).\n\nCustomer: {email_addr}\nPlan: {tier} ({term})\n"
                  f"Charged: {currency()} {int(tx.get('amount', 0)) / 100:,.0f} (plan price ${usd_cents / 100:,.2f})\nPIN: {pin}\nReference: {reference}")
    return {"status": "paid", "pin": pin}
