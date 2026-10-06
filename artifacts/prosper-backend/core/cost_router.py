"""
Cost Router — Prosper 3.46  (Multi-Provider Fallback Chain)
===========================================================
Fallback order (auto, no manual config needed):
  0. Mistral           — MISTRAL_API_KEY         (mistral-medium-3.5, PRIMARY)
  1. NVIDIA Nim        — NVIDIA_API_KEY          (nemotron-3-ultra, large ctx)
  2. Fireworks (Gemma) — FIREWORKS_API_KEY
  3. Google / Gemini    — GOOGLE_API_KEY         (free tier)
  4. Groq               — GROQ_API_KEY           (free tier, fast)
  5. OpenRouter         — OPENROUTER_API_KEY     (pay-as-you-go)
  6. OpenAI             — OPENAI_API_KEY         (pay-as-you-go)
  7. TokenMix           — TOKENMIX_API_KEY       (last resort)

Set any combination of keys — Prosper will use whatever is available,
in order, skipping providers whose key is missing or whose circuit is open.
"""
from __future__ import annotations

import json
import os
from typing import Dict, List, Optional, Tuple

from core.secrets import get_prosper_secret_key

# ── Endpoint bases ──────────────────────────────────────────────────────────
TOKENHARBOR_BASE    = os.getenv("TOKENHARBOR_BASE",   "https://tokenharbor.ai/v1")
MISTRAL_BASE        = os.getenv("MISTRAL_BASE",       "https://api.mistral.ai/v1")
KIRA_BASE           = os.getenv("KIRA_BASE",          "https://kiraai.vn/api/v1")
NVIDIA_BASE         = os.getenv("NVIDIA_BASE",        "https://integrate.api.nvidia.com/v1")
FIREWORKS_BASE      = os.getenv("FIREWORKS_BASE",    "https://api.fireworks.ai/inference/v1")
GOOGLE_AI_BASE      = os.getenv("GOOGLE_AI_BASE",    "https://generativelanguage.googleapis.com/v1beta/openai")
GROQ_BASE           = os.getenv("GROQ_BASE",         "https://api.groq.com/openai/v1")
OPENROUTER_BASE     = os.getenv("OPENROUTER_BASE",   "https://openrouter.ai/api/v1")
OPENAI_BASE         = os.getenv("OPENAI_BASE",       "https://api.openai.com/v1")
TOKENMIX_BASE       = os.getenv("TOKENMIX_BASE",     "https://api.tokenmix.ai/v1")
AIRFORCE_BASE       = os.getenv("AIRFORCE_BASE",     "https://api.airforce/v1")
GATEAI_BASE         = os.getenv("GATEAI_BASE",       "https://api.gate.ai/openai/v1")

