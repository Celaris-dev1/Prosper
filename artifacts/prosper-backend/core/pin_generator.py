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
