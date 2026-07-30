"""
Cost Router — Prosper 3.46  (Multi-Provider Fallback Chain)
===========================================================
Fallback order (auto, no manual config needed):
  1. Fireworks (Gemma) — FIREWORKS_API_KEY
  2. Google / Gemini    — GOOGLE_API_KEY         (free tier)
  3. Groq               — GROQ_API_KEY           (free tier, fast)
  4. OpenRouter         — OPENROUTER_API_KEY     (pay-as-you-go)
  5. OpenAI             — OPENAI_API_KEY         (pay-as-you-go)
  6. TokenMix           — TOKENMIX_API_KEY       (last resort)

Set any combination of keys — Prosper will use whatever is available,
in order, skipping providers whose key is missing or whose circuit is open.
"""
from __future__ import annotations

import json
import os
from typing import Dict, List, Optional, Tuple

from core.secrets import get_prosper_secret_key

# ── Endpoint bases ──────────────────────────────────────────────────────────
FIREWORKS_BASE      = os.getenv("FIREWORKS_BASE",    "https://api.fireworks.ai/inference/v1")
GOOGLE_AI_BASE      = os.getenv("GOOGLE_AI_BASE",    "https://generativelanguage.googleapis.com/v1beta/openai")
GROQ_BASE           = os.getenv("GROQ_BASE",         "https://api.groq.com/openai/v1")
OPENROUTER_BASE     = os.getenv("OPENROUTER_BASE",   "https://openrouter.ai/api/v1")
OPENAI_BASE         = os.getenv("OPENAI_BASE",       "https://api.openai.com/v1")
TOKENMIX_BASE       = os.getenv("TOKENMIX_BASE",     "https://api.tokenmix.ai/v1")

# ── Mode → preferred logical model name ────────────────────────────────────────
_MODE_MODEL: Dict[str, str] = {
    "plan":                "deepseek-v4",
    "think":               "deepseek-v4",
    "research":            "deepseek-v4",
    "code":                "gpt-5-nano",
    "build":               "gpt-5-nano",
    "act":                 "gpt-5-nano",
    "default":             "gpt-5-nano",
    "conductor_plan":      "deepseek-v4",
    "conductor_build":     "gpt-5-nano",
    "conductor_review":    "gpt-5-nano",
    "conductor_stitch":    "gpt-5.4-nano",
    "conductor_integrate": "gpt-5.4-nano",
}

# ── BYOK env override ────────────────────────────────────────────────────────
_custom = os.getenv("PROSPER_MODEL_TIERS")
if _custom:
    try:
        pass  # reserved for future tier overrides
    except Exception:
        pass

_PRESSURE_COMPACT = float(os.getenv("PROSPER_PRESSURE_COMPACT", "0.6"))
_PRESSURE_MICRO   = float(os.getenv("PROSPER_PRESSURE_MICRO",   "0.85"))

def _get_keys(env_var: str) -> List[str]:
    """Return list of keys from a comma-separated env var. Empty list if not set."""
    val = os.getenv(env_var, "").strip()
    if not val:
        return []
    return [k.strip() for k in val.split(",") if k.strip()]

def get_all_provider_keys(provider: str) -> List[str]:
    """Return all keys for a provider (supports comma-separated key rotation)."""
    if provider == "fireworks":
        return _get_keys("FIREWORKS_API_KEY")
    if provider == "google":
        return _get_keys("GOOGLE_API_KEY")
    if provider == "groq":
        return _get_keys("GROQ_API_KEY")
    if provider == "openrouter":
        return _get_keys("OPENROUTER_API_KEY")
    if provider == "openai":
        return _get_keys("OPENAI_API_KEY")
    if provider == "tokenmix":
        return _get_keys("TOKENMIX_API_KEY")
    return []

def select_model(mode: str, budget_pressure: float = 0.0) -> dict:
    """Return model config dict for this call (used by legacy callers)."""
    preferred = _MODE_MODEL.get(mode, _MODE_MODEL["default"])
    # Resolve the logical model name to the Fireworks model ID
    model = _resolve_model("fireworks", preferred)
    return {
        "provider": "fireworks",
        "base":     FIREWORKS_BASE,
        "model":    model,
        "ctx":      128000,
        "cost":     0.0,
    }