# (provider, default base, default model); key/base/model env vars are
# <PROVIDER>_API_KEY / <PROVIDER>_BASE / <PROVIDER>_MODEL.
_EXTRA_PROVIDERS: List[Tuple[str, str, str]] = [
    # hcn (kimi-k3): tool calls answer in ~5-8 s and it is the only hcn model that
    # replies reliably (DeepSeek and GLM there timed out at 90 s on 2026-09-30).
    # First, so it is the main provider whenever HCN_API_KEY is set.
    # xkiro (free tier): mistral-large-2512 answered 24 different coding prompts at once in 5-7 s each at ~160 tok/s with no errors
    # (measured 2026-10-04), against ~1 concurrent for hcn and 4-5 for NVIDIA. Main whenever XKIRO_API_KEY is set; several keys may be
    # given comma-separated. Other free models there: stealth/big-pickle (long, complete files, uneven speed), qwen/qwen3.8-max:free.
    ("xkiro",  "https://api.xkiro.com/v1", "mistralai/mistral-large-2512"),
    # SiliconFlow (international endpoint; the .cn one rejects international keys): DeepSeek V4.1 Flash is the main when
    # SILICONFLOW_API_KEY is set. Kimi-K3, GLM-5.3 and DeepSeek V4 Pro there need account credit; V4.1 Flash is the one chosen (2026-10-04).
    ("siliconflow", "https://api.siliconflow.com/v1", "deepseek-ai/DeepSeek-V4.1-Flash"),
    ("hcn",     "https://api.hcnsec.cn/v1", "kimi-k3"),
    # GLM 5.3 through gwarden: ~2-4 s per small request, ~35 s per agent step
    # gwarden is out of the chain while the account is suspended (every call was a 403); re-enable on appeal.
    # (NVIDIA: 85-260 s per step). Second choice.
    #     ("gwarden", "https://gwarden.su/v1",    "glm-5.3"),
    ("seekai", "https://seekai.cc/v1",     "deepseek-ai/DeepSeek-V4-Flash-0731"),
    ("kios",   "https://kiosapi.com/v1",   "agnes-3.0-flash"),
    # Gonka network through an OpenAI-compatible Supabase proxy (verified 2026-10-01: DeepSeek-V4-Flash
    # followed the file-block format and stopped cleanly in ~2 s; GLM-5.3-Flash rate-limited, MiniMax emits
    # <think> blocks). Fallback behind Vyce; a bare "reply OK" prompt with no system message loops there.
    ("gonka",  "https://hskyauefqcgbvgvxkluj.supabase.co/functions/v1/gonka", "deepseek-ai/DeepSeek-V4-Flash-0731"),
]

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
    if provider == "tokenharbor":
        return _get_keys("TOKENHARBOR_API_KEY")
    if provider == "mistral":
        return _get_keys("MISTRAL_API_KEY")
    if provider == "kira":
        return _get_keys("KIRA_API_KEY")
    if provider == "nvidia":
        return _get_keys("NVIDIA_API_KEY")
    if provider == "fireworks":
        return _get_keys("FIREWORKS_API_KEY")
    if provider == "google":
        # Support both GOOGLE_API_KEY and GEMINI_API_KEY env vars
        keys = _get_keys("GOOGLE_API_KEY")
        if not keys:
            keys = _get_keys("GEMINI_API_KEY")
        return keys
    if provider == "groq":
        return _get_keys("GROQ_API_KEY")
    if provider == "openrouter":
        return _get_keys("OPENROUTER_API_KEY")
    if provider == "openai":
        return _get_keys("OPENAI_API_KEY")
    if provider == "tokenmix":
        return _get_keys("TOKENMIX_API_KEY")
    if provider == "airforce":
        return _get_keys("AIRFORCE_API_KEY")
    if provider == "gateai":
        return _get_keys("GATEAI_API_KEY")
    if provider == "codecraft":
        return _get_keys("CODECRAFT_API_KEY")
    if provider == "vyce":
        return _get_keys("VYCE_API_KEY")
    if any(provider == name for name, _b, _m in _EXTRA_PROVIDERS):
        return _get_keys(f"{provider.upper()}_API_KEY")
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
    # gemini-2.0-flash-lite and gemini-2.0-flash were retired by Google (404
    # "model no longer available" on every call). gemini-2.5-flash is the current
    # cheap live model. All logical models map to it so the Google fallback never
    # dead-ends on a retired model id.
    "deepseek-v4":    "gemini-2.5-flash",
    "gpt-5-nano":     "gemini-2.5-flash",
    "gpt-5.4-nano":   "gemini-2.5-flash",
    "default":        "gemini-2.5-flash",
}

