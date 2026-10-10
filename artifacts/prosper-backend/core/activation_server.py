"""The activation service: turns a paid PIN into a signed licence token, and tells installations whether theirs is still good.

It runs on the OWNER's server, never on a customer's machine: it needs the licence private key (``PROSPER_LICENSE_PRIVATE_KEY_PATH``, the file
`scripts/license_tool.py keygen` wrote, kept outside the repository). The customer side is routes/activation.py (``POST /activate``) and
core/license_verifier.py (offline check plus a periodic ``/verify``).

    POST /activate   {pin, machine_id, customer_name}  -> {token, tier, plan, customer, expires}   (404 unknown PIN, 403 revoked / unpaid / seats full)
    POST /verify     {token}                           -> {valid, revoked, reason}                  (what the client's 72-hour re-check asks)
    POST /deactivate {pin, machine_id}                 -> {freed}                                   (gives a seat back)
    GET  /health

Seats: a plan allows N machines (core.pin_generator.TIER_SEATS). Activating the same machine again is harmless; the (N+1)th machine is refused
until one is deactivated. A PIN whose payment failed or that was revoked is refused, and /verify reports it so installations lock after their grace.
"""
from __future__ import annotations

import hashlib
import base64
import os
import time
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from core import pin_generator as pins
from core.license_verifier import normalise_tier

TOKEN_DAYS = int(os.getenv("PROSPER_LICENSE_DAYS", "366"))


class _Activate(BaseModel):
    pin: str
    machine_id: str
    customer_name: str = ""


class _Verify(BaseModel):
    token: str


class _Deactivate(BaseModel):
    pin: str
    machine_id: str


def _jti(pin: str) -> str:
    return hashlib.sha256(pin.encode()).hexdigest()[:20]


def _term_over(rec: dict, t: float) -> bool:
    """A bank-transfer licence carries paid_until; a Stripe one does not (Stripe cancels it through the webhook)."""
    from core.bank_transfer import GRACE_DAYS
    until = rec.get("paid_until")
    return bool(until) and t > float(until) + GRACE_DAYS * 86400


def create_app(private_pem: Optional[bytes] = None, now=time.time) -> FastAPI:
    import jwt
    from cryptography.hazmat.primitives import serialization

    path = os.getenv("PROSPER_LICENSE_PRIVATE_KEY_PATH", "")
    key = private_pem or (Path(path).read_bytes() if path and Path(path).is_file() else None)
    public = serialization.load_pem_private_key(key, None).public_key().public_bytes(serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo) if key else None
    app = FastAPI(title="Prosper activation service")
    ck_path = os.getenv("PROSPER_CONTENT_KEY_PATH", "")
    content_key_b64 = base64.b64encode(Path(ck_path).read_bytes()).decode() if ck_path and Path(ck_path).is_file() else ""

    def need_key():
        if not key:
            raise HTTPException(503, "the licence signing key is not configured (PROSPER_LICENSE_PRIVATE_KEY_PATH)")

    @app.get("/health")
    def health():
        return {"ok": True, "signing": bool(key)}

    @app.post("/activate")
    def activate(b: _Activate):
        need_key()
        pin = b.pin.strip().upper(); machine = b.machine_id.strip()
        if not pin or not machine:
            raise HTTPException(400, "pin and machine_id are required")
        rec = pins.lookup_pin(pin)
        if rec is None:
            raise HTTPException(404, "PIN not found")
        if rec.get("revoked"):
            raise HTTPException(403, "This PIN was revoked. Contact support.")
        if rec.get("payment_failed"):
            raise HTTPException(403, "The last payment for this licence failed. Update your payment method, then try again.")
        if _term_over(rec, now()):
            raise HTTPException(403, "This licence's paid term has ended. Renew it (Settings → Activate License → Renew), then try again.")
        if pins.add_machine(pin, machine) == "full":
            raise HTTPException(403, f"All {rec.get('seats', 1)} seat(s) of this licence are in use. Deactivate one machine first.")
        t = int(now())
        claims = {"customer": b.customer_name or rec.get("customer_email", ""), "tier": normalise_tier(rec.get("tier")), "plan": rec.get("tier"), "seats": int(rec.get("seats") or 1),
                  "machine_id": machine, "jti": _jti(pin), "iat": t, "exp": t + TOKEN_DAYS * 86400}
        token = jwt.encode(claims, key, algorithm="RS256")
        return {"token": token, "tier": claims["tier"], "plan": claims["plan"], "customer": claims["customer"], "expires": claims["exp"], **({"content_key": content_key_b64} if content_key_b64 else {})}

    @app.post("/verify")
    def verify(b: _Verify):
        need_key()
        try:
            claims = jwt.decode(b.token, public, algorithms=["RS256"], options={"require": ["exp"]})
        except Exception as e:
            return {"valid": False, "revoked": False, "reason": f"token invalid: {e}"}
        for rec in pins.list_pins():
            if _jti(rec["pin"]) == claims.get("jti"):
                if rec.get("revoked"):
                    return {"valid": False, "revoked": True, "reason": "revoked"}
                if rec.get("payment_failed"):
                    return {"valid": False, "revoked": False, "reason": "payment failed"}
                if _term_over(rec, now()):
                    return {"valid": False, "revoked": False, "reason": "paid term ended"}
                if claims.get("machine_id") and claims["machine_id"] not in pins.machines_of(rec):
                    return {"valid": False, "revoked": False, "reason": "this machine was deactivated"}
                return {"valid": True, "revoked": False, "reason": "", **({"content_key": content_key_b64} if content_key_b64 else {})}
        return {"valid": False, "revoked": False, "reason": "unknown licence"}

    @app.post("/deactivate")
    def deactivate(b: _Deactivate):
        return {"freed": pins.remove_machine(b.pin.strip().upper(), b.machine_id.strip())}

    return app
