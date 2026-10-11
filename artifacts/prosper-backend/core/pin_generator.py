"""
core/pin_generator.py — Prosper 3.08 PIN Generator & Registry
=============================================================
3.08 changes:
  - stripe_subscription_id stored on every PIN record
  - find_pin_by_subscription_id() — lookup PIN by Stripe sub ID
  - flag_pin_payment_failed() / unflag_pin_payment_failed() — payment state
  - update_pin_tier() — upgrade/downgrade tier + seats in-place
  - revoke_pin() now marks as revoked (keeps record) instead of deleting

PIN format: XXXX-XXXX-XXXX  (groups of 4, uppercase alphanumeric, no 0/O/I/1)
"""
from __future__ import annotations

import json
import os
import secrets
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Optional

from core.install_paths import get_license_dir

# Unambiguous character set (no 0, O, I, 1, l)
_CHARS = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"

# Tier → seat mapping
TIER_SEATS = {
    "solo":       1,
    "team":       5,
    "studio":    20,
    "agency":   100,
    "enterprise": 999,
}


def tier_price_id(tier: str) -> str:
    hardcoded = {
        "solo":   os.getenv("PROSPER_STRIPE_PRICE_SOLO",   ""),
        "team":   os.getenv("PROSPER_STRIPE_PRICE_TEAM",   ""),
        "studio": os.getenv("PROSPER_STRIPE_PRICE_STUDIO", ""),
        "agency": os.getenv("PROSPER_STRIPE_PRICE_AGENCY", ""),
    }
    return hardcoded.get(tier, "")


def _pin_db_path() -> Path:
    return Path(get_license_dir()) / "pins.json"


def _load_db() -> dict:
    p = _pin_db_path()
    if not p.exists():
        return {}
    try:
        return json.loads(p.read_text())
    except Exception:
        return {}


def _save_db(db: dict) -> None:
    p = _pin_db_path()
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(db, indent=2))
    try:
        tmp.chmod(0o600)
    except Exception:
        pass
    tmp.rename(p)
    try:
        p.chmod(0o600)
    except Exception:
        pass


@dataclass
class PinRecord:
    pin: str
    tier: str
    seats: int
    customer_email: str
    stripe_session_id: str
    stripe_customer_id: str
    stripe_subscription_id: str          # NEW 3.08 — Stripe sub ID for lifecycle
    amount_cents: int
    currency: str
    created_at: float
    used: bool = False
    used_at: Optional[float] = None
    machine_id: Optional[str] = None
    revoked: bool = False                # NEW 3.08 — soft-revoke (keeps audit trail)
    payment_failed: bool = False         # NEW 3.08 — flagged by invoice.payment_failed
    payment_failed_at: Optional[float] = None
    machines: Optional[list] = None      # every machine this PIN is active on (a Team plan has several seats)


def generate_pin() -> str:
    """Generate a new unique PIN in XXXX-XXXX-XXXX format."""
    db = _load_db()
    for _ in range(100):
        raw = "".join(secrets.choice(_CHARS) for _ in range(12))
        pin = f"{raw[:4]}-{raw[4:8]}-{raw[8:]}"
        if pin not in db:
            return pin
    raise RuntimeError("PIN space exhausted — contact support")


def record_pin(
    tier: str,
    customer_email: str,
    stripe_session_id: str,
    stripe_customer_id: str = "",
    stripe_subscription_id: str = "",
    amount_cents: int = 0,
    currency: str = "usd",
) -> str:
    """Create, store, and return a new PIN for a successful payment."""
    pin   = generate_pin()
    seats = TIER_SEATS.get(tier, 1)
    rec   = PinRecord(
        pin=pin,
        tier=tier,
        seats=seats,
        customer_email=customer_email,
        stripe_session_id=stripe_session_id,
        stripe_customer_id=stripe_customer_id,
        stripe_subscription_id=stripe_subscription_id,
        amount_cents=amount_cents,
        currency=currency,
        created_at=time.time(),
    )
    db      = _load_db()
    db[pin] = asdict(rec)
    _save_db(db)
    return pin


def lookup_pin(pin: str) -> Optional[dict]:
    """Return the PIN record or None if not found."""
    return _load_db().get(pin)