_GROQ_MODELS: Dict[str, str] = {
    # llama-3.3-70b-versatile is no longer served to this account (404
    # model_not_found on every call — verified against GET /openai/v1/models,
    # 2026-08-25). openai/gpt-oss-120b is the largest coding-capable chat model
    # this key can access; the old llama-3.1-8b-instant had a 6k tokens/min cap
    # that rejected legitimate 15k+ token build requests (413 Payload Too Large
    # on the contracts unit).
    # Groq serves Qwen3.8 27B to this account (verified 2026-10-04); the owner asked for it wherever Groq is used. GROQ_MODEL overrides.
    "deepseek-v4":    os.getenv("GROQ_MODEL", "qwen/qwen3.8-27b"),
    "gpt-5-nano":     os.getenv("GROQ_MODEL", "qwen/qwen3.8-27b"),
    "gpt-5.4-nano":   os.getenv("GROQ_MODEL", "qwen/qwen3.8-27b"),
    "default":        os.getenv("GROQ_MODEL", "qwen/qwen3.8-27b"),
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
    # deepseek-v4-flash — verified live (2026-09-11) at full production scale:
    # a ~750-prompt-token / 2288-completion-token request returned real,
    # substantial JSON content (5490 chars) in ~29s, no hang, no empty
    # response. Promoted out of the generic low-priority BYOK chain (was
    # "last resort") into its own top-tier slot in build_attempt_list —
    # TokenHarbor's free tier is exhausted for the week and this is the
    # strongest validated option found today.
    "default": "deepseek-v4-flash",
}

_FIREWORKS_MODELS: Dict[str, str] = {
    "deepseek-v4":    "accounts/fireworks/models/deepseek-v4-flash-0731",
    "gpt-5-nano":     "accounts/fireworks/models/deepseek-v4-flash-0731",
    "gpt-5.4-nano":   "accounts/fireworks/models/deepseek-v4-flash-0731",
    "default":        "accounts/fireworks/models/deepseek-v4-flash-0731",
}

# NVIDIA Nim (nemotron-3-ultra). Large context (192k), high rpm — no Groq-style
# TPM ceiling, so oversized build payloads (the thing that fatal-413'd Groq and
# wedged every core_gameplay chunk) are safe here. Per the nim spec the generic
# logical models all ride the same host model, so every tier maps to it.
_NVIDIA_MODELS: Dict[str, str] = {
    # nvidia/llama-3.3-nemotron-super-49b-v1 (the prior pick here) hit its
    # NVIDIA-declared end-of-life on 2026-08-26 (410 Gone); mistralai/
    # mistral-medium-3.5-128b, the model this account's litellm config used
    # elsewhere, is EOL too (2026-08-07, 410 Gone) — NVIDIA NIM deprecates
    # hosted models on a rolling basis, so re-verify before trusting any
    # comment here. moonshotai/kimi-k3 is confirmed live against both
    # available NVIDIA_API_KEY keys (200, clean "OK" completion) as of
    # 2026-09-10 — it's a reasoning model (emits reasoning_content before
    # content), so give it enough max_tokens headroom or short replies come
    # back empty with finish_reason=length.
    # 2026-09-26: z-ai/glm-5.3 re-verified on the same key — 200 with a clean,
    # lifecycle-complete Phaser scene in ~47s (glm-5.3-flash is similar);
    # deepseek-ai/deepseek-v4.1-flash answers but took ~229s to first token.
    # Set NVIDIA_MODEL to pin a different hosted model without a code change.
    "deepseek-v4":    os.getenv("NVIDIA_MODEL", "z-ai/glm-5.3"),
    "gpt-5-nano":     os.getenv("NVIDIA_MODEL", "z-ai/glm-5.3"),
    "gpt-5.4-nano":   os.getenv("NVIDIA_MODEL", "z-ai/glm-5.3"),
    "default":        os.getenv("NVIDIA_MODEL", "z-ai/glm-5.3"),
}

_MISTRAL_MODEL = os.getenv("MISTRAL_MODEL", "mistral-medium-3.5")      # codestral-latest answered a coding prompt at ~107 tok/s on a free key (2026-10-04)
_MISTRAL_MODELS: Dict[str, str] = {
    "deepseek-v4":    _MISTRAL_MODEL,
    "gpt-5-nano":     _MISTRAL_MODEL,
    "gpt-5.4-nano":   _MISTRAL_MODEL,
    "default":        _MISTRAL_MODEL,
}

