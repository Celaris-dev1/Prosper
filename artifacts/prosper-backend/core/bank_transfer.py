"""Pay for Prosper by bank transfer, for an owner who cannot open a card processor.

The owner has a USD account (Grey: ACH / FedNow / wire). The customer asks for an order, gets an exact amount to send, sends it, and the
owner's bank emails a "money received" alert. This module reads that mailbox over IMAP, matches the alert to the order, issues the PIN and
emails the customer, and emails the owner that a sale happened.

How a payment is matched: every open order gets a unique amount (the plan price plus 1 to 99 cents), so the amount IS the reference. Nobody
has to type a memo, and two open orders never share an amount.

What stops a forged alert: the mail must come from an allowed sender domain (BANK_ALERT_SENDERS, default grey.co) AND the receiving mail
server must have recorded dkim=pass (or dmarc=pass) for that domain in Authentication-Results. Anyone can type "You received $49.37" in an
email; they cannot make Gmail record a DKIM pass for the bank's domain. Set BANK_REQUIRE_DKIM=0 only while testing.

What it will not do: guess. An alert that matches no open order (wrong amount, fees taken off in transit, no order at all) is stored as
"unmatched" and the owner is emailed, so the owner can approve it by hand with POST /payments/bank/orders/{id}/confirm.

Environment:
  BANK_ACCOUNT_HOLDER / BANK_ACCOUNT_NUMBER / BANK_ROUTING / BANK_ACCOUNT_TYPE / BANK_NAME   shown to the customer (never committed)
  IMAP_HOST (default imap.gmail.com) / IMAP_USER / IMAP_PASSWORD (a Gmail app password)        the mailbox that receives the bank alerts
  BANK_ALERT_SENDERS      comma list of sender domains, default "grey.co"
  BANK_CREDIT_WORDS       comma list that marks an alert as incoming money, default "received,credited,deposit,incoming,payment from"
  BANK_REQUIRE_DKIM       default 1
  PROSPER_OWNER_EMAIL     where the "you made a sale" email goes
  BANK_ORDER_HOURS        how long an order stays open, default 48
"""
from __future__ import annotations

import email
import email.policy
import email.utils
import json
import os
import re
import secrets
import threading
import time
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Callable, Optional

from core import pin_generator as pins
from core.install_paths import get_license_dir

PRICES_USD = {"solo": 25}                                                       # one month, one plan: $25. The older Stripe tiers (routes/payments.TIERS) are not sold here
TERMS = {"month": (30, 1), "year": (365, 10)}                                   # days, months paid (the year is ten months: two free)
GRACE_DAYS = 3                                                                  # a renewal that lands a little late does not lock the customer out
_lock = threading.RLock()


class BankError(Exception):
    pass


# ── storage ──────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────
def _path() -> Path:
    return Path(get_license_dir()) / "bank_orders.json"


def _load() -> dict:
    p = _path()
    if not p.exists():
        return {"orders": {}, "seen": [], "unmatched": []}
    try:
        d = json.loads(p.read_text())
    except Exception:
        d = {}
    d.setdefault("orders", {}); d.setdefault("seen", []); d.setdefault("unmatched", [])
    return d


def _save(db: dict) -> None:
    p = _path()
    p.parent.mkdir(parents=True, exist_ok=True)
    db["seen"] = db["seen"][-5000:]
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(db, indent=2))
    try:
        tmp.chmod(0o600)
    except Exception:
        pass
    tmp.replace(p)


def account_details() -> dict:
    """What the customer is told to send money to. Empty fields mean the owner has not configured the account."""
    e = os.getenv
    return {"account_holder": e("BANK_ACCOUNT_HOLDER", ""), "account_number": e("BANK_ACCOUNT_NUMBER", ""), "account_type": e("BANK_ACCOUNT_TYPE", "Checking"),
            "ach_routing": e("BANK_ROUTING", ""), "bank_name": e("BANK_NAME", ""), "currency": "USD"}


# ── orders ───────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────
def _cents(tier: str, term: str) -> int:
    return PRICES_USD[tier] * TERMS[term][1] * 100