def find_pin_by_session_id(session_id: str) -> Optional[dict]:
    """The PIN issued for a Stripe checkout session (Stripe retries webhooks: a repeat must not issue a second PIN)."""
    if not session_id:
        return None
    for record in _load_db().values():
        if record.get("stripe_session_id") == session_id:
            return record
    return None


def find_pin_by_subscription_id(subscription_id: str) -> Optional[dict]:
    """Return the first PIN record matching a Stripe subscription ID."""
    if not subscription_id:
        return None
    db = _load_db()
    for record in db.values():
        if record.get("stripe_subscription_id") == subscription_id:
            return record
    return None


def mark_used(pin: str, machine_id: str) -> bool:
    """Mark a PIN as used. Returns False if already used."""
    db = _load_db()
    if pin not in db:
        return False
    if db[pin].get("used"):
        return False
    db[pin]["used"]       = True
    db[pin]["used_at"]    = time.time()
    db[pin]["machine_id"] = machine_id
    _save_db(db)
    return True


def revoke_pin(pin: str) -> bool:
    """
    Soft-revoke a PIN — marks it revoked and keeps the audit record.
    Returns False if PIN not found.
    """
    db = _load_db()
    if pin not in db:
        return False
    db[pin]["revoked"]    = True
    db[pin]["revoked_at"] = time.time()
    _save_db(db)
    return True


def flag_pin_payment_failed(subscription_id: str) -> bool:
    """Flag the PIN for this subscription as having a failed payment."""
    db = _load_db()
    for pin_key, record in db.items():
        if record.get("stripe_subscription_id") == subscription_id:
            record["payment_failed"]    = True
            record["payment_failed_at"] = time.time()
            _save_db(db)
            return True
    return False


def unflag_pin_payment_failed(subscription_id: str) -> bool:
    """Clear the payment_failed flag after a successful retry."""
    db = _load_db()
    for pin_key, record in db.items():
        if record.get("stripe_subscription_id") == subscription_id:
            record["payment_failed"]    = False
            record["payment_failed_at"] = None
            _save_db(db)
            return True
    return False


def update_pin_tier(pin: str, new_tier: str) -> bool:
    """Update tier and seats for an upgraded/downgraded subscription."""
    db = _load_db()
    if pin not in db:
        return False
    db[pin]["tier"]       = new_tier
    db[pin]["seats"]      = TIER_SEATS.get(new_tier, 1)
    db[pin]["updated_at"] = time.time()
    _save_db(db)
    return True


def set_paid_until(pin: str, until: float, tier: str = "") -> bool:
    """Bank-transfer licences are paid for a term, not billed by a subscription: the activation service stops honouring them after this time
    (plus a short grace). A renewal moves it forward. A paid renewal also clears an old payment-failed flag."""
    db = _load_db()
    if pin not in db:
        return False
    db[pin]["paid_until"] = until
    db[pin]["payment_failed"] = False
    if tier and tier in TIER_SEATS:
        db[pin]["tier"] = tier
        db[pin]["seats"] = TIER_SEATS[tier]
    _save_db(db)
    return True


def list_pins() -> list[dict]:
    """Return all PIN records (admin use only)."""
    return list(_load_db().values())


def machines_of(rec: dict) -> list:
    """The machines a PIN is active on. A record from before seats were tracked has only the single legacy machine_id; an explicit (even
    empty) list always wins, otherwise freeing the last seat would fall back to the legacy field and never free it."""
    if rec.get("machines") is not None:
        return list(rec["machines"])
    return [rec["machine_id"]] if rec.get("machine_id") else []


def add_machine(pin: str, machine_id: str) -> str:
    """Activate the PIN on a machine. 'ok' (new or already active there), 'full' (all seats are in use) or 'unknown'. Seats come from the plan."""
    db = _load_db()
    rec = db.get(pin)
    if rec is None:
        return "unknown"
    machines = machines_of(rec)
    if machine_id in machines:
        return "ok"
    if len(machines) >= int(rec.get("seats") or 1):
        return "full"
    machines.append(machine_id)
    rec["machines"] = machines
    rec["used"] = True
    rec["used_at"] = rec.get("used_at") or time.time()
    rec["machine_id"] = rec.get("machine_id") or machine_id
    _save_db(db)
    return "ok"