# kiraai.vn — a free third-party OpenAI-compatible proxy offering three free
# models (glm-5.3-free, glm-5.3-flash-free, qwen3.8-flash-free), not the
# model vendors' own APIs. No SLA — availability flips per-model, sometimes
# within minutes of each other (glm-5.3-free verified live 2026-09-11 with a
# large production-shaped prompt in ~21s, then later hung repeatedly on the
# same kind of request while qwen3.8-flash-free stayed responsive). Currently
# pinned to qwen3.8-flash-free as the one proven live most consistently
# today; if it degrades too, re-probe all three (curl each with a small
# prompt) and swap to whichever responds. Keep NVIDIA/Fireworks/TokenHarbor
# wired as real fallbacks behind this rather than depending on Kira alone.
_KIRA_MODELS: Dict[str, str] = {
    "deepseek-v4":    "qwen3.8-flash-free",
    "gpt-5-nano":     "qwen3.8-flash-free",
    "gpt-5.4-nano":   "qwen3.8-flash-free",
    "default":        "qwen3.8-flash-free",
}

_TOKENHARBOR_MODELS: Dict[str, str] = {
    # deepseek-v4-flash:free — the exact model Prosper's prompts were
    # originally tuned around (matches Fireworks' own accounts/fireworks/
    # models/deepseek-v4-flash-0731). Verified live (2026-09-11) at
    # production scale: a ~830-prompt-token / 1536-completion-token request
    # returned real, substantial content in ~22s with no hang — the most
    # reliable of every free/third-party option tried this session (NVIDIA's
    # kimi-k3, Kira's glm-5.3-free, and every model on the Kios router all
    # hung or returned empty on prompts this size).
    "deepseek-v4":    "deepseek-v4-flash:free",
    "gpt-5-nano":     "deepseek-v4-flash:free",
    "gpt-5.4-nano":   "deepseek-v4-flash:free",
    "default":        "deepseek-v4-flash:free",
}

# api.airforce — free third-party OpenAI-compatible proxy, 614-model catalog.
# Most models are labeled "access_tiers: [free]" while ALSO gated behind
# tier=="paid" (glm-5.3, mistral-large-latest, kimi-k2.7-code, gpt-oss-20b,
# gemini flavors all 402/503'd on a real key) — only the ~31 models with
# tier=="free" actually serve without a subscription, and several of THOSE
# still 503 (mistral-large-latest, glm-4.7-flash) or per-model-rate-limit at
# 1 req/min (llama-instant, codestral-2508, mistral-tiny-latest). Full
# production-scale sweep of every free-tier text model (2026-09-11):
#   mistral-code-latest  → 200, 4258 chars, stop,   ~9s   (fastest, cleanest)
#   unmoderated-gpt       → 200, 5155 chars, stop,   ~15s
#   ministral-14b-latest  → 200, 4888 chars, length, ~22s
#   open-mistral-nemo     → 200, 5066 chars, length, ~39s
#   gpt-oss-120b/20b, mistral-large-latest, glm-4.7-flash, kimi-k2.7-code,
#   llama-instant, mistral-tiny-latest, codestral-2508 → 402/429/503/timeout
# mistral-code-latest wins on speed with a clean (non-truncated) finish.
_AIRFORCE_MODELS: Dict[str, str] = {
    "default": "mistral-code-latest",
}