# ── Per-provider fallback model mapping ─────────────────────────────────────
# Maps logical model names → each provider's equivalent model name.
_GOOGLE_MODELS: Dict[str, str] = {
    "deepseek-v4":    "gemini-2.0-flash",
    "gpt-5-nano":     "gemini-2.0-flash-lite",
    "gpt-5.4-nano":   "gemini-2.0-flash",
    "default":        "gemini-2.0-flash-lite",
}

_GROQ_MODELS: Dict[str, str] = {
    "deepseek-v4":    "llama-3.3-70b-versatile",
    "gpt-5-nano":     "llama-3.1-8b-instant",
    "gpt-5.4-nano":   "llama-3.3-70b-versatile",
    "default":        "llama-3.1-8b-instant",
}

_OPENROUTER_MODELS: Dict[str, str] = {
    "deepseek-v4":    "deepseek/deepseek-r1",
    "gpt-5-nano":     "google/gemini-2.0-flash-lite:free",
    "gpt-5.4-nano":   "deepseek/deepseek-r1",
    "default":        "google/gemini-2.0-flash-lite:free",
}

_OPENAI_MODELS: Dict[str, str] = {
    "deepseek-v4":    "gpt-4o",
    "gpt-5-nano":     "gpt-4o-mini",
    "gpt-5.4-nano":   "gpt-4o",
    "default":        "gpt-4o-mini",
}

_TOKENMIX_MODELS: Dict[str, str] = {
    "default": "qwen3.5-flash",
}

_FIREWORKS_MODELS: Dict[str, str] = {
    "deepseek-v4":    "accounts/fireworks/models/deepseek-v4-flash",
    "gpt-5-nano":     "accounts/fireworks/models/deepseek-v4-flash",
    "gpt-5.4-nano":   "accounts/fireworks/models/deepseek-v4-flash",
    "default":        "accounts/fireworks/models/deepseek-v4-flash",
}

def _resolve_model(provider: str, logical_model: str) -> str:
    """Map a logical model name to the equivalent for a provider."""
    if provider == "google":
        return _GOOGLE_MODELS.get(logical_model, _GOOGLE_MODELS["default"])
    if provider == "groq":
        return _GROQ_MODELS.get(logical_model, _GROQ_MODELS["default"])
    if provider == "openrouter":
        return _OPENROUTER_MODELS.get(logical_model, _OPENROUTER_MODELS["default"])
    if provider == "openai":
        return _OPENAI_MODELS.get(logical_model, _OPENAI_MODELS["default"])
    if provider == "tokenmix":
        return _TOKENMIX_MODELS.get("default")
    if provider == "fireworks":
        return _FIREWORKS_MODELS.get(logical_model, _FIREWORKS_MODELS["default"])
    # Fallback: return the logical model (should not happen for known providers)
    return logical_model

def build_attempt_list(mode: str, budget_pressure: float = 0.0) -> list:
    """
    Returns [(provider, base_url, model, [keys])] in priority order.

    Fallback chain (any provider with a key is included automatically):
      Fireworks → Google → Groq → OpenRouter → OpenAI → TokenMix

    A provider is skipped if it has no configured key.
    The circuit breaker in llm.py handles per-provider
    open/closed state at call time.
    """
    preferred = _MODE_MODEL.get(mode, _MODE_MODEL["default"])

    # Apply pressure-based model downgrades
    if budget_pressure >= _PRESSURE_MICRO:
        preferred = "gpt-5-nano"
    elif budget_pressure >= _PRESSURE_COMPACT:
        preferred = "gpt-5-nano"

    attempts: list = []

    # 1. Fireworks (if key present)
    fireworks_keys = get_all_provider_keys("fireworks")
    if fireworks_keys:
        model = _resolve_model("fireworks", preferred)
        attempts.append(("fireworks", FIREWORKS_BASE, model, fireworks_keys))

    # 2–6. BYOK providers — included if their key env var is set
    byok_chain = [
        ("google",      GOOGLE_AI_BASE),
        ("groq",        GROQ_BASE),
        ("openrouter",  OPENROUTER_BASE),
        ("openai",      OPENAI_BASE),
        ("tokenmix",    TOKENMIX_BASE),
    ]
    for provider, base in byok_chain:
        keys = get_all_provider_keys(provider)
        if keys:
            model = _resolve_model(provider, preferred)
            attempts.append((provider, base, model, keys))

    return attempts

def _invalidate_cache():
    """No-op stub called by llm_providers.py after key changes."""
    pass