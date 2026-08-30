"""
Multi-LLM Provider with Intelligent Fallback Chain — Prosper 4.0
==================================================================
Unified interface supporting multiple LLM providers in priority order:
  1. puter.js (primary — local execution)
  2. Groq (fast inference)
  3. Anthropic (high quality)
  4. Google (Gemini API)
  5. OpenRouter (aggregator)

Includes:
  - Automatic fallback on failure
  - Retry logic with exponential backoff
  - Request/response logging for debugging
  - Cost tracking per provider
  - Health status monitoring
"""
from __future__ import annotations

import asyncio
import json
import logging
import os
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)


# ── Data Models ───────────────────────────────────────────────────────────────

class ProviderName(str, Enum):
    FIREWORKS = "fireworks"
    PUTER = "puter"
    GROQ = "groq"
    ANTHROPIC = "anthropic"
    GOOGLE = "google"
    OPENROUTER = "openrouter"


@dataclass
class LLMRequest:
    prompt: str
    max_tokens: int = 2000
    temperature: float = 0.7
    system: Optional[str] = None
    language: str = "typescript"  # typescript or python
    run: bool = False


@dataclass
class LLMResponse:
    provider: ProviderName
    content: str
    tokens_used: int = 0
    cost_usd: float = 0.0
    latency_ms: float = 0.0
    created_at: datetime = field(default_factory=datetime.utcnow)
    retry_count: int = 0


@dataclass
class ProviderMetrics:
    provider: ProviderName
    total_requests: int = 0
    successful_requests: int = 0
    failed_requests: int = 0
    total_cost_usd: float = 0.0
    avg_latency_ms: float = 0.0
    last_error: Optional[str] = None
    last_error_at: Optional[datetime] = None
    health_status: str = "unknown"  # unknown | healthy | degraded | down
    checked_at: datetime = field(default_factory=datetime.utcnow)


# ── Provider Base Class ───────────────────────────────────────────────────────

class LLMProvider(ABC):
    """Abstract base for LLM providers."""

    def __init__(self, name: ProviderName):
        self.name = name
        self.metrics = ProviderMetrics(provider=name)
        self._configured = False

    @abstractmethod
    async def is_configured(self) -> bool:
        """Check if provider has required credentials."""
        pass

    @abstractmethod
    async def call(self, req: LLMRequest) -> str:
        """Make LLM call. Returns raw response text."""
        pass

    async def health_check(self) -> bool:
        """Verify provider is working. Return True if healthy."""
        try:
            await self.call(
                LLMRequest(prompt="respond with: OK", max_tokens=10)
            )
            self.metrics.health_status = "healthy"
            return True
        except Exception as e:
            self.metrics.health_status = "down"
            self.metrics.last_error = str(e)
            self.metrics.last_error_at = datetime.utcnow()
            return False

    def record_success(self, tokens: int = 0, cost: float = 0.0, latency_ms: float = 0.0):
        self.metrics.total_requests += 1
        self.metrics.successful_requests += 1
        self.metrics.total_cost_usd += cost
        if self.metrics.successful_requests > 1:
            old_avg = self.metrics.avg_latency_ms
            self.metrics.avg_latency_ms = (
                (old_avg * (self.metrics.successful_requests - 1) + latency_ms)
                / self.metrics.successful_requests
            )
        else:
            self.metrics.avg_latency_ms = latency_ms

    def record_failure(self, error: str):
        self.metrics.total_requests += 1
        self.metrics.failed_requests += 1
        self.metrics.last_error = error
        self.metrics.last_error_at = datetime.utcnow()


# ── Fireworks Provider (Primary, OpenAI-compatible) ─────────────────────────