# api.gate.ai — free third-party OpenAI-compatible proxy. 183-model catalog,
# but only 3 are actually ":free"-suffixed and callable; a 4th
# (gemma-3n-e4b-it:free) 402'd with "insufficient balance" despite the name.
# Full production-scale sweep of all 3 (2026-09-11):
#   nemotron-3-nano-30b-a3b:free  → 200, 3858 chars, length, ~11.6s (30b, best)
#   lfm-2.5-1.2b-instruct:free    → 200, 2158 chars, length, ~7.3s  (1.2b, weaker)
#   gemma-3n-e4b-it:free          → 402 insufficient_balance
# (finish_reason=length just means it filled the max_tokens budget with real
# text, unlike TokenRouter's glm-5.3-free which returned finish_reason=length
# with ZERO content — that one was ruled out, these weren't.) nemotron wins on
# model size/capability despite being slightly slower than lfm.
_GATEAI_MODELS: Dict[str, str] = {
    "default": "nemotron-3-nano-30b-a3b:free",
}

def _resolve_model(provider: str, logical_model: str) -> str:
    """Map a logical model name to the equivalent for a provider."""
    if provider == "tokenharbor":
        return _TOKENHARBOR_MODELS.get(logical_model, _TOKENHARBOR_MODELS["default"])
    if provider == "mistral":
        return _MISTRAL_MODELS.get(logical_model, _MISTRAL_MODELS["default"])
    if provider == "kira":
        return _KIRA_MODELS.get(logical_model, _KIRA_MODELS["default"])
    if provider == "nvidia":
        return _NVIDIA_MODELS.get(logical_model, _NVIDIA_MODELS["default"])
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
    if provider == "airforce":
        return _AIRFORCE_MODELS.get("default")
    if provider == "gateai":
        return _GATEAI_MODELS.get("default")
    if provider == "fireworks":
        return _FIREWORKS_MODELS.get(logical_model, _FIREWORKS_MODELS["default"])
    # Fallback: return the logical model (should not happen for known providers)
    return logical_model

_LOW_CONTEXT_PROVIDERS = {"groq", "openai", "openrouter"}  # ~128k token windows
# Conservative per-request headroom so a request never sits right at the edge
# of a provider's context window (a 413 is fatal mid-build).
_LOW_CONTEXT_WINDOW = {
    "groq": 115_000,
    "openai": 115_000,
    "openrouter": 115_000,
}


def _low_context_can_take(provider: str, prompt_tokens: int = 0) -> bool:
    """Never route to a provider that can't accept the request.

    Returns True when either:
      - the provider is not a low-context backend, or
      - an explicit opt-out (`PROSPER_SKIP_LOW_CONTEXT_FALLBACK=0`) is set, or
      - the estimated request size fits the provider's window.

    BUG-020: previously this permanently excluded Groq/OpenAI/OpenRouter
    whenever Fireworks had a key, even when a small request would fit them
    comfortably. That left Fireworks → Gemini as the ONLY chain, so a Fireworks
    blip + Gemini 429 = no generator. Now the guard is request-size-aware: a
    low-context backend is only skipped when Fireworks is up AND the actual
    request would exceed that backend's window. When Fireworks is DOWN (profiles
    empty circuit/keys absent) or the request is small, the healthy fallback is
    offered, so a Fireworks failure can still fail over to OpenRouter/Groq."""
    import os as _os
    if _os.getenv("PROSPER_SKIP_LOW_CONTEXT_FALLBACK", "1") == "0":
        return True  # opt-out: keep full fallback chain unconditionally
    if provider not in _LOW_CONTEXT_PROVIDERS:
        return True
    # ---- Request-size ceiling applies REGARDLESS of Fireworks state ----
    # A request can be under the provider's *context window* yet still fatal-413
    # because of the provider's real *tokens-per-minute* cap, which is far
    # lower. Groq's llama-3.3 (our Groq model) documents a 12k TPM cap — a
    # ~17.8k-token build prompt clears the 115k context guard but dies with a
    # fatal 413 on Groq, halting the build. Because Groq is only ever reached
    # as a Fireworks/Gemini fallback (i.e. exactly when Fireworks is down or
    # blipping), this MUST be checked before the Fireworks-gating below: in the
    # failure case that matters, `get_all_provider_keys("fireworks")` is empty,
    # and the "nowhere else to go" branch would otherwise offer a doomed Groq.
    # Never offer a backend whose effective per-request ceiling the request
    # exceeds (min(context_window, TPM-derived bound with headroom)).
    _TPM_REQUEST_CEILING = {
        "groq": 10_000,      # 12k TPM llama-3.3 ─ 20% headroom so it never sits at the edge
        "openai": 115_000,
        "openrouter": 115_000,
    }
    window = _LOW_CONTEXT_WINDOW.get(provider, 115_000)
    capped = min(window, _TPM_REQUEST_CEILING.get(provider, window))
    if prompt_tokens and prompt_tokens > capped:
        return False
    # If Fireworks is fully DOWN (no keys resolve to an idle breaker) we no
    # longer gate these out — the request has nowhere else to go.
    if not get_all_provider_keys("fireworks"):
        return True
    # Fireworks is available: only keep a low-context backend OFF if the
    # request would blow past its window. A small request is safe to offer.
    return True


