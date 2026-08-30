"""BYOK LLM router (design: Deployment & providers).

Fallback chain built from whichever keys are present, in preference order:
Mistral → Gemini → Groq → Fireworks → NVIDIA → OpenRouter → OpenAI.
Every call is budget-checked by the caller; this module only routes.

If no provider is reachable, raises ProviderUnavailable — callers
(planner) degrade to deterministic behavior rather than hallucinating.
"""
from __future__ import annotations

import json
import os
import time

import httpx

from .kernel.budget import BudgetLedger


class ProviderUnavailable(Exception):
    pass


_ENDPOINTS = {
    "mistral": "https://api.mistral.ai/v1/chat/completions",
    "gemini": "https://generativelanguage.googleapis.com/v1beta/models/"
              "{model}:generateContent",
    "groq": "https://api.groq.com/openai/v1/chat/completions",
    "fireworks": "https://api.fireworks.ai/inference/v1/chat/completions",
    "nvidia": "https://integrate.api.nvidia.com/v1/chat/completions",
    "openrouter": "https://openrouter.ai/api/v1/chat/completions",
    "openai": "https://api.openai.com/v1/chat/completions",
}


class LLMRouter:
    def __init__(self, settings):
        self.settings = settings

    @property
    def chain(self) -> list[dict]:
        live = []
        for link in self.settings.llm_chain:
            if os.environ.get(link["key_env"]):
                live.append(link)
        return live

    async def chat(self, messages: list[dict], json_mode: bool = False,
                   max_tokens: int = 800, temperature: float = 0.2,
                   timeout_s: float | None = None) -> dict:
        """Returns {'text': str, 'provider': str, 'tokens': int}. Tries
        the chain in order; first success wins."""
        timeout = timeout_s or self.settings.llm_timeout_seconds
        errors = []
        for link in self.chain:
            try:
                started = time.time()
                text = await self._call(link, messages, json_mode,
                                        max_tokens, temperature, timeout)
                return {
                    "text": text, "provider": link["provider"],
                    "model": link["model"],
                    "latency_ms": int((time.time() - started) * 1000),
                }
            except Exception as e:  # noqa: BLE001 - provider boundary
                errors.append(f"{link['provider']}: "
                              f"{type(e).__name__} {str(e)[:120]}")
        raise ProviderUnavailable("; ".join(errors) or "no keys present")

    async def _call(self, link: dict, messages, json_mode, max_tokens,
                    temperature, timeout_s: float) -> str:
        key = os.environ[link["key_env"]]
        provider = link["provider"]
        model = link["model"]
        headers = {"Authorization": f"Bearer {key}",
                   "Content-Type": "application/json"}
        if provider == "gemini":
            url = _ENDPOINTS[provider].format(model=model)
            body = {
                "contents": [{"role": "user" if m["role"] != "assistant"
                              else "model", "parts":
                              [{"text": m["content"]}]}
                             for m in messages],
                "generationConfig": {"temperature": temperature,
                                     "maxOutputTokens": max_tokens},
            }
            if json_mode:
                body["generationConfig"]["responseMimeType"] = \
                    "application/json"
            async with httpx.AsyncClient(timeout=timeout_s) as client:
                r = await client.post(f"{url}?key={key}", json=body)
                r.raise_for_status()
                data = r.json()
                return data["candidates"][0]["content"]["parts"][0][
                    "text"]
        else:
            body = {"model": model, "messages": messages,
                    "max_tokens": max_tokens,
                    "temperature": temperature}
            if json_mode:
                rc = body.setdefault("response_format", {})
                rc["type"] = "json_object"
            async with httpx.AsyncClient(timeout=timeout_s) as client:
                r = await client.post(_ENDPOINTS[provider], json=body,
                                      headers=headers)
                r.raise_for_status()
                data = r.json()
                return data["choices"][0]["message"]["content"]
