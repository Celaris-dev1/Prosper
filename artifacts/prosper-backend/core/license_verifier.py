"""
core/license_verifier.py — Prosper 3.05 License Verifier
==========================================================
Changes from 3.03:
  - PROSPER_LICENSE_BYPASS removed entirely.
  - Periodic re-verification against the activation server every 72 hours.
  - Grace period (PROSPER_LICENSE_GRACE_DAYS, default 7) if server unreachable.
  - Last-verified state persisted in the hidden install directory (not /data).
  - Revoked licenses fail after the grace period with a clear shutdown message.
  - Machine ID binding: the token's machine_id must match the current machine.

Verification is offline by default (RSA public key embedded). The periodic
online check only validates that the server hasn't revoked the license since
activation — it does NOT expose secrets or send usage data.
"""
from __future__ import annotations

import asyncio
import json
import os
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from core.install_paths import get_license_dir

# ── Configuration ─────────────────────────────────────────────────────────────
_RECHECK_INTERVAL_HOURS = float(os.getenv("PROSPER_RECHECK_HOURS", "72"))
_GRACE_DAYS             = float(os.getenv("PROSPER_LICENSE_GRACE_DAYS", "7"))
_ACTIVATION_SERVER_URL  = os.getenv(
    "PROSPER_ACTIVATION_SERVER_URL", "https://activation.prolu.dev"
)

# The public key that licence tokens must be signed with. A release build trusts ONLY the key shipped in core/license_public_key.pem (written by
# `python scripts/license_tool.py keygen`; the private half stays with the owner, never in the repo). A developer build may also take
# PROSPER_LICENSE_PUBLIC_KEY from the environment, which a release build ignores: otherwise a customer could sign their own licences.
KEY_FILE = Path(__file__).with_name("license_public_key.pem")
TIERS = ("free", "pro", "studio")                     # the same tiers the pack store uses (conductor/packs/store.py)
# product plans (what checkout sells: core/pin_generator.TIER_SEATS) and old names -> the store tier that decides which packs may be installed
PLAN_TIERS = {"solo": "pro", "team": "pro", "studio": "studio", "agency": "studio", "enterprise": "studio",
              "starter": "free", "basic": "free", "personal": "pro"}


def _release() -> bool:
    from core.release import is_release
    return is_release()


def trusted_public_key() -> Optional[str]:
    if KEY_FILE.is_file():
        return KEY_FILE.read_text(encoding="utf-8").strip() or None
    if _release():
        return None                                    # a release build has no other source for the key
    return os.getenv("PROSPER_LICENSE_PUBLIC_KEY") or None


def normalise_tier(t: object) -> str:
    """A licence tier as the store knows it. An unrecognised tier is 'free', never a paid one."""
    t = str(t or "free").lower()
    t = PLAN_TIERS.get(t, t)
    return t if t in TIERS else "free"

# ── Paths (all inside the hidden install directory) ───────────────────────────
def _lic_dir() -> Path:
    return Path(get_license_dir())

def _token_path() -> Path:
    return _lic_dir() / ".t"          # JWT token file (hidden name)

def _state_path() -> Path:
    return _lic_dir() / ".v"          # last-verified state (hidden name)


# ── Data classes ──────────────────────────────────────────────────────────────
class LicenseError(Exception):
    """Raised when a valid license cannot be verified."""


@dataclass
class LicenseInfo:
    customer: str
    tier: str
    seats: int
    machine_id: str
    expires: str
    activated: bool = True


# ── Token I/O ─────────────────────────────────────────────────────────────────
def _load_token() -> Optional[str]:
    p = _token_path()
    if not p.exists():
        # Back-compat: also check the legacy ~/.prosper/license.json location
        legacy = Path.home() / ".prosper" / "license.json"
        if legacy.exists():
            try:
                data = json.loads(legacy.read_text())
                token = data.get("token")
                if token:
                    # Migrate to new hidden location
                    save_license(token)
                    return token
            except Exception:
                pass
        return None
    try:
        return p.read_text().strip() or None
    except OSError:
        return None