def create_order(tier: str, email_addr: str, term: str = "month", renew_pin: str = "", now: Callable[[], float] = time.time) -> dict:
    """Open an order and give it an amount no other open order has."""
    tier = (tier or "").lower(); term = (term or "month").lower()
    if tier not in PRICES_USD:
        raise BankError(f"Unknown plan {tier!r}. Valid: {sorted(PRICES_USD)}")
    if term not in TERMS:
        raise BankError(f"Unknown term {term!r}. Valid: {sorted(TERMS)}")
    email_addr = (email_addr or "").strip()
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email_addr):
        raise BankError("A valid email address is required: the PIN is sent there.")
    renew_pin = renew_pin.strip().upper()
    if renew_pin and pins.lookup_pin(renew_pin) is None:
        raise BankError("That PIN was not found, so it cannot be renewed.")
    with _lock:
        db = _load()
        _expire(db, now())
        taken = {o["amount_cents"] for o in db["orders"].values() if o["status"] == "pending"}
        base = _cents(tier, term)
        free = [base + c for c in range(1, 100) if base + c not in taken]
        if not free:
            raise BankError("Too many open orders for this plan right now. Try again in a few hours.")
        amount = secrets.choice(free)
        oid = secrets.token_hex(8)
        t = now()
        db["orders"][oid] = {"id": oid, "tier": tier, "term": term, "email": email_addr, "amount_cents": amount, "renew_pin": renew_pin, "status": "pending",
                             "created_at": t, "expires_at": t + float(os.getenv("BANK_ORDER_HOURS", "48")) * 3600, "pin": "", "paid_at": None, "paid_via": ""}
        _save(db)
        return dict(db["orders"][oid])


def _expire(db: dict, t: float) -> None:
    for o in db["orders"].values():
        if o["status"] == "pending" and o["expires_at"] < t:
            o["status"] = "expired"


def get_order(oid: str) -> Optional[dict]:
    with _lock:
        db = _load()
        o = db["orders"].get(oid)
        return dict(o) if o else None


def list_orders() -> dict:
    with _lock:
        db = _load()
        return {"orders": list(db["orders"].values()), "unmatched": db["unmatched"]}


# ── alert parsing ────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────
_AMOUNT = re.compile(r"(?:USD|US\$|\$)\s?([0-9]{1,3}(?:,[0-9]{3})+(?:\.[0-9]{1,2})?|[0-9]+(?:\.[0-9]{1,2})?)|([0-9]{1,3}(?:,[0-9]{3})*\.[0-9]{2})\s?(?:USD)\b", re.I)
_NOT_THE_PAYMENT = re.compile(r"balance|fee|limit|available|charge", re.I)


def _to_cents(s: str) -> Optional[int]:
    try:
        return int((Decimal(s.replace(",", "")) * 100).to_integral_value())
    except InvalidOperation:
        return None


def amounts_in(text: str) -> list[int]:
    """Dollar amounts in the text as cents. A line about a balance or a fee is skipped: it is not the payment."""
    out: list[int] = []
    for line in text.splitlines():
        if _NOT_THE_PAYMENT.search(line):
            continue
        for m in _AMOUNT.finditer(line):
            c = _to_cents(m.group(1) or m.group(2))
            if c is not None and c not in out:
                out.append(c)
    return out


def _body_text(msg) -> str:
    parts = []
    for part in msg.walk():
        if part.get_content_type() in ("text/plain", "text/html") and not part.is_multipart():
            try:
                t = part.get_content()
            except Exception:
                continue
            if part.get_content_type() == "text/html":
                t = re.sub(r"<(br|/p|/div|/tr|/li|/h\d)[^>]*>", "\n", t, flags=re.I)
                t = re.sub(r"<[^>]+>", " ", t)
            parts.append(t)
    return "\n".join(parts)


def _allowed_senders() -> list[str]:
    return [s.strip().lower().lstrip("@") for s in os.getenv("BANK_ALERT_SENDERS", "grey.co").split(",") if s.strip()]


def _domain_ok(domain: str, allowed: list[str]) -> bool:
    domain = domain.lower().strip(".")
    return any(domain == a or domain.endswith("." + a) for a in allowed)