class FireworksProvider(LLMProvider):
    """Fireworks AI — primary provider. OpenAI-compatible chat completions."""

    def __init__(self):
        super().__init__(ProviderName.FIREWORKS)

    async def is_configured(self) -> bool:
        return bool(os.getenv("FIREWORKS_API_KEY"))

    def _endpoint_and_model(self) -> tuple:
        base = os.getenv("FIREWORKS_BASE", "https://api.fireworks.ai/inference/v1")
        model = os.getenv("FIREWORKS_MODEL", "accounts/fireworks/models/deepseek-v4-flash-0731")
        return base, model

    async def call(self, req: LLMRequest) -> str:
        import httpx

        try:
            start = time.time()
            base, model = self._endpoint_and_model()

            payload = {
                "model": model,
                "messages": [
                    {"role": "system", "content": req.system or "You are a helpful assistant."},
                    {"role": "user", "content": req.prompt},
                ],
                "max_tokens": req.max_tokens,
                "temperature": req.temperature,
            }

            async with httpx.AsyncClient(timeout=120) as client:
                resp = await client.post(
                    f"{base}/chat/completions",
                    headers={
                        "Authorization": f"Bearer {os.getenv('FIREWORKS_API_KEY')}",
                        "Content-Type": "application/json",
                    },
                    json=payload,
                )

            if resp.status_code >= 400:
                err = resp.text[:300]
                logger.error(f"Fireworks HTTP {resp.status_code}: {err}")
                resp.raise_for_status()

            data = resp.json()
            choice = data["choices"][0]
            content = choice["message"].get("content") or ""
            if isinstance(content, list):
                content = " ".join(p["text"] for p in content if p.get("text"))
            if not content:
                # Reasoning models (e.g. deepseek-v4-flash) spend their first
                # tokens on reasoning; on tiny max_tokens the visible content
                # is empty while the reasoning block holds the answer.
                content = choice["message"].get("reasoning_content") or ""
            tokens = (data.get("usage") or {}).get("total_tokens", 0)
            latency_ms = (time.time() - start) * 1000

            cost = (tokens * 0.0000002) / 1000  # $0.20 per 1M tokens
            self.record_success(tokens=tokens, cost=cost, latency_ms=latency_ms)
            return content

        except Exception as e:
            self.record_failure(str(e))
            raise


# ── Puter.js Provider (Local Execution) ────────────────────────────────────

class PuterProvider(LLMProvider):
    """
    Puter.js — local JavaScript/browser-based LLM execution.
    Useful for development and avoiding external API calls.
    """

    def __init__(self):
        super().__init__(ProviderName.PUTER)

    async def is_configured(self) -> bool:
        # Puter.js requires env var or local server
        return bool(os.getenv("PUTER_API_URL") or os.getenv("PUTER_ENABLED"))

    async def call(self, req: LLMRequest) -> str:
        try:
            start = time.time()

            puter_url = os.getenv("PUTER_API_URL", "http://localhost:3000/api/llm/call")
            payload = {
                "prompt": req.system + "\n\n" + req.prompt if req.system else req.prompt,
                "max_tokens": req.max_tokens,
                "temperature": req.temperature,
            }

            import httpx

            async with httpx.AsyncClient(timeout=60.0) as client:
                response = await client.post(puter_url, json=payload)
                response.raise_for_status()
                data = response.json()
                content = data.get("response") or data.get("text", "")

            latency_ms = (time.time() - start) * 1000
            self.record_success(latency_ms=latency_ms)
            return content

        except Exception as e:
            self.record_failure(str(e))
            raise


# ── Groq Provider ─────────────────────────────────────────────────────────

