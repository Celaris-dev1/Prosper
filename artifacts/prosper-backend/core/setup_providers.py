"""Providers the setup page offers, and a live key test.

Every entry names the environment variables the pipeline already reads (core/cost_router.py), so saving a key here is enough: no other
configuration is needed. Keys are never logged and never returned by the API (only a masked tail).
"""
from __future__ import annotations

from typing import Dict, List, Optional

import httpx

# id, label, key variable, base variable, model variable, default base, default model, note
PROVIDERS: List[Dict[str, str]] = [
    {"id": "vyce", "label": "Vyce", "key": "VYCE_API_KEY", "base_env": "VYCE_BASE", "model_env": "VYCE_MODEL",
     "base": "https://vyceai.com/v1", "model": "claude-sonnet-4-6", "note": "Claude models through one OpenAI-compatible endpoint"},
    {"id": "hcn", "label": "hcn", "key": "HCN_API_KEY", "base_env": "HCN_BASE", "model_env": "HCN_MODEL",
     "base": "https://api.hcnsec.cn/v1", "model": "kimi-k3", "note": "Kimi, DeepSeek and others; serves about one request at a time"},
    {"id": "xkiro", "label": "xkiro", "key": "XKIRO_API_KEY", "base_env": "XKIRO_BASE", "model_env": "XKIRO_MODEL",
     "base": "https://api.xkiro.com/v1", "model": "mistralai/mistral-large-2512", "note": "Has a free tier"},
    {"id": "siliconflow", "label": "SiliconFlow", "key": "SILICONFLOW_API_KEY", "base_env": "SILICONFLOW_BASE", "model_env": "SILICONFLOW_MODEL",
     "base": "https://api.siliconflow.com/v1", "model": "deepseek-ai/DeepSeek-V4.1-Flash", "note": "DeepSeek V4.1 Flash"},
    {"id": "nvidia", "label": "NVIDIA NIM", "key": "NVIDIA_API_KEY", "base_env": "NVIDIA_BASE", "model_env": "NVIDIA_MODEL",
     "base": "https://integrate.api.nvidia.com/v1", "model": "", "note": "Hosted open models; slower, several keys help"},
    {"id": "mistral", "label": "Mistral", "key": "MISTRAL_API_KEY", "base_env": "MISTRAL_BASE", "model_env": "MISTRAL_MODEL",
     "base": "https://api.mistral.ai/v1", "model": "", "note": "Mistral's own API"},
    {"id": "openrouter", "label": "OpenRouter", "key": "OPENROUTER_API_KEY", "base_env": "OPENROUTER_BASE", "model_env": "OPENROUTER_MODEL",
     "base": "https://openrouter.ai/api/v1", "model": "", "note": "Pay as you go, many models"},
    {"id": "openai", "label": "OpenAI", "key": "OPENAI_API_KEY", "base_env": "OPENAI_BASE", "model_env": "OPENAI_MODEL",
     "base": "https://api.openai.com/v1", "model": "", "note": "Pay as you go"},
    {"id": "google", "label": "Google Gemini", "key": "GOOGLE_API_KEY", "base_env": "GOOGLE_AI_BASE", "model_env": "GOOGLE_MODEL",
     "base": "https://generativelanguage.googleapis.com/v1beta/openai", "model": "", "note": "Has a free tier"},
    {"id": "groq", "label": "Groq", "key": "GROQ_API_KEY", "base_env": "GROQ_BASE", "model_env": "GROQ_MODEL",
     "base": "https://api.groq.com/openai/v1", "model": "", "note": "Has a free tier, fast"},
    {"id": "fireworks", "label": "Fireworks", "key": "FIREWORKS_API_KEY", "base_env": "FIREWORKS_BASE", "model_env": "FIREWORKS_MODEL",
     "base": "https://api.fireworks.ai/inference/v1", "model": "", "note": "Hosted open models"},
]
BY_ID = {p["id"]: p for p in PROVIDERS}


def public_catalog() -> List[Dict[str, str]]:
    return [{k: p[k] for k in ("id", "label", "base", "model", "note")} for p in PROVIDERS]


def mask(key: str) -> str:
    key = (key or "").strip()
    return "" if not key else ("•" * 8 + key[-4:] if len(key) > 8 else "•" * len(key))


def clean_key(key: str) -> str:
    """One key, no spaces, no quotes, no newline: what a paste usually gets wrong."""
    return (key or "").strip().strip("\"'").split(",")[0].strip()


def _explain(status: int) -> str:
    return {401: "The provider rejected this key.", 403: "The provider refused this key (wrong plan, region or suspended).",
            402: "The key works but the account has no balance.", 404: "The provider answered but this address or model was not found.",
            429: "The key works but the provider is rate-limiting it right now."}.get(status, f"The provider answered HTTP {status}.")


async def test_key(provider_id: str, key: str, base: Optional[str] = None, model: Optional[str] = None, timeout: float = 25.0) -> Dict[str, object]:
    """Ask the provider a one-word question. ok=True means the key is usable now. 402 and 429 prove the key is real, so they pass with a warning."""
    p = BY_ID.get(provider_id)
    if not p:
        return {"ok": False, "detail": "Unknown provider."}
    key = clean_key(key)
    if len(key) < 8:
        return {"ok": False, "detail": "That key looks too short."}
    base = (base or p["base"]).rstrip("/")
    if not base.startswith(("http://", "https://")):
        return {"ok": False, "detail": "The address must start with https://"}
    headers = {"Authorization": f"Bearer {key}", "Content-Type": "application/json"}
    try:
        async with httpx.AsyncClient(timeout=timeout) as c:
            r = await c.get(f"{base}/models", headers=headers)
            if r.status_code == 200:
                ids: List[str] = []
                try:
                    ids = [m.get("id", "") for m in (r.json().get("data") or [])][:8]
                except Exception:
                    pass
                return {"ok": True, "detail": "Key accepted.", "models": ids}
            if r.status_code in (401, 403):
                return {"ok": False, "detail": _explain(r.status_code)}
            m = (model or p["model"] or "").strip()
            if not m:
                return {"ok": False, "detail": _explain(r.status_code)}
            r = await c.post(f"{base}/chat/completions", headers=headers, json={"model": m, "messages": [{"role": "user", "content": "Reply OK"}], "max_tokens": 8})
            if r.status_code == 200:
                return {"ok": True, "detail": "Key accepted."}
            if r.status_code in (402, 429):
                return {"ok": True, "warn": True, "detail": _explain(r.status_code)}
            return {"ok": False, "detail": _explain(r.status_code)}
    except httpx.TimeoutException:
        return {"ok": False, "detail": "The provider did not answer in time. Check your connection and try again."}
    except httpx.HTTPError as e:
        return {"ok": False, "detail": f"Could not reach the provider ({type(e).__name__})."}