def _authenticated(msg, allowed: list[str]) -> bool:
    """The receiving server vouched for the bank's domain (dkim=pass header.d=<allowed>, or dmarc=pass for it)."""
    for h in msg.get_all("Authentication-Results") or []:
        h = str(h).lower()
        for m in re.finditer(r"dkim=pass[^;]*?header\.(?:d|i)=@?([a-z0-9.\-]+)", h):
            if _domain_ok(m.group(1), allowed):
                return True
        for m in re.finditer(r"dmarc=pass[^;]*?header\.from=([a-z0-9.\-]+)", h):
            if _domain_ok(m.group(1), allowed):
                return True
    return False


def parse_alert(raw: bytes) -> dict:
    """Returns {message_id, sender, subject, amounts, credit, trusted, reason}. Never raises on a odd mail: trusted=False says why."""
    msg = email.message_from_bytes(raw, policy=email.policy.default)
    sender = email.utils.parseaddr(str(msg.get("From", "")))[1].lower()
    domain = sender.rsplit("@", 1)[-1]
    allowed = _allowed_senders()
    subject = str(msg.get("Subject", ""))
    text = subject + "\n" + _body_text(msg)
    credit_words = [w.strip().lower() for w in os.getenv("BANK_CREDIT_WORDS", "received,credited,deposit,incoming,payment from").split(",") if w.strip()]
    out = {"message_id": str(msg.get("Message-ID", "")).strip() or f"nomid-{hash(raw) & 0xffffffff:x}", "sender": sender, "subject": subject,
           "amounts": amounts_in(text), "credit": any(w in text.lower() for w in credit_words), "trusted": False, "reason": ""}
    if not _domain_ok(domain, allowed):
        out["reason"] = f"sender {sender or '?'} is not an allowed bank sender"
    elif os.getenv("BANK_REQUIRE_DKIM", "1") != "0" and not _authenticated(msg, allowed):
        out["reason"] = "no dkim=pass / dmarc=pass recorded for the bank's domain (possible forgery)"
    else:
        out["trusted"] = True
    return out


# ── fulfilment ───────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────
def _notify_owner(subject: str, body: str) -> None:
    to = os.getenv("PROSPER_OWNER_EMAIL", "")
    if not to:
        print(f"⚠️  PROSPER_OWNER_EMAIL not set; owner notice not sent: {subject}")
        return
    try:
        from core.emailer import send_email
        send_email(to, subject, "<pre style='font:14px/1.5 monospace'>" + body.replace("<", "&lt;") + "</pre>", body)
    except Exception as e:                                                       # a failing mail provider must never lose the sale
        print(f"⚠️  owner notice failed ({e}): {subject}")


def _fulfil(db: dict, o: dict, via: str, now: Callable[[], float]) -> dict:
    """Issue (or extend) the PIN for a paid order and tell the customer and the owner. The caller saves db."""
    days = TERMS[o["term"]][0]
    t = now()
    if o["renew_pin"]:
        pin = o["renew_pin"]
        rec = pins.lookup_pin(pin) or {}
        start = max(t, float(rec.get("paid_until") or 0))
        pins.set_paid_until(pin, start + days * 86400, tier=o["tier"])
        new_customer = False
    else:
        pin = pins.record_pin(tier=o["tier"], customer_email=o["email"], stripe_session_id=f"bank:{o['id']}", amount_cents=o["amount_cents"], currency="usd")
        pins.set_paid_until(pin, t + days * 86400)
        new_customer = True
    o.update(status="paid", pin=pin, paid_at=t, paid_via=via)
    try:
        if new_customer:
            from core.emailer import send_pin_email
            send_pin_email(to=o["email"], pin=pin, tier=o["tier"], seats=pins.TIER_SEATS.get(o["tier"], 1))
        else:
            from core.emailer import send_subscription_event_email
            send_subscription_event_email(to=o["email"], subject="Your Prosper licence is renewed", body_html=f"<p>Thank you. Your licence <code>{pin}</code> is paid for another {days} days.</p>")
    except Exception as e:
        print(f"⚠️  customer email failed ({e}); PIN {pin} is saved and visible to the owner")
    _notify_owner(f"Prosper sale: {o['tier']} {o['term']} ${o['amount_cents'] / 100:,.2f}",
                  f"A {'renewal' if o['renew_pin'] else 'new customer'} paid by bank transfer ({via}).\n\nCustomer: {o['email']}\nPlan: {o['tier']} ({o['term']})\n"
                  f"Amount: ${o['amount_cents'] / 100:,.2f}\nPIN: {pin}\nOrder: {o['id']}")
    return o