class GroqProvider(LLMProvider):
    """Groq — fast inference API with specialized model keys."""

    def __init__(self):
        super().__init__(ProviderName.GROQ)

    async def is_configured(self) -> bool:
        return bool(os.getenv("GROQ_API_KEY"))

    def _get_client_and_model(self, task_type: str = "general"):
        """Get appropriate client and model based on task type."""
        from groq import AsyncGroq

        key_map = {
            "vision": ("GROQ_API_KEY_VISION", "GROQ_MODEL_VISION", "meta-llama/llama-4-maverick-17b-128e-instruct"),
            "speech": ("GROQ_API_KEY_SPEECH", "GROQ_MODEL_SPEECH", "whisper-large-v3-turbo"),
            "text": ("GROQ_API_KEY_TEXT", "GROQ_MODEL_TEXT", "openai/gpt-oss-120b"),
            "function": ("GROQ_API_KEY_FUNCTION", "GROQ_MODEL_FUNCTION", "openai/gpt-oss-120b"),
            "reasoning": ("GROQ_API_KEY_REASONING", "GROQ_MODEL_REASONING", "qwen/qwen3.6-27b"),
            "safety": ("GROQ_API_KEY_SAFETY", "GROQ_MODEL_SAFETY", "openai/gpt-oss-safeguard-20b"),
            "general": ("GROQ_API_KEY", "GROQ_MODEL", "openai/gpt-oss-120b"),
        }

        key_env, model_env, default_model = key_map.get(task_type, key_map["general"])
        api_key = os.getenv(key_env) or os.getenv("GROQ_API_KEY")
        model = os.getenv(model_env, default_model)

        return AsyncGroq(api_key=api_key), model

    async def is_configured(self) -> bool:
        return bool(os.getenv("GROQ_API_KEY"))

    async def call(self, req: LLMRequest) -> str:
        try:
            start = time.time()
            client, model = self._get_client_and_model("general")

            response = await client.chat.completions.create(
                model=model,
                messages=[
                    {"role": "system", "content": req.system or "You are a helpful assistant."},
                    {"role": "user", "content": req.prompt},
                ],
                max_tokens=req.max_tokens,
                temperature=req.temperature,
            )

            content = response.choices[0].message.content
            tokens = response.usage.total_tokens if response.usage else 0
            latency_ms = (time.time() - start) * 1000

            # Groq pricing (approximate)
            cost = (tokens * 0.00005) / 1000  # $0.05 per 1M tokens

            self.record_success(tokens=tokens, cost=cost, latency_ms=latency_ms)
            return content

        except Exception as e:
            self.record_failure(str(e))
            raise

    async def call_vision(self, req: LLMRequest) -> str:
        """Call Groq vision model for L4 verification."""
        try:
            start = time.time()
            client, model = self._get_client_and_model("vision")

            # Vision requires image input - for L4 we'll use text-based assessment
            # In full implementation, this would accept image URLs
            response = await client.chat.completions.create(
                model=model,
                messages=[
                    {"role": "system", "content": req.system or "You are a vision analysis assistant."},
                    {"role": "user", "content": req.prompt},
                ],
                max_tokens=req.max_tokens,
                temperature=req.temperature,
            )

            content = response.choices[0].message.content
            tokens = response.usage.total_tokens if response.usage else 0
            latency_ms = (time.time() - start) * 1000

            cost = (tokens * 0.00005) / 1000
            self.record_success(tokens=tokens, cost=cost, latency_ms=latency_ms)
            return content

        except Exception as e:
            self.record_failure(str(e))
            raise


# ── Anthropic Provider ────────────────────────────────────────────────────────

class AnthropicProvider(LLMProvider):
    """Anthropic Claude API."""

    def __init__(self):
        super().__init__(ProviderName.ANTHROPIC)

    async def is_configured(self) -> bool:
        return bool(os.getenv("ANTHROPIC_API_KEY"))

    async def call(self, req: LLMRequest) -> str:
        try:
            start = time.time()
            import anthropic

            client = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))

            response = client.messages.create(
                model="claude-opus-4-6",
                max_tokens=req.max_tokens,
                system=req.system or "You are a helpful assistant.",
                messages=[{"role": "user", "content": req.prompt}],
            )

            content = response.content[0].text
            tokens = response.usage.input_tokens + response.usage.output_tokens
            latency_ms = (time.time() - start) * 1000

            # Anthropic pricing
            cost = (response.usage.input_tokens * 0.003 + response.usage.output_tokens * 0.015) / 1000

            self.record_success(tokens=tokens, cost=cost, latency_ms=latency_ms)
            return content

        except Exception as e:
            self.record_failure(str(e))
            raise


