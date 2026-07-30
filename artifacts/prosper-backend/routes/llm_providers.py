"""
/llm/providers — Universal LLM Provider Key Management (V3.02)
==============================================================
Users can plug in any API key for ANY OpenAI-compatible LLM provider and it
will immediately be picked up by the router.

Built-in providers (all OpenAI-compatible endpoints):
  puter       — Puter.js sidecar at localhost:3099 (FREE, default, no key needed)
  openai      — api.openai.com
  anthropic   — (via OpenRouter, native format not yet supported)
  google      — generativelanguage.googleapis.com/v1beta/openai
  groq        — api.groq.com/openai/v1
  openrouter  — openrouter.ai/api/v1  (access ALL models with one key)
  together    — api.together.xyz/v1
  mistral     — api.mistral.ai/v1
  fireworks   — api.fireworks.ai/inference/v1
  perplexity  — api.perplexity.ai
  cohere      — api.cohere.ai/compatibility/v1
  custom      — user-defined base URL

Storage: JSON file at $PROSPER_DATA_DIR/llm_providers.json
"""
from __future__ import annotations

import json
import os
from typing import Any, Dict, List, Optional

import httpx
from fastapi import APIRouter, Header, HTTPException
from pydantic import BaseModel, Field

router = APIRouter()

SECRET = os.getenv("PROSPER_SECRET_KEY", "")
DATA_DIR = os.getenv("PROSPER_DATA_DIR", os.path.join(os.path.dirname(__file__), "..", "data"))
_PROVIDERS_FILE = os.path.join(DATA_DIR, "llm_providers.json")

# ── Built-in provider registry ────────────────────────────────────────
BUILTIN_PROVIDERS: Dict[str, Dict[str, Any]] = {
    "puter": {
        "name": "Puter.js (Free Default)",
        "base_url": os.getenv("PUTER_BASE", "http://localhost:3099/v1"),
        "key_required": False,
        "description": "Free AI via Puter.js cloud — no API key needed. GPT-4o, Claude, DeepSeek, Gemini.",
        "models": ["gpt-5-nano", "gpt-5.4-nano", "gpt-4o", "gpt-4o-mini", "deepseek-v4", "claude-4-sonnet", "gemini-2-flash"],
        "priority": 0,
        "badge": "FREE",
    },
    "openai": {
        "name": "OpenAI",
        "base_url": "https://api.openai.com/v1",
        "key_required": True,
        "description": "GPT-4o, GPT-4 Turbo, o3, o4-mini, and all OpenAI models.",
        "models": ["gpt-4o", "gpt-4o-mini", "o4-mini", "o3", "gpt-4-turbo"],
        "priority": 1,
        "badge": None,
    },
    "anthropic": {
        "name": "Anthropic (via OpenRouter)",
        "base_url": "https://openrouter.ai/api/v1",
        "key_required": True,
        "description": "Claude 3.5 Sonnet, Claude 3 Opus via OpenRouter. Use your OpenRouter key.",
        "models": ["anthropic/claude-3.5-sonnet", "anthropic/claude-3-opus", "anthropic/claude-3-haiku"],
        "priority": 2,
        "badge": None,
    },
    "google": {
        "name": "Google Gemini",
        "base_url": "https://generativelanguage.googleapis.com/v1beta/openai",
        "key_required": True,
        "description": "Gemini 2.0 Flash, Gemini 1.5 Pro via Google AI Studio (free tier available).",
        "models": ["gemini-2.0-flash", "gemini-1.5-pro", "gemini-1.5-flash"],
        "priority": 2,
        "badge": "FREE TIER",
    },
    "groq": {
        "name": "Groq",
        "base_url": "https://api.groq.com/openai/v1",
        "key_required": True,
        "description": "Ultra-fast inference. Llama 3.1 405B, Mixtral, Gemma. Free tier available.",
        "models": ["llama-3.1-70b-versatile", "llama-3.1-8b-instant", "mixtral-8x7b-32768", "gemma2-9b-it"],
        "priority": 2,
        "badge": "FAST",
    },
    "openrouter": {
        "name": "OpenRouter",
        "base_url": "https://openrouter.ai/api/v1",
        "key_required": True,
        "description": "One key for 200+ models: Claude, GPT-4, Gemini, Llama, Mistral, and more.",
        "models": ["openai/gpt-4o", "anthropic/claude-3.5-sonnet", "google/gemini-pro-1.5", "meta-llama/llama-3.1-405b-instruct"],
        "priority": 2,
        "badge": "200+ MODELS",
    },
    "together": {
        "name": "Together AI",
        "base_url": "https://api.together.xyz/v1",
        "key_required": True,
        "description": "Open-source models at scale. Llama, Mistral, Qwen, DBRX.",
        "models": ["meta-llama/Meta-Llama-3.1-70B-Instruct-Turbo", "mistralai/Mixtral-8x22B-Instruct-v0.1"],
        "priority": 3,
        "badge": None,
    },
    "mistral": {
        "name": "Mistral AI",
        "base_url": "https://api.mistral.ai/v1",
        "key_required": True,
        "description": "Mistral Large, Mistral Nemo, Codestral. European AI.",
        "models": ["mistral-large-latest", "mistral-nemo", "codestral-latest"],
        "priority": 3,
        "badge": None,
    },
    "fireworks": {
        "name": "Fireworks AI",
        "base_url": "https://api.fireworks.ai/inference/v1",
        "key_required": True,
        "description": "Fast open-source inference. Llama, Qwen, DeepSeek, Mixtral.",
        "models": ["accounts/fireworks/models/llama-v3p1-70b-instruct", "accounts/fireworks/models/deepseek-v3"],
        "priority": 3,
        "badge": None,
    },
    "perplexity": {
        "name": "Perplexity",
        "base_url": "https://api.perplexity.ai",
        "key_required": True,
        "description": "Sonar models with real-time web search built in.",
        "models": ["sonar-pro", "sonar", "sonar-reasoning"],
        "priority": 3,
        "badge": "WEB SEARCH",
    },
    "cohere": {
        "name": "Cohere",
        "base_url": "https://api.cohere.ai/compatibility/v1",
        "key_required": True,
        "description": "Command R+ for RAG and enterprise. OpenAI-compatible endpoint.",
        "models": ["command-r-plus", "command-r", "command"],
        "priority": 3,
        "badge": None,
    },
}


# ── Storage ───────────────────────────────────────────────────────────
def _load() -> Dict[str, Any]:
    try:
        with open(_PROVIDERS_FILE, "r") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return {}


def _save(data: Dict[str, Any]) -> None:
    os.makedirs(os.path.dirname(_PROVIDERS_FILE), exist_ok=True)
    with open(_PROVIDERS_FILE, "w") as f:
        json.dump(data, f, indent=2)


def get_active_providers() -> List[Dict[str, Any]]:
    """Return ordered list of active providers for cost_router. Puter always first."""
    stored = _load()
    result = []

    # Always add Puter first (free, no key needed)
    puter_stored = stored.get("puter", {})
    if puter_stored.get("enabled", True):  # on by default
        result.append({
            "name": "puter",
            "base_url": BUILTIN_PROVIDERS["puter"]["base_url"],
            "api_key": "__puter_no_key__",
            "models": BUILTIN_PROVIDERS["puter"]["models"],
            "priority": 0,
        })

    # Add user-configured providers in priority order
    for provider_name, stored_data in sorted(stored.items(), key=lambda x: x[1].get("priority", 99)):
        if provider_name == "puter":
            continue
        if not stored_data.get("enabled", False):
            continue
        api_key = stored_data.get("api_key", "")
        if not api_key:
            continue
        builtin = BUILTIN_PROVIDERS.get(provider_name, {})
        base_url = stored_data.get("base_url") or builtin.get("base_url", "")
        if not base_url:
            continue
        result.append({
            "name": provider_name,
            "base_url": base_url,
            "api_key": api_key,
            "models": stored_data.get("preferred_model")
                       and [stored_data["preferred_model"]]
                       or builtin.get("models", []),
            "priority": stored_data.get("priority", builtin.get("priority", 5)),
        })

    # Fallback: read from env vars for tokenmix
    tokenmix_key = os.getenv("TOKENMIX_API_KEY", "")
    if tokenmix_key and "tokenmix" not in stored:
        result.append({
            "name": "tokenmix",
            "base_url": os.getenv("TOKENMIX_BASE", "https://api.tokenmix.ai/v1"),
            "api_key": tokenmix_key,
            "models": ["qwen3.5-flash"],
            "priority": 10,
        })

    return result


# ── Schemas ───────────────────────────────────────────────────────────
class ProviderUpsert(BaseModel):
    provider: str = Field(..., description="Provider name from the registry (e.g. 'openai', 'groq') or 'custom'")
    api_key: str = Field("", description="API key (empty for Puter)")
    base_url: Optional[str] = Field(None, description="Override base URL (required for 'custom')")
    preferred_model: Optional[str] = Field(None, description="Default model to use for this provider")
    enabled: bool = Field(True)


class ProviderTestRequest(BaseModel):
    provider: str
    api_key: Optional[str] = None
    base_url: Optional[str] = None
    model: Optional[str] = None


def _auth(secret: str) -> None:
    if SECRET and secret != SECRET:
        raise HTTPException(status_code=401, detail="Unauthorized")