def save_license(token: str) -> None:
    """Persist the JWT to the hidden install directory."""
    p = _token_path()
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(token)
    try:
        p.chmod(0o600)
    except Exception:
        pass


def _delete_license() -> None:
    try:
        _token_path().unlink(missing_ok=True)
        _state_path().unlink(missing_ok=True)
    except Exception:
        pass
    try:
        from core.protected_assets import delete_content_key
        delete_content_key()
    except Exception:
        pass


# ── Offline JWT verification ───────────────────────────────────────────────────
def _verify_jwt(token: str, public_key_pem: str) -> dict:
    try:
        import jwt as pyjwt
        # RS256 only: allowing HS256 here with a public key is the classic algorithm-confusion hole (sign with the public key as the secret)
        claims = pyjwt.decode(
            token,
            public_key_pem,
            algorithms=["RS256"],
            options={"verify_exp": True, "require": ["exp"]},
        )
        return claims
    except ImportError:
        raise LicenseError("PyJWT is not installed. Run: pip install pyjwt[crypto]")
    except Exception as e:
        raise LicenseError(f"License token invalid or expired: {e}")


def _verify_jwt_hs256(token: str, secret: str) -> dict:
    try:
        import jwt as pyjwt
        return pyjwt.decode(token, secret, algorithms=["HS256"])
    except ImportError:
        raise LicenseError("PyJWT is not installed.")
    except Exception as e:
        raise LicenseError(f"License token invalid or expired: {e}")


def _current_machine_id() -> str:
    from core.install_paths import _machine_fingerprint
    return _machine_fingerprint()


# ── Verified-state persistence ────────────────────────────────────────────────
def _load_state() -> dict:
    p = _state_path()
    if not p.exists():
        return {}
    try:
        return json.loads(p.read_text())
    except Exception:
        return {}


def _save_state(state: dict) -> None:
    p = _state_path()
    p.write_text(json.dumps(state))
    try:
        p.chmod(0o600)
    except Exception:
        pass


# ── Online revocation check ───────────────────────────────────────────────────
async def _online_verify(token: str) -> dict:
    """
    POST /verify to the activation server.
    Returns {"valid": bool, "revoked": bool, "reason": str}.
    Raises on network error (caller applies grace period).
    """
    from core import activation_client
    resp = await activation_client.post(_ACTIVATION_SERVER_URL, "verify", {"token": token})
    resp.raise_for_status()
    return resp.json()


# ── Core check ────────────────────────────────────────────────────────────────
def check_license(*, license_path: Optional[Path] = None) -> LicenseInfo:
    """
    Verify the local license JWT.
    Raises LicenseError if no valid license is found.
    `license_path` is accepted for backward compat but ignored (we always
    use the hidden install directory).
    """
    token = _load_token()
    if not token:
        raise LicenseError(
            "No license found. Run: prosper activate --pin <YOUR-PIN>  "
            f"(Token expected at hidden install location)"
        )

    # ── Offline signature verification ──────────────────────────────────
    # The shared-secret (HS256) path is for developer machines only: in a release build an environment variable must not be able to
    # mint a valid licence.
    hs256_secret = "" if _release() else os.getenv("PROSPER_LICENSE_HS256_SECRET", "")
    claims: dict
    pub = trusted_public_key()

    if hs256_secret:
        claims = _verify_jwt_hs256(token, hs256_secret)
    elif pub:
        claims = _verify_jwt(token, pub)
    else:
        raise LicenseError(
            "No licence public key is installed (core/license_public_key.pem). "
            "A developer build can set PROSPER_LICENSE_PUBLIC_KEY instead."
        )

    # ── Machine binding ──────────────────────────────────────────────────
    token_machine = claims.get("machine_id", "")
    if token_machine and token_machine != _current_machine_id():
        raise LicenseError(
            "License is bound to a different machine. "
            "Deactivate on the original machine first."
        )

    # ── Revocation grace check ───────────────────────────────────────────
    state = _load_state()
    revoked_since: Optional[float] = state.get("revoked_since")
    if revoked_since:
        elapsed_days = (time.time() - revoked_since) / 86400
        grace = _GRACE_DAYS
        if elapsed_days > grace:
            _delete_license()
            raise LicenseError(
                f"License was revoked and the {grace}-day grace period has expired. "
                "Contact support to reactivate."
            )
        # Still within grace — allow but warn
        print(
            f"⚠️  Prosper: license revoked {elapsed_days:.1f} days ago. "
            f"{max(0, grace - elapsed_days):.1f} days remaining before shutdown."
        )

    return LicenseInfo(
        customer=claims.get("customer", ""),
        tier=normalise_tier(claims.get("tier")),
        seats=int(claims.get("seats", 1)),
        machine_id=claims.get("machine_id", ""),
        expires=str(claims.get("exp", "")),
    )