def process_alert(alert: dict, now: Callable[[], float] = time.time) -> dict:
    """One parsed alert -> {'status': 'paid'|'duplicate'|'ignored'|'unmatched', ...}. Safe to call twice with the same alert."""
    with _lock:
        db = _load()
        if alert["message_id"] in db["seen"]:
            return {"status": "duplicate"}
        db["seen"].append(alert["message_id"])
        if not alert["trusted"]:
            _save(db)
            print(f"⚠️  bank alert ignored: {alert['reason']} (subject {alert['subject']!r})")
            return {"status": "ignored", "reason": alert["reason"]}
        if not alert["credit"] or not alert["amounts"]:
            _save(db)
            return {"status": "ignored", "reason": "not an incoming-money alert"}
        _expire(db, now())
        pending = {o["amount_cents"]: o for o in db["orders"].values() if o["status"] == "pending"}
        hits = [a for a in alert["amounts"] if a in pending]
        if len(hits) == 1:
            o = _fulfil(db, pending[hits[0]], "email:" + alert["message_id"], now)
            _save(db)
            return {"status": "paid", "order": o["id"], "pin": o["pin"]}
        entry = {"message_id": alert["message_id"], "subject": alert["subject"], "amounts": alert["amounts"], "at": now()}
        db["unmatched"].append(entry)
        _save(db)
    _notify_owner("Prosper: bank deposit that matches no order",
                  f"Amounts seen: {[f'${a / 100:,.2f}' for a in alert['amounts']]}\nSubject: {alert['subject']}\n\n"
                  "Either nobody opened an order for this amount, the order expired, or fees changed the amount in transit.\n"
                  "If it is a real sale, approve it: POST /payments/bank/orders/<order id>/confirm (GET /payments/bank/orders lists open orders).")
    return {"status": "unmatched"}


def confirm_order(oid: str, now: Callable[[], float] = time.time) -> dict:
    """The owner approves an order by hand (an alert that did not match, or money that arrived some other way)."""
    with _lock:
        db = _load()
        o = db["orders"].get(oid)
        if o is None:
            raise BankError("Order not found")
        if o["status"] == "paid":
            return dict(o)
        _fulfil(db, o, "owner", now)
        _save(db)
        return dict(o)


# ── mailbox ──────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────
def mailbox_configured() -> bool:
    return bool(os.getenv("IMAP_USER") and os.getenv("IMAP_PASSWORD"))


def poll_inbox(since_days: int = 3, imap_factory=None, now: Callable[[], float] = time.time) -> list[dict]:
    """One pass over the mailbox. Reads with BODY.PEEK so the owner's unread marks are untouched. Returns what happened to each bank mail."""
    import datetime
    import imaplib
    if not mailbox_configured():
        raise BankError("Set IMAP_USER and IMAP_PASSWORD (a Gmail app password) to read the bank alerts.")
    box = (imap_factory or (lambda: imaplib.IMAP4_SSL(os.getenv("IMAP_HOST", "imap.gmail.com"))))()
    results = []
    try:
        box.login(os.environ["IMAP_USER"], os.environ["IMAP_PASSWORD"])
        box.select("INBOX", readonly=True)
        since = (datetime.date.today() - datetime.timedelta(days=since_days)).strftime("%d-%b-%Y")
        for sender in _allowed_senders():
            typ, data = box.search(None, "SINCE", since, "FROM", sender)
            for num in (data[0].split() if typ == "OK" and data and data[0] else []):
                typ, parts = box.fetch(num, "(BODY.PEEK[])")
                if typ != "OK" or not parts or not isinstance(parts[0], tuple):
                    continue
                results.append(process_alert(parse_alert(parts[0][1]), now))
    finally:
        try:
            box.logout()
        except Exception:
            pass
    return results


async def poll_forever(every_s: int = 60) -> None:
    """Background loop for the owner's server. Errors are printed, never fatal: the next pass tries again."""
    import asyncio
    while True:
        try:
            done = await asyncio.get_running_loop().run_in_executor(None, poll_inbox)
            for r in done:
                if r["status"] in ("paid", "unmatched"):
                    print(f"💰 bank alert: {r}")
        except Exception as e:
            print(f"⚠️  bank mailbox poll failed: {e}")
        await asyncio.sleep(every_s)