# ── Google Provider ───────────────────────────────────────────────────────────

class GoogleProvider(LLMProvider):
    """Google Gemini API."""

    def __init__(self):
        super().__init__(ProviderName.GOOGLE)

    async def is_configured(self) -> bool:
        return bool(os.getenv("GOOGLE_API_KEY"))

    async def call(self, req: LLMRequest) -> str:
        try:
            start = time.time()
            import google.generativeai as genai

            genai.configure(api_key=os.getenv("GOOGLE_API_KEY"))
            model = genai.GenerativeModel("gemini-pro")

            prompt_text = f"{req.system}\n\n{req.prompt}" if req.system else req.prompt
            response = await asyncio.to_thread(
                model.generate_content,
                prompt_text,
                generation_config=genai.types.GenerationConfig(
                    max_output_tokens=req.max_tokens,
                    temperature=req.temperature,
                ),
            )

            content = response.text
            tokens = (
                response.usage_metadata.prompt_token_count
                + response.usage_metadata.candidates_token_count
            )
            latency_ms = (time.time() - start) * 1000

            # Google pricing
            cost = tokens * 0.0000025  # $0.0025 per 1M tokens

            self.record_success(tokens=tokens, cost=cost, latency_ms=latency_ms)
            return content

        except Exception as e:
            self.record_failure(str(e))
            raise


# ── OpenRouter Provider ───────────────────────────────────────────────────────

class OpenRouterProvider(LLMProvider):
    """OpenRouter — LLM aggregator platform."""

    def __init__(self):
        super().__init__(ProviderName.OPENROUTER)

    async def is_configured(self) -> bool:
        return bool(os.getenv("OPENROUTER_API_KEY"))

    async def call(self, req: LLMRequest) -> str:
        try:
            start = time.time()
            import httpx

            headers = {
                "Authorization": f"Bearer {os.getenv('OPENROUTER_API_KEY')}",
                "Content-Type": "application/json",
                "HTTP-Referer": "https://prosper.local",
            }

            payload = {
                "model": "openrouter/auto",  # Auto-selects best model
                "messages": [
                    {"role": "system", "content": req.system or "You are a helpful assistant."},
                    {"role": "user", "content": req.prompt},
                ],
                "max_tokens": req.max_tokens,
                "temperature": req.temperature,
            }

            async with httpx.AsyncClient(timeout=60.0) as client:
                response = await client.post(
                    "https://openrouter.ai/api/v1/chat/completions",
                    headers=headers,
                    json=payload,
                )
                response.raise_for_status()
                data = response.json()

            content = data["choices"][0]["message"]["content"]
            tokens = data["usage"]["total_tokens"]
            latency_ms = (time.time() - start) * 1000
            cost = data["usage"].get("cost", 0.0)

            self.record_success(tokens=tokens, cost=cost, latency_ms=latency_ms)
            return content

        except Exception as e:
            self.record_failure(str(e))
            raise


# ── LLM Provider Chain (Intelligent Fallback) ──────────────────────────────────