def current_tier() -> str:
    """The licence tier of this installation: 'free' when there is no valid licence. What the pack installer uses to decide what may be installed."""
    try:
        return check_license().tier
    except Exception:
        return "free"


# ── Periodic re-check (called by background task in main.py) ──────────────────
async def periodic_recheck() -> None:
    """
    Background loop: re-verify with the activation server every
    PROSPER_RECHECK_HOURS (default 72).  Applies a grace period of
    PROSPER_LICENSE_GRACE_DAYS (default 7) when the server is unreachable.
    Sets the revoked_since timestamp in state when revocation is confirmed.
    """
    interval_secs = _RECHECK_INTERVAL_HOURS * 3600

    while True:
        await asyncio.sleep(interval_secs)

        token = _load_token()
        if not token:
            continue  # nothing to check

        state = _load_state()

        try:
            result = await _online_verify(token)
        except Exception as e:
            # Server unreachable — apply grace period
            last_ok: Optional[float] = state.get("last_ok")
            if last_ok is None:
                # Never successfully verified online — start grace clock
                state.setdefault("grace_start", time.time())
            grace_start: float = state.get("grace_start", time.time())
            elapsed_days = (time.time() - grace_start) / 86400
            grace = _GRACE_DAYS

            if elapsed_days > grace:
                print(
                    f"❌ Prosper: license server unreachable for >{grace} days "
                    f"(last error: {e}). The licence is locked until the server is reachable and the licence is re-activated."
                )
                _delete_license()                  # the gate (core/license_gate.py) then refuses every API call until the user re-activates
            else:
                remaining = grace - elapsed_days
                print(
                    f"⚠️  Prosper: license server unreachable ({e}). "
                    f"Grace period: {remaining:.1f} days remaining."
                )
            _save_state(state)
            continue

        try:
            from core.protected_assets import delete_content_key, store_content_key
            if result.get("valid") and result.get("content_key"):
                store_content_key(result["content_key"], token)
            elif result.get("revoked"):
                delete_content_key()
        except Exception:
            pass

        if result.get("revoked"):
            if not state.get("revoked_since"):
                state["revoked_since"] = time.time()
                print(
                    f"❌ Prosper: license revoked by server "
                    f"({result.get('reason', 'no reason given')}). "
                    f"You have {_GRACE_DAYS} days before shutdown."
                )
            _save_state(state)
        elif not result.get("valid", True):
            # Invalid but not explicitly revoked — treat same as revoked
            if not state.get("revoked_since"):
                state["revoked_since"] = time.time()
                print("❌ Prosper: license marked invalid by server.")
            _save_state(state)
        else:
            # Clean verification — reset any grace/revocation state
            state = {"last_ok": time.time()}
            _save_state(state)
            print("✅ Prosper: license verified with activation server.")
