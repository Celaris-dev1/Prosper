"""Verify a Stripe webhook the way Stripe documents it, with no network and no SDK, so it can be tested and never silently skipped.

The ``Stripe-Signature`` header looks like ``t=1700000000,v1=<hex>,v1=<hex>``; ``v1`` is HMAC-SHA256 of ``"{t}.{raw body}"`` with the endpoint's
signing secret. A request older than ``tolerance`` seconds is refused (replay protection). Any ``v1`` that matches is enough (key rotation).
"""
from __future__ import annotations

import hashlib
import hmac
import time
from typing import Optional


class SignatureError(Exception):
    pass


def parse(header: str):
    t, sigs = None, []
    for part in (header or "").split(","):
        k, _, v = part.strip().partition("=")
        if k == "t":
            t = v
        elif k == "v1" and v:
            sigs.append(v)
    return t, sigs


def sign(payload: bytes, secret: str, t: Optional[int] = None) -> str:
    """The header a correct sender would produce (used by tests and local tooling)."""
    t = int(time.time()) if t is None else t
    return f"t={t},v1=" + hmac.new(secret.encode(), f"{t}.".encode() + payload, hashlib.sha256).hexdigest()


def verify(payload: bytes, header: str, secret: str, tolerance: int = 300, now: Optional[float] = None) -> None:
    """Raises SignatureError unless the header is a valid, fresh signature of ``payload``."""
    if not secret:
        raise SignatureError("no signing secret is configured")
    t, sigs = parse(header)
    if not t or not sigs:
        raise SignatureError("missing or malformed Stripe-Signature header")
    try:
        ts = int(t)
    except ValueError:
        raise SignatureError("malformed timestamp")
    expected = hmac.new(secret.encode(), f"{t}.".encode() + payload, hashlib.sha256).hexdigest()
    if not any(hmac.compare_digest(expected, s) for s in sigs):
        raise SignatureError("signature does not match")
    if abs((time.time() if now is None else now) - ts) > tolerance:
        raise SignatureError("timestamp outside the tolerance (a replayed or very old request)")