class LLMProviderChain:
    """
    Manages multiple LLM providers with intelligent fallback.
    Priority order:
      1. Fireworks
      2. Puter.js
      3. Groq
      4. Anthropic
      5. Google
      6. OpenRouter
    """

    PRIORITY_ORDER = [
        ProviderName.FIREWORKS,
        ProviderName.PUTER,
        ProviderName.GROQ,
        ProviderName.ANTHROPIC,
        ProviderName.GOOGLE,
        ProviderName.OPENROUTER,
    ]

    def __init__(self):
        self.providers: Dict[ProviderName, LLMProvider] = {
            ProviderName.FIREWORKS: FireworksProvider(),
            ProviderName.PUTER: PuterProvider(),
            ProviderName.GROQ: GroqProvider(),
            ProviderName.ANTHROPIC: AnthropicProvider(),
            ProviderName.GOOGLE: GoogleProvider(),
            ProviderName.OPENROUTER: OpenRouterProvider(),
        }
        self._available_cache: Dict[ProviderName, bool] = {}
        self._cache_expires = time.time()

    async def call(
        self, req: LLMRequest, max_retries: int = 3
    ) -> LLMResponse:
        """
        Make LLM call with intelligent fallback chain.
        Tries providers in priority order until one succeeds.
        """
        available = await self._get_available_providers()

        if not available:
            raise RuntimeError(
                "No LLM providers configured. Set one of: "
                "FIREWORKS_API_KEY, PUTER_API_URL, GROQ_API_KEY, ANTHROPIC_API_KEY, GOOGLE_API_KEY, OPENROUTER_API_KEY"
            )

        last_error = None

        for provider_name in self.PRIORITY_ORDER:
            if provider_name not in available:
                logger.debug(f"Skipping {provider_name} — not configured")
                continue

            provider = self.providers[provider_name]
            retry_count = 0

            for attempt in range(max_retries):
                try:
                    logger.info(f"Calling {provider_name} (attempt {attempt + 1}/{max_retries})")
                    start = time.time()
                    content = await provider.call(req)
                    latency_ms = (time.time() - start) * 1000

                    logger.info(
                        f"✓ {provider_name} succeeded in {latency_ms:.0f}ms "
                        f"({provider.metrics.total_requests} total requests)"
                    )

                    return LLMResponse(
                        provider=provider_name,
                        content=content,
                        tokens_used=0,
                        latency_ms=latency_ms,
                        retry_count=retry_count,
                    )

                except Exception as e:
                    retry_count += 1
                    last_error = str(e)
                    logger.warning(
                        f"✗ {provider_name} failed (attempt {attempt + 1}): {e}"
                    )

                    if attempt < max_retries - 1:
                        # Exponential backoff: 1s, 2s, 4s
                        wait_time = 2 ** attempt
                        logger.info(f"Retrying in {wait_time}s...")
                        await asyncio.sleep(wait_time)

            logger.error(f"✗ {provider_name} exhausted retries, trying next provider")

        raise RuntimeError(
            f"All LLM providers failed. Last error: {last_error}\n"
            f"Available: {available}"
        )

    async def _get_available_providers(self) -> List[ProviderName]:
        """Get list of configured providers (cached for 5 minutes)."""
        now = time.time()
        if now < self._cache_expires:
            return [p for p, avail in self._available_cache.items() if avail]

        available = []
        for name, provider in self.providers.items():
            try:
                if await provider.is_configured():
                    available.append(name)
            except Exception as e:
                logger.debug(f"Provider {name} check failed: {e}")

        self._available_cache = {name: name in available for name in self.providers}
        self._cache_expires = now + 300  # 5 minute cache
        return available

    async def health_check_all(self) -> Dict[ProviderName, ProviderMetrics]:
        """Check health of all providers."""
        results = {}
        for name, provider in self.providers.items():
            await provider.health_check()
            results[name] = provider.metrics
        return results

    def get_metrics(self) -> Dict[ProviderName, ProviderMetrics]:
        """Get metrics for all providers."""
        return {name: provider.metrics for name, provider in self.providers.items()}


# ── Global Instance ───────────────────────────────────────────────────────────

_global_chain: Optional[LLMProviderChain] = None


async def get_llm_chain() -> LLMProviderChain:
    """Get or create the global LLM provider chain."""
    global _global_chain
    if _global_chain is None:
        _global_chain = LLMProviderChain()
    return _global_chain


async def llm_call(
    prompt: str,
    max_tokens: int = 2000,
    temperature: float = 0.7,
    system: Optional[str] = None,
    language: str = "typescript",
) -> str:
    """
    High-level convenience function for LLM calls.
    Automatically tries providers in priority order.
    """
    chain = await get_llm_chain()
    req = LLMRequest(
        prompt=prompt,
        max_tokens=max_tokens,
        temperature=temperature,
        system=system,
        language=language,
    )
    response = await chain.call(req)
    return response.content