def remove_machine(pin: str, machine_id: str) -> bool:
    """Free a seat (the user deactivated on that machine)."""
    db = _load_db()
    rec = db.get(pin)
    if rec is None:
        return False
    machines = [m for m in machines_of(rec) if m != machine_id]
    rec["machines"] = machines
    _save_db(db)
    return True


# ---- promotional licences -------------------------------------------------------------------------------------------------------------
# Two kinds, both free: a "lifetime" PIN (one per person, never expires) and a shared "launch" code that the first N people can redeem
# for a fixed free term. A redeemed launch code turns into that person's own PIN (with its own paid_until), so seats, revocation, the
# activation token and the download link work exactly as for a paid licence.
PROMO_LIFETIME = "lifetime"
PROMO_LAUNCH = "launch"
_promo_lock = __import__("threading").RLock()


def _promo_db_path() -> Path:
    return Path(get_license_dir()) / "promos.json"


def _load_promos() -> dict:
    p = _promo_db_path()
    try:
        return json.loads(p.read_text()) if p.exists() else {}
    except Exception:
        return {}


def _save_promos(db: dict) -> None:
    p = _promo_db_path()
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(db, indent=2))
    try:
        tmp.chmod(0o600)
    except Exception:
        pass
    tmp.replace(p)


def _new_promo_pin(tier: str, email: str, session_id: str, promo: str, paid_until: Optional[float]) -> str:
    pin = record_pin(tier, email, session_id)
    db = _load_db()
    db[pin]["promo"] = promo
    if paid_until is not None:
        db[pin]["paid_until"] = paid_until
    _save_db(db)
    return pin


def issue_lifetime_pin(email: str, tier: str = "solo") -> str:
    """A free PIN for life for this person (one per email: asking again returns the same PIN)."""
    email = email.strip().lower()
    if not email:
        raise ValueError("an email address is required")
    with _promo_lock:
        existing = find_pin_by_session_id(f"promo-{PROMO_LIFETIME}-{email}")
        if existing:
            return existing["pin"]
        return _new_promo_pin(tier, email, f"promo-{PROMO_LIFETIME}-{email}", PROMO_LIFETIME, None)


def create_launch_code(cap: int = 100, days: int = 60, tier: str = "solo", code: str = "") -> str:
    """A shared code the first `cap` people can redeem; each gets `days` free from their own first activation."""
    code = (code or "").strip().upper() or "LAUNCH-" + "".join(secrets.choice(_CHARS) for _ in range(6))
    with _promo_lock:
        db = _load_promos()
        if code in db:
            raise ValueError(f"launch code {code} already exists")
        db[code] = {"kind": PROMO_LAUNCH, "cap": int(cap), "days": int(days), "tier": tier, "created_at": time.time(), "redeemed": {}}
        _save_promos(db)
    return code


def is_launch_code(code: str) -> bool:
    return code in _load_promos()


def redeem_launch_code(code: str, machine_id: str, email: str = "", now: float = 0.0) -> tuple[str, Optional[str]]:
    """Returns (status, pin). status: 'ok' (a personal PIN is returned; the same machine asking again gets the same one), 'full' (all spots
    are taken) or 'unknown'. One person per machine, so one machine cannot use up the spots."""
    now = now or time.time()
    with _promo_lock:
        db = _load_promos()
        c = db.get(code)
        if c is None:
            return "unknown", None
        done = c["redeemed"].get(machine_id)
        if done:
            return "ok", done["pin"]
        if len(c["redeemed"]) >= int(c["cap"]):
            return "full", None
        pin = _new_promo_pin(c["tier"], email or f"launch-{machine_id[:8]}", f"promo-{code}-{machine_id}", PROMO_LAUNCH, now + int(c["days"]) * 86400)
        c["redeemed"][machine_id] = {"pin": pin, "at": now, "email": email}
        _save_promos(db)
        return "ok", pin


def launch_code_status(code: str) -> Optional[dict]:
    c = _load_promos().get(code)
    return None if c is None else {"cap": c["cap"], "days": c["days"], "redeemed": len(c["redeemed"]), "left": c["cap"] - len(c["redeemed"])}


def launch_pin_for(code: str, machine_id: str) -> Optional[str]:
    """The personal PIN a machine got from a launch code, if it redeemed one."""
    done = (_load_promos().get(code) or {}).get("redeemed", {}).get(machine_id)
    return done["pin"] if done else None
