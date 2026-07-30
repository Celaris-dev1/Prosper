"""
core/credentials_store.py — Prosper 3.06 Persistent Credentials Store
======================================================================
Saves API keys/secrets entered via the UI to the hidden install directory.
Credentials are loaded at startup and injected into os.environ so every
module that reads from the environment picks them up automatically.

Storage:
  {hidden_dir}/creds.json  (chmod 600, owned by the running user)

The file is plain JSON inside the already-protected hidden directory
(chmod 700). The machine-fingerprinted directory name makes it hard to
locate without knowing the fingerprint.

All read/write is done atomically (write to .tmp, then rename) to avoid
corrupt files on crash.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Optional

from core.install_paths import get_license_dir

# ── Credentials that Prosper understands ─────────────────────────────────────
# Format: (env_key, label, category, is_multiline, is_optional)
KNOWN_CREDENTIALS: list[tuple[str, str, str, bool, bool]] = [
    # Core
    ("PROSPER_SECRET_KEY",          "Session Secret Key",           "Core",          False, False),
    # LLM / AI
    ("PUTER_API_KEY",               "Puter.js API Key",             "AI / LLM",      False, True),
    ("TOKENMIX_API_KEY",            "TokenMix / Qwen API Key",      "AI / LLM",      False, True),
    ("GOOGLE_API_KEY",              "Google Gemini / Vision Key",   "AI / LLM",      False, True),
    # Video & Media
    ("PEXELS_API_KEY",              "Pexels API Key",               "Video & Media", False, True),
    ("PIXABAY_API_KEY",             "Pixabay API Key",              "Video & Media", False, True),
    ("YOUTUBE_API_KEY",             "YouTube Data API Key",         "Video & Media", False, True),
    # Notifications
    ("TELEGRAM_BOT_TOKEN",          "Telegram Bot Token",           "Notifications", False, True),
    ("TELEGRAM_CHAT_ID",            "Telegram Chat ID",             "Notifications", False, True),
    # Storage
    ("UPSTASH_REDIS_REST_URL",      "Upstash Redis URL",            "Storage",       False, True),
    ("UPSTASH_REDIS_REST_TOKEN",    "Upstash Redis Token",          "Storage",       False, True),
    ("REDIS_URL",                   "Redis URL (self-hosted)",      "Storage",       False, True),
    # Stripe / Payments
    ("STRIPE_SECRET_KEY",           "Stripe Secret Key (sk_live/sk_test)",  "Payments",      False, False),
    ("STRIPE_WEBHOOK_SECRET",       "Stripe Webhook Secret (whsec_...)",    "Payments",      False, False),
    ("PROSPER_STRIPE_PRICE_SOLO",   "Stripe Price ID — Solo ($49/mo)",      "Payments",      False, True),
    ("PROSPER_STRIPE_PRICE_TEAM",   "Stripe Price ID — Team ($249/mo)",     "Payments",      False, True),
    ("PROSPER_STRIPE_PRICE_STUDIO", "Stripe Price ID — Studio ($749/mo)",   "Payments",      False, True),
    ("PROSPER_STRIPE_PRICE_AGENCY", "Stripe Price ID — Agency ($1999/mo)",  "Payments",      False, True),
    ("PROSPER_SUPPORT_EMAIL",       "Support Email (shown to customers)",    "Payments",      False, True),
    # License
    ("PROSPER_ACTIVATION_SERVER_URL","Activation Server URL",       "License",       False, True),
    ("PROSPER_LICENSE_PUBLIC_KEY",  "License Public Key (PEM)",     "License",       True,  True),
    ("PROSPER_LICENSE_HS256_SECRET","License HS256 Secret",         "License",       False, True),
]

KNOWN_KEYS = {c[0] for c in KNOWN_CREDENTIALS}

# ── File path ─────────────────────────────────────────────────────────────────
def _creds_path() -> Path:
    return Path(get_license_dir()) / "creds.json"


# ── Atomic write ──────────────────────────────────────────────────────────────
def _atomic_write(path: Path, data: dict) -> None:
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=2))
    try:
        tmp.chmod(0o600)
    except Exception:
        pass
    tmp.rename(path)
    try:
        path.chmod(0o600)
    except Exception:
        pass


# ── Public API ────────────────────────────────────────────────────────────────
def load_all() -> dict[str, str]:
    """Return all saved credentials as a plain dict."""
    p = _creds_path()
    if not p.exists():
        return {}
    try:
        return json.loads(p.read_text())
    except Exception:
        return {}


def inject_into_env() -> list[str]:
    """
    Load saved credentials and inject them into os.environ.
    Existing env vars take priority (so docker -e flags still override).
    Returns list of keys that were injected.
    """
    creds = load_all()
    injected = []
    for key, value in creds.items():
        if key not in os.environ and value:
            os.environ[key] = value
            injected.append(key)
    return injected


def save(updates: dict[str, str]) -> dict[str, str]:
    """
    Merge `updates` into the saved credentials file.
    Skips unknown keys. Deletes entries whose value is empty string.
    Returns the full saved state after the merge.
    """
    current = load_all()
    for key, value in updates.items():
        if key not in KNOWN_KEYS:
            continue  # silently ignore unknown keys
        if value == "" or value is None:
            current.pop(key, None)
        else:
            current[key] = value
    _atomic_write(_creds_path(), current)
    # Apply to live environment immediately
    for key, value in updates.items():
        if key in KNOWN_KEYS and value:
            os.environ[key] = value
        elif key in KNOWN_KEYS and not value:
            os.environ.pop(key, None)
    return current


def delete(key: str) -> None:
    """Remove a single credential."""
    if key not in KNOWN_KEYS:
        return
    current = load_all()
    current.pop(key, None)
    _atomic_write(_creds_path(), current)
    os.environ.pop(key, None)


def status() -> dict[str, str]:
    """
    Return a safe status dict: key → 'set' | 'unset'.
    Never returns actual credential values to callers.
    """
    saved = load_all()
    result = {}
    for key, *_ in KNOWN_CREDENTIALS:
        env_val = os.environ.get(key, "")
        saved_val = saved.get(key, "")
        result[key] = "set" if (env_val or saved_val) else "unset"
    return result