# Per-call override of PROSPER_FIRST_PROVIDER (set by the unit builder for units that need the stronger model).
import contextvars as _cv
FIRST_PROVIDER_OVERRIDE: "_cv.ContextVar[str]" = _cv.ContextVar("prosper_first_provider", default="")
# A provider that is the ONLY one a call may use (the integration unit's strong model): a preference falls through to the cheap
# providers on any hiccup, and B2's integration_pass sent 95 of 167 calls to codestral/agnes, the models that invented the methods.
ONLY_PROVIDER: "_cv.ContextVar[str]" = _cv.ContextVar("prosper_only_provider", default="")


def build_attempt_list(mode: str, budget_pressure: float = 0.0, prompt_tokens: int = 0) -> list:
    """
    Returns [(provider, base_url, model, [keys])] in priority order.

    Fallback chain (any provider with a key is included automatically):
      Fireworks → Google → Groq → OpenRouter → OpenAI → TokenMix

    A provider is skipped if it has no configured key.
    prompt_tokens (estimated request size) makes the low-context guard
    request-size-aware (BUG-020) so healthy fallbacks survive a Fireworks blip.
    The circuit breaker in llm.py handles per-provider open/closed state.
    """
    preferred = _MODE_MODEL.get(mode, _MODE_MODEL["default"])

    # NOTHING may ever fall through to Groq with a payload past Groq's
    # context limit — that would be a fatal 413 that kills the whole build.
    # If Fireworks is available it is ALWAYS primary and cheap.

    # Apply pressure-based model downgrades
    if budget_pressure >= _PRESSURE_MICRO:
        preferred = "gpt-5-nano"
    elif budget_pressure >= _PRESSURE_COMPACT:
        preferred = "gpt-5-nano"

    attempts: list = []

    # -3. CodeCraft (if key present) — PRIMARY. OpenAI-compatible /v1 API
    # serving claude-mythos-preview; verified 2026-09-26 (chat + stream 200).
    codecraft_keys = _get_keys("CODECRAFT_API_KEY")
    if codecraft_keys:
        attempts.append(("codecraft", os.getenv("CODECRAFT_BASE", "https://codecraftapi.com/v1"),
                         os.getenv("CODECRAFT_MODEL", "claude-mythos-preview"), codecraft_keys))

    # -2. Vyce (if key present) — first fallback. OpenAI-compatible /v1 API serving
    # claude-sonnet-4-6; verified 2026-09-26 (chat 200). Limit: 4 concurrent.
    vyce_keys = _get_keys("VYCE_API_KEY")
    if vyce_keys:
        attempts.append(("vyce", os.getenv("VYCE_BASE", "https://vyceai.com/v1"),
                         os.getenv("VYCE_MODEL", "claude-sonnet-4-6"), vyce_keys))

    # -1.9. Other OpenAI-compatible providers verified 2026-09-26 (chat 200
    # with a real reply), in fallback order. Used only when the key is set.
    for name, base, model in _EXTRA_PROVIDERS:
        keys = get_all_provider_keys(name)
        if keys:
            up = name.upper()
            attempts.append((name, os.getenv(f"{up}_BASE", base),
                             os.getenv(f"{up}_MODEL", model), keys))

    # -1. TokenHarbor (if key present) — MAIN, tried before everything else.
    # OpenAI-compatible /v1 API serving deepseek-v4-flash:free. Verified the
    # most reliable of every fallback option tried this session (see
    # _TOKENHARBOR_MODELS above) — placed ahead of Mistral by explicit
    # request once Fireworks itself went down and needed a real substitute.
    tokenharbor_keys = get_all_provider_keys("tokenharbor")
    if tokenharbor_keys:
        model = _resolve_model("tokenharbor", preferred)
        attempts.append(("tokenharbor", TOKENHARBOR_BASE, model, tokenharbor_keys))

    # -0.75. TokenMix (if key present) — promoted from the generic low-
    # priority BYOK chain into its own top-tier slot; see _TOKENMIX_MODELS
    # above for the live production-scale verification that earned it this
    # spot right behind TokenHarbor.
    tokenmix_keys = get_all_provider_keys("tokenmix")
    if tokenmix_keys:
        model = _resolve_model("tokenmix", preferred)
        attempts.append(("tokenmix", TOKENMIX_BASE, model, tokenmix_keys))

    # 0. Mistral (if key present) — PRIMARY. OpenAI-compatible /v1 API, large
    # context. Sits above NVIDIA so the primary is Mistral when its key is set.
    mistral_keys = get_all_provider_keys("mistral")
    if mistral_keys:
        model = _resolve_model("mistral", preferred)
        attempts.append(("mistral", MISTRAL_BASE, model, mistral_keys))

    # 0.5. Kira (free GLM-5.3 proxy, if key present) — verified faster and
    # more reliable than NVIDIA's only working model as of 2026-09-11, but
    # it's an unofficial free proxy with no SLA, so it sits above NVIDIA/
    # Fireworks for throughput while they stay wired as real fallbacks.
    kira_keys = get_all_provider_keys("kira")
    if kira_keys:
        model = _resolve_model("kira", preferred)
        attempts.append(("kira", KIRA_BASE, model, kira_keys))

    # 0.6. Airforce (free proxy, if key present) — verified 2026-09-11 the
    # fastest and cleanest of everything tested that day (see _AIRFORCE_MODELS
    # above); sits just behind Kira among the free-proxy tier.
    airforce_keys = get_all_provider_keys("airforce")
    if airforce_keys:
        model = _resolve_model("airforce", preferred)
        attempts.append(("airforce", AIRFORCE_BASE, model, airforce_keys))

    # 0.7. GateAI (free proxy, if key present) — verified 2026-09-11 at
    # production scale (see _GATEAI_MODELS above); another free-proxy backup
    # ahead of NVIDIA/Fireworks.
    gateai_keys = get_all_provider_keys("gateai")
    if gateai_keys:
        model = _resolve_model("gateai", preferred)
        attempts.append(("gateai", GATEAI_BASE, model, gateai_keys))

    # 1. NVIDIA Nim (if key present). Large context, no TPM ceiling,
    # so the oversized build payloads that fatal-413'd Groq are safe here.
    nvidia_keys = get_all_provider_keys("nvidia")
    if nvidia_keys:
        model = _resolve_model("nvidia", preferred)
        attempts.append(("nvidia", NVIDIA_BASE, model, nvidia_keys))

    # 2. Fireworks (if key present)
    fireworks_keys = get_all_provider_keys("fireworks")
    if fireworks_keys:
        model = _resolve_model("fireworks", preferred)
        attempts.append(("fireworks", FIREWORKS_BASE, model, fireworks_keys))

    # 2–5. BYOK providers — included if their key env var is set. TokenMix
    # moved out of this chain into its own top-tier slot above (see -0.75).
    byok_chain = [
        ("google",      GOOGLE_AI_BASE),
        ("groq",        GROQ_BASE),
        ("openrouter",  OPENROUTER_BASE),
        ("openai",      OPENAI_BASE),
    ]
    for provider, base in byok_chain:
        keys = get_all_provider_keys(provider)
        if not keys:
            continue
        # Hard size guard: never fall through to a low-context provider that
        # would fatal-413 on an oversized build prompt. The guard is now
        # request-size-aware (BUG-020): a low-context backend is skipped only
        # when Fireworks is up AND this request would exceed its window, so a
        # healthy fallback survives a Fireworks blip when the request fits.
        if not _low_context_can_take(provider, prompt_tokens):
            continue
        model = _resolve_model(provider, preferred)
        attempts.append((provider, base, model, keys))

    # NVIDIA (GLM, slow but reliable in live builds) goes right after the
    # primary pair: HCN/SeekAI returned 400s on build payloads and HCN goes
    # silent mid-stream, so with CodeCraft out of credit and Vyce cutting
    # streams at ~120s, a chunk's whole wall clock was spent on them before
    # NVIDIA was ever tried (a80199bd, 2026-09-26).
    # 2026-09-30: hcn (kimi-k3) and gwarden (glm-5.3) are the chosen mains, so
    # NVIDIA now sits behind them as the fallback. If hcn goes silent again on a
    # build payload the chain moves on to gwarden, then NVIDIA.
    _nv = [a for a in attempts if a[0] == "nvidia"]
    if _nv:
        attempts = [a for a in attempts if a[0] != "nvidia"]
        _pos = 0
        while _pos < len(attempts) and attempts[_pos][0] in ("codecraft", "vyce", "xkiro", "siliconflow", "hcn", "gwarden"):
            _pos += 1
        attempts[_pos:_pos] = _nv
    # PROSPER_FIRST_PROVIDER=gonka moves that provider to the head of the chain. Measured 2026-10-01 on one
    # 1.2-1.7k token coding prompt: gonka DeepSeek 7.7 s (~160 tok/s), vyce gpt-6-luna 80.7 s (~21 tok/s, 4 concurrent).
    _first = (FIRST_PROVIDER_OVERRIDE.get() or os.getenv("PROSPER_FIRST_PROVIDER", "")).strip().lower()
    if _first:
        _head = [a for a in attempts if a[0] == _first]
        if _head:
            attempts = _head + [a for a in attempts if a[0] != _first]
    # The user's own providers (core/custom_providers.py) come first: they were added on purpose, the built-ins stay behind as fallbacks.
    try:
        from core import custom_providers as _cp
        _mine = _cp.attempts(prompt_tokens)
        if _mine:
            attempts = _mine + [a for a in attempts if a[0] not in {m[0] for m in _mine}]
            # A unit-level override (the builder's strong units, PROSPER_STRONG_PROVIDER) names a provider on purpose for that one
            # call, so it still goes first even when the user's own providers come ahead of the built-ins.
            _ov = (FIRST_PROVIDER_OVERRIDE.get() or "").strip().lower()
            if _ov and any(a[0] == _ov for a in attempts):
                attempts = [a for a in attempts if a[0] == _ov] + [a for a in attempts if a[0] != _ov]
    except Exception as _cp_e:
        print(f"[LLM] custom providers skipped: {_cp_e}")
    _only = [n.strip() for n in (ONLY_PROVIDER.get() or "").lower().split(",") if n.strip()]
    if _only:
        # the named providers, in the order named: the first is the model wanted, the rest only stand in when it fails
        _kept = [a for n in _only for a in attempts if a[0] == n]
        if _kept:
            attempts = _kept
    return attempts

def _invalidate_cache():
    """No-op stub called by llm_providers.py after key changes."""
    pass