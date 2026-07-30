"""
core/secrets.py — Centralized internal secret-key resolution.

Previously, 11 call sites across core/cost_router.py, routes/master.py, and
routes/run.py each independently did:

    os.getenv("PROSPER_SECRET_KEY", "prosper-replit")   # or "prospernwo"

That meant two different hardcoded fallback values existed, both sitting in
plaintext in this public codebase — anyone who read the source knew the
default auth secret for master.py's internal sync/fix endpoints if an
operator forgot to set PROSPER_SECRET_KEY.

This module replaces all of that with one function. In production, a
missing PROSPER_SECRET_KEY is now a loud startup error instead of a silent,
guessable fallback. In development, a fallback is still allowed (so local
work isn't blocked by this), but it's generated once per process rather
than being a fixed, publicly-known string.
"""
from __future__ import annotations

import os
import secrets as _stdlib_secrets

_cached_dev_fallback: str | None = None


def get_prosper_secret_key() -> str:
    """
    Return the value to use for internal request signing/verification
    (e.g. the X-Prosper-Secret header checked in routes/master.py).

    - If PROSPER_SECRET_KEY is set in the environment, always use it.
    - If unset and ENVIRONMENT=production, raise — refuse to run with a
      guessable internal secret in a real deployment.
    - If unset in any other environment (dev/test), generate a random
      value once and cache it for the lifetime of this process. This is
      NOT the same value across restarts, so it can't be hardcoded or
      relied upon by anything outside this running process.
    """
    val = os.getenv("PROSPER_SECRET_KEY", "").strip()
    if val:
        return val

    if os.getenv("ENVIRONMENT", "development").lower() == "production":
        raise RuntimeError(
            "PROSPER_SECRET_KEY is not set. Refusing to start in production "
            "with no internal secret configured — see "
            "HF_SECRETS_AND_VARIABLES.md for how to generate one "
            "(`openssl rand -hex 32`) and where to set it."
        )

    global _cached_dev_fallback
    if _cached_dev_fallback is None:
        _cached_dev_fallback = _stdlib_secrets.token_hex(32)
    return _cached_dev_fallback