# ── Endpoints ─────────────────────────────────────────────────────────
@router.get("/providers")
async def list_providers(x_prosper_secret: str = Header("")):
    """List all built-in providers with their configuration status."""
    _auth(x_prosper_secret)
    stored = _load()
    out = []
    for name, info in BUILTIN_PROVIDERS.items():
        stored_entry = stored.get(name, {})
        out.append({
            "name": name,
            "display_name": info["name"],
            "description": info["description"],
            "base_url": stored_entry.get("base_url") or info["base_url"],
            "key_required": info["key_required"],
            "configured": not info["key_required"] or bool(stored_entry.get("api_key")),
            "enabled": stored_entry.get("enabled", name == "puter"),
            "preferred_model": stored_entry.get("preferred_model"),
            "models": info["models"],
            "priority": stored_entry.get("priority", info["priority"]),
            "badge": info.get("badge"),
        })
    # Add custom providers
    for name, entry in stored.items():
        if name not in BUILTIN_PROVIDERS:
            out.append({
                "name": name,
                "display_name": entry.get("display_name", name),
                "description": "Custom provider",
                "base_url": entry.get("base_url", ""),
                "key_required": True,
                "configured": bool(entry.get("api_key")),
                "enabled": entry.get("enabled", False),
                "preferred_model": entry.get("preferred_model"),
                "models": [],
                "priority": entry.get("priority", 5),
                "badge": "CUSTOM",
            })
    out.sort(key=lambda p: p["priority"])
    return {"providers": out}


@router.post("/providers")
async def upsert_provider(body: ProviderUpsert, x_prosper_secret: str = Header("")):
    """Add or update a provider. Set api_key='' + enabled=False to disable."""
    _auth(x_prosper_secret)
    if body.provider == "custom" and not body.base_url:
        raise HTTPException(400, "base_url is required for custom providers")

    stored = _load()
    entry = stored.get(body.provider, {})

    # Mask existing key if new one is empty (keep existing)
    if body.api_key:
        entry["api_key"] = body.api_key
    entry["enabled"] = body.enabled
    if body.base_url:
        entry["base_url"] = body.base_url
    if body.preferred_model:
        entry["preferred_model"] = body.preferred_model
    if body.provider not in BUILTIN_PROVIDERS:
        entry["display_name"] = body.provider
    entry["priority"] = BUILTIN_PROVIDERS.get(body.provider, {}).get("priority", 5)

    stored[body.provider] = entry
    _save(stored)

    # Reload cost_router cache
    try:
        from core import cost_router
        cost_router._invalidate_cache()
    except Exception:
        pass

    return {"ok": True, "provider": body.provider, "enabled": body.enabled}


@router.delete("/providers/{provider_name}")
async def delete_provider(provider_name: str, x_prosper_secret: str = Header("")):
    """Remove a provider config (built-ins can be re-added; custom ones are deleted)."""
    _auth(x_prosper_secret)
    stored = _load()
    if provider_name not in stored:
        raise HTTPException(404, f"Provider '{provider_name}' not found")
    del stored[provider_name]
    _save(stored)
    try:
        from core import cost_router
        cost_router._invalidate_cache()
    except Exception:
        pass
    return {"ok": True, "deleted": provider_name}


@router.post("/providers/{provider_name}/test")
async def test_provider(provider_name: str, body: ProviderTestRequest, x_prosper_secret: str = Header("")):
    """Send a minimal chat completion to verify the key and endpoint work."""
    _auth(x_prosper_secret)
    stored = _load()
    stored_entry = stored.get(provider_name, {})
    builtin = BUILTIN_PROVIDERS.get(provider_name, {})

    api_key = body.api_key or stored_entry.get("api_key") or ""
    base_url = body.base_url or stored_entry.get("base_url") or builtin.get("base_url", "")
    model = body.model or stored_entry.get("preferred_model") or (builtin.get("models") or [None])[0]

    if provider_name == "puter":
        # Puter doesn't need a key — just probe the sidecar
        base_url = builtin["base_url"]
        api_key = "__puter_no_key__"
        model = model or "gpt-5-nano"

    if not base_url:
        raise HTTPException(400, "No base_url configured for this provider")
    if not model:
        raise HTTPException(400, "No model configured for this provider")

    headers: Dict[str, str] = {"Content-Type": "application/json"}
    if api_key and api_key != "__puter_no_key__":
        headers["Authorization"] = f"Bearer {api_key}"

    payload = {
        "model": model,
        "messages": [{"role": "user", "content": "Say 'OK' and nothing else."}],
        "max_tokens": 10,
        "temperature": 0.0,
    }

    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.post(f"{base_url}/chat/completions", headers=headers, json=payload)
        if resp.status_code >= 400:
            return {"ok": False, "status": resp.status_code, "error": resp.text[:300]}
        data = resp.json()
        content = data["choices"][0]["message"]["content"]
        return {"ok": True, "provider": provider_name, "model": model, "response": content, "status": resp.status_code}
    except Exception as e:
        return {"ok": False, "error": str(e)}


@router.get("/providers/models")
async def list_all_models(x_prosper_secret: str = Header("")):
    """List all known models grouped by provider."""
    _auth(x_prosper_secret)
    return {
        name: {
            "display_name": info["name"],
            "models": info["models"],
            "badge": info.get("badge"),
        }
        for name, info in BUILTIN_PROVIDERS.items()
    }
