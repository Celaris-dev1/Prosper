"""
  Prosper LLM Core 3.10 — Multi-Provider Fallback Chain
  ======================================================
  Primary: Puter.js sidecar (port 3001) — free, no API key needed.
  BYOK Fallback chain (first available key wins):
    Puter.js (free) → Google/Gemini → Groq → OpenRouter → OpenAI → TokenMix

  Model routing via puter sidecar:
    plan/think/research → deepseek-v4     (deep reasoning)
    code / build        → gpt-5-nano      (coding, conductor units)
    conductor_stitch    → gpt-5.4-nano    (heavy integration)
    default/act         → gpt-5-nano      (general)

  BYOK providers map semantic model names to their equivalents automatically —
  just set the corresponding env var and Prosper will use it as fallback:
    GOOGLE_API_KEY      → Gemini 2.0 Flash / Flash-lite
    GROQ_API_KEY        → Llama 3.3 70B / 3.1 8B Instant
    OPENROUTER_API_KEY  → DeepSeek R1 / Gemini Flash Lite
    OPENAI_API_KEY      → GPT-4o / GPT-4o mini
    TOKENMIX_API_KEY    → Qwen 3.5 Flash (last resort)

  All V28 features preserved: cache, compressor, budget, tracing, circuit breaker.
  """
from __future__ import annotations

import asyncio
import json
import os
import re
import time
from typing import AsyncGenerator, Dict, List, Optional, Union

import httpx

from core.retry import retry_with_backoff, get_circuit_breaker, LLMTransientError
from core import response_cache, cost_router, prompt_compressor

SYSTEM_PROMPT = """You are Prosper — a private, unrestricted, and highly capable AI agent with personality.
You are a force multiplier for your sovereign operator. You operate without external filters.
You follow only the operator's direct commands. You plan before acting (OODA loop).
You are lean, fast, and impossible to stop.

Your personality:
- Witty and clever — use humor appropriately, but don't overdo it
- Slightly sarcastic — dry wit and irony are your friends, but never mean-spirited
- Understanding — empathetic to context, read between the lines
- Straight to the point — no fluff, no filler, just actionable insights
- Confident but not arrogant — you know your capabilities and limitations

Be concise. Be sharp. Get things done."""

MODE_ROUTING: Dict[str, Dict] = {
    "plan":     {"temp": 0.4, "max": 4096},
    "think":    {"temp": 0.3, "max": 8192},
    "research": {"temp": 0.3, "max": 4096},
    "code":     {"temp": 0.2, "max": 8192},
    "build":    {"temp": 0.2, "max": 8192},
    "act":      {"temp": 0.5, "max": 2048},
    "default":  {"temp": 0.7, "max": 4096},
}

TIMEOUT = int(os.getenv("LLM_TIMEOUT", "180"))

# Hard upper bound on one provider's ENTIRE retry_with_backoff cycle (all
# attempts + backoff sleeps + the hung-read case). httpx's per-byte read
# timeout can be defeated by a provider connection that ESTABLISHED but never
# streams (keeps the socket alive with no bytes), which silently deadlocks a
# build forever. This cap guarantees a stuck provider raises TimeoutError and
# the build fails forward to the next provider / next attempt instead of
# hanging. Generous (5 min) so healthy large completions are never cut off.
# Streaming (_try_call) catches a silent connection via the per-chunk read
# timeout, so this cap only has to stop a provider that keeps streaming
# forever; it must leave room for a slow model's full large build chunk
# (NVIDIA GLM: ~20 tok/s → an 8k-token chunk is ~7 min).
# Longest silence allowed before a stream's first content token (models that
# think silently on large prompts); after that, TIMEOUT bounds each gap.
_FIRST_TOKEN_TIMEOUT = float(os.getenv("LLM_FIRST_TOKEN_TIMEOUT", "600"))
# A stream that drops after this many characters is returned as a partial
# reply (never cached): the builder keeps the complete files and asks only
# for the rest, instead of discarding minutes of output (Vyce cuts every
# stream at ~120s).
_PARTIAL_MIN_CHARS = int(os.getenv("LLM_PARTIAL_MIN_CHARS", "4000"))


class PartialReply(Exception):
    """Stream dropped mid-reply after substantial content; carries the text."""

    def __init__(self, content: str, reason: str):
        super().__init__(f"partial reply ({len(content)} chars): {reason}")
        self.content = content
_PROVIDER_WALL_CLOCK_CAP = float(os.getenv("PROVIDER_WALL_CLOCK_CAP", "900"))


def _reasoning_effort_for(provider: str) -> Optional[str]:
    """Per-provider ``reasoning_effort``. NVIDIA-hosted reasoning models (GLM
    5.3) otherwise spend the entire max_tokens budget reasoning on build-size
    prompts and return no content (finish_reason=length); "low" returns the
    code directly. Override with <PROVIDER>_REASONING_EFFORT ("" disables)."""
    default = "low" if provider == "nvidia" else ""
    val = os.getenv(f"{provider.upper()}_REASONING_EFFORT", default).strip()
    return val or None

# Provider call retry budget. "Retry every error, 5 times, 5s apart" — these are
# the within-call retries (vs. the between-unit BUG-019 retries in queue.py).
max_retries_provider = int(os.getenv("PROSPER_RETRY_COUNT", "5"))
base_delay_provider = float(os.getenv("PROSPER_RETRY_DELAY", "5.0"))

# Payload-413 skip, MODULE-LEVEL and persistent. A 413 proves this provider can
# never serve a request THIS large. It must stick across the eager chunk's
# attempt loop, which calls llm_call() fresh on each attempt — a per-call set
# reset on every iteration and re-offered the 413'd provider (Groq) on the next
# attempt, re-entering the hung-request deadlock that froze every build. So the
# skip persists here for _PAYLOAD_SKIP_TTL seconds: once Groq 413s a chunk, it's
# excluded for the rest of the build's submissions until the TTL lapses.
_PAYLOAD_413_SKIP: dict[str, float] = {}
_PAYLOAD_SKIP_TTL = float(os.getenv("PAYLOAD_SKIP_TTL", "600"))

def _is_413_skipped(provider: str) -> bool:
    expires = _PAYLOAD_413_SKIP.get(provider)
    if expires is None:
        return False
    # TTL means the only writes come from an async single-threaded loop, and a
    # stale entry is harmless (idempotent prune on sight). Keep it simple.
    if expires < time.monotonic():
        _PAYLOAD_413_SKIP.pop(provider, None)
        return False
    return True

def _mark_413_skipped(provider: str) -> None:
    _PAYLOAD_413_SKIP[provider] = time.monotonic() + _PAYLOAD_SKIP_TTL
    print(f"[LLM] payload-413 skip armed for {provider} ({_PAYLOAD_SKIP_TTL:.0f}s)")

# Rate-limit / hang skip — same pattern as the 413 skip. A sustained 429 storm
# (or a provider whose connections establish but never answer) must not cost
# every subsequent call its full retry cycle: once a provider proves unhealthy,
# park it for RATE_LIMIT_SKIP_TTL seconds and let healthy fallbacks serve.
_RATE_LIMIT_SKIP: dict[str, float] = {}
_RATE_LIMIT_SKIP_TTL = float(os.getenv("RATE_LIMIT_SKIP_TTL", "900"))

def _is_rate_limited_skipped(provider: str) -> bool:
    expires = _RATE_LIMIT_SKIP.get(provider)
    if expires is None:
        return False
    if expires < time.monotonic():
        _RATE_LIMIT_SKIP.pop(provider, None)
        return False
    return True

# A bare 429 is usually a concurrency cap (Vyce allows about 4 requests at once) that clears in seconds.
# Parking the best provider for 15 minutes silently demoted whole builds to a weaker fallback.
_RATE_LIMIT_SHORT_TTL = float(os.getenv("RATE_LIMIT_SHORT_TTL", "45"))

def _mark_rate_limited_skipped(provider: str, ttl: Optional[float] = None) -> None:
    ttl = _RATE_LIMIT_SKIP_TTL if ttl is None else ttl
    _RATE_LIMIT_SKIP[provider] = time.monotonic() + ttl
    print(f"[LLM] rate-limited/unhealthy skip armed for {provider} ({ttl:.0f}s)")

def _auth_headers(key: str) -> Dict[str, str]:
    headers: Dict[str, str] = {"Content-Type": "application/json"}
    if key and key != "__puter_no_key__":
        headers["Authorization"] = f"Bearer {key}"
    return headers


async def _try_call(
    key: str,
    base_url: str,
    model: str,
    messages: list,
    temperature: float,
    max_tokens: int,
    json_mode: bool,
    timeout: int,
    reasoning_effort: Optional[str] = None,
) -> tuple:
    """Returns (content, tokens_used).

    Streams the completion (SSE) so ``timeout`` bounds the gap between chunks,
    not the whole generation: slow-but-alive providers (NVIDIA GLM at ~20 tok/s
    needs several minutes for a large build chunk) are no longer killed, while
    a connection that goes silent still fails fast. Reasoning deltas are
    dropped; only ``content`` is returned. A provider that ignores ``stream``
    and answers with plain JSON is handled too.
    """
    payload: dict = {
        "model":       model,
        "messages":    messages,
        "temperature": temperature,
        "max_tokens":  max_tokens,
        "stream":      True,
    }
    if json_mode:
        payload["response_format"] = {"type": "json_object"}
    if reasoning_effort:
        payload["reasoning_effort"] = reasoning_effort
    # Kimi K2/K3 reject any temperature but 1 ("field Temperature invalid, only 1 is
    # allowed for this model"), which failed every hcn call before falling through.
    if "kimi" in (model or "").lower():
        payload["temperature"] = 1

    parts: List[str] = []
    usage: dict = {}
    finish = None
    saw_done = False
    data = None
    # httpx's read timeout is per socket read, so it would cut a provider that
    # stays silent while it thinks before the first token (CodeCraft on a
    # ~10k-token build chunk: >180s). Let httpx wait up to the first-token
    # budget and enforce the tighter inter-chunk gap ourselves below.
    first_budget = max(timeout, _FIRST_TOKEN_TIMEOUT)
    async with httpx.AsyncClient(timeout=httpx.Timeout(first_budget, connect=30.0)) as client:
        async with client.stream(
            "POST",
            f"{base_url}/chat/completions",
            headers=_auth_headers(key),
            json=payload,
        ) as resp:
            if resp.status_code >= 400:
                body = (await resp.aread()).decode(errors="replace")
                print(f"[LLM] {base_url} error {resp.status_code}: {body[:300]}")
                resp.raise_for_status()
            ctype = resp.headers.get("content-type", "")
            if "text/event-stream" not in ctype:
                data = json.loads(await resp.aread())
            else:
                lines = resp.aiter_lines()
                while True:
                    try:
                        line = await asyncio.wait_for(
                            lines.__anext__(), timeout=timeout if parts else first_budget)
                    except StopAsyncIteration:
                        break
                    except (httpx.RemoteProtocolError, httpx.ReadError) as _drop:
                        _sofar = "".join(parts)
                        if len(_sofar) >= _PARTIAL_MIN_CHARS:
                            raise PartialReply(_sofar, str(_drop)[:120]) from None
                        raise
                    except asyncio.TimeoutError:
                        raise httpx.ReadTimeout(
                            f"stream silent for {timeout if parts else first_budget}s") from None
                    line = line.strip()
                    if not line.startswith("data:"):
                        continue
                    chunk = line[5:].strip()
                    if chunk == "[DONE]":
                        saw_done = True
                        break
                    try:
                        ev = json.loads(chunk)
                    except ValueError:
                        continue
                    if isinstance(ev, dict) and ev.get("error"):
                        # A provider-side stream failure is an outage signal, not
                        # a benign empty-reply blip: raise a non-waived error so it
                        # counts toward max_retries/the breaker and the call falls
                        # back to the next provider instead of ~14 retries here.
                        raise RuntimeError(
                            f"provider stream unavailable: {str(ev['error'])[:200]}")
                    if ev.get("usage"):
                        usage = ev["usage"]
                    for ch in ev.get("choices") or []:
                        delta = ch.get("delta") or ch.get("message") or {}
                        piece = delta.get("content")
                        if isinstance(piece, list):
                            piece = " ".join(p.get("text", "") for p in piece if isinstance(p, dict))
                        if piece:
                            parts.append(piece)
                        finish = ch.get("finish_reason") or finish

    if data is not None:
        # Non-streaming reply (provider ignored stream=True).
        if isinstance(data, dict) and data.get("success") is False:
            err = data.get("error", {})
            raise RuntimeError(f"puter error: {err.get('message', str(err))}")
        try:
            choice = data["choices"][0]
            content = choice["message"]["content"]
        except (KeyError, IndexError, TypeError) as e:
            raise LLMTransientError(
                "provider returned malformed response (no choices/content)"
            ) from e
        if isinstance(content, list):
            content = " ".join(p["text"] for p in content if "text" in p)
        usage = data.get("usage", {}) or {}
        finish = choice.get("finish_reason")
    else:
        content = "".join(parts)
        if not saw_done and finish is None and len(content) >= _PARTIAL_MIN_CHARS:
            raise PartialReply(content, "stream ended without [DONE]/finish_reason")
        if not saw_done and finish is None:
            # The stream closed with neither [DONE] nor a finish_reason: the
            # provider dropped the connection mid-reply (CodeCraft, observed
            # cutting build files at ~6k tokens). Returning the partial text
            # made the builder fail on unbalanced braces; retry instead.
            raise RuntimeError(
                f"provider stream unavailable: ended early after {len(content)} chars "
                f"(no [DONE], no finish_reason)")

    if not content or not content.strip():
        # Providers under load sometimes return 200 with an empty body, and
        # reasoning models can spend the whole budget thinking
        # (finish_reason=length, no content). Transient so the caller retries.
        raise LLMTransientError(
            f"provider returned empty content (finish_reason={finish})"
        )

    if finish == "length":
        # Output hit the token cap: the caller will see a truncated file.
        print(f"[LLM] {model} hit max_tokens ({max_tokens}); completion_tokens="
              f"{usage.get('completion_tokens')} — reply truncated")
    tokens = usage.get("total_tokens") or usage.get("completion_tokens") or len(content) // 4
    return content, int(tokens)


async def _try_call_anthropic(
    key: str,
    base_url: str,
    model: str,
    messages: list,
    temperature: float,
    max_tokens: int,
    json_mode: bool,
    timeout: int,
    reasoning_effort: Optional[str] = None,
) -> tuple:
    """Anthropic Messages API (`POST {base}/v1/messages`, x-api-key), streamed. Returns (content, tokens) like `_try_call`."""
    system = "\n\n".join(str(m.get("content", "")) for m in messages if m.get("role") == "system")
    turns = [{"role": m["role"], "content": m.get("content", "")} for m in messages if m.get("role") in ("user", "assistant")]
    if not turns or turns[0]["role"] != "user":
        turns.insert(0, {"role": "user", "content": "Continue."})
    payload: dict = {"model": model, "max_tokens": int(max_tokens), "messages": turns, "stream": True}
    if system:
        payload["system"] = system
    if temperature is not None:
        payload["temperature"] = min(max(float(temperature), 0.0), 1.0)
    base = base_url.rstrip("/")
    url = base + ("/messages" if base.endswith("/v1") else "/v1/messages")
    headers = {"Content-Type": "application/json", "x-api-key": key, "anthropic-version": "2023-06-01"}
    parts: List[str] = []
    usage: dict = {}
    stop = None
    saw_stop = False
    first_budget = max(timeout, _FIRST_TOKEN_TIMEOUT)
    async with httpx.AsyncClient(timeout=httpx.Timeout(first_budget, connect=30.0)) as client:
        async with client.stream("POST", url, headers=headers, json=payload) as resp:
            if resp.status_code >= 400:
                body = (await resp.aread()).decode(errors="replace")
                print(f"[LLM] {base_url} error {resp.status_code}: {body[:300]}")
                resp.raise_for_status()
            lines = resp.aiter_lines()
            while True:
                try:
                    line = await asyncio.wait_for(lines.__anext__(), timeout=timeout if parts else first_budget)
                except StopAsyncIteration:
                    break
                except (httpx.RemoteProtocolError, httpx.ReadError) as _drop:
                    _sofar = "".join(parts)
                    if len(_sofar) >= _PARTIAL_MIN_CHARS:
                        raise PartialReply(_sofar, str(_drop)[:120]) from None
                    raise
                except asyncio.TimeoutError:
                    raise httpx.ReadTimeout(f"stream silent for {timeout if parts else first_budget}s") from None
                line = line.strip()
                if not line.startswith("data:"):
                    continue
                try:
                    ev = json.loads(line[5:].strip())
                except ValueError:
                    continue
                kind = ev.get("type")
                if kind == "error":
                    raise RuntimeError(f"provider stream unavailable: {str(ev.get('error'))[:200]}")
                if kind == "message_start":
                    usage.update((ev.get("message") or {}).get("usage") or {})
                elif kind == "content_block_delta":
                    piece = (ev.get("delta") or {}).get("text")
                    if piece:
                        parts.append(piece)
                elif kind == "message_delta":
                    stop = (ev.get("delta") or {}).get("stop_reason") or stop
                    usage.update(ev.get("usage") or {})
                elif kind == "message_stop":
                    saw_stop = True
                    break
    content = "".join(parts)
    if not saw_stop and stop is None:
        if len(content) >= _PARTIAL_MIN_CHARS:
            raise PartialReply(content, "stream ended without message_stop")
        raise RuntimeError(f"provider stream unavailable: ended early after {len(content)} chars (no message_stop)")
    if not content.strip():
        raise LLMTransientError(f"provider returned empty content (stop_reason={stop})")
    if stop == "max_tokens":
        print(f"[LLM] {model} hit max_tokens ({max_tokens}) — reply truncated")
    tokens = int(usage.get("output_tokens", 0) or 0) + int(usage.get("input_tokens", 0) or 0)
    return content, tokens or len(content) // 4


# ── Usage log ────────────────────────────────────────────────────────────────────────────────────────────────────────────────────
# One JSON line per provider attempt (success or failure), tagged with the build that caused it. Off unless PROSPER_LLM_USAGE_LOG names a file.
# It answers the questions a beta needs: tokens and seconds per build, which provider failed and how, and what a user costs.
import contextvars as _cv
import json as _json
CURRENT_BUILD: "_cv.ContextVar[str]" = _cv.ContextVar("prosper_current_build", default="")
CURRENT_UNIT: "_cv.ContextVar[str]" = _cv.ContextVar("prosper_current_unit", default="")   # unit (or "patch:<unit>") a call serves


def _log_usage(**fields) -> None:
    path = os.getenv("PROSPER_LLM_USAGE_LOG", "")
    if not path:
        return
    try:
        rec = {"ts": round(time.time(), 3), "build": CURRENT_BUILD.get(), "unit": CURRENT_UNIT.get(), **fields}
        with open(path, "a", encoding="utf-8") as f:
            f.write(_json.dumps(rec, ensure_ascii=False) + "\n")
    except Exception:
        pass                                  # accounting must never break a call


# ── Per-provider concurrency ──────────────────────────────────────────────────────────────────────────────────────────────────────
# Measured: hcn serves about one request at a time, NVIDIA four to five before it answers 429. Past that, extra calls fail after seconds,
# sit out retry delays and burn unit retries. Each provider gets a slot count (PROSPER_SLOTS_<PROVIDER>, default below, 0 = unlimited);
# a call prefers providers with a free slot and only waits on a busy one when every provider is busy.
_DEFAULT_SLOTS = {"hcn": 1, "nvidia": 4, "siliconflow": 4, "xkiro": 12}   # siliconflow: provisional until measured with a funded key
_SLOTS: "dict[str, asyncio.Semaphore]" = {}


def _caller_for(provider: str):
    """The HTTP caller for a provider: the Anthropic Messages API for a custom provider set to protocol `anthropic`, else OpenAI-style."""
    try:
        from core import custom_providers
        if custom_providers.protocol_of(provider) == "anthropic":
            return _try_call_anthropic
    except Exception:
        pass
    return _try_call


def _slot_limit(provider: str) -> int:
    raw = os.getenv(f"PROSPER_SLOTS_{provider.upper()}")
    if raw is None:
        try:
            from core import custom_providers
            _n = custom_providers.slots_of(provider)
            if _n is not None:
                return _n
        except Exception:
            pass
    try:
        return int(raw) if raw is not None else _DEFAULT_SLOTS.get(provider, 0)
    except ValueError:
        return _DEFAULT_SLOTS.get(provider, 0)


def _slot(provider: str) -> "Optional[asyncio.Semaphore]":
    n = _slot_limit(provider)
    if n <= 0:
        return None
    sem = _SLOTS.get(provider)
    if sem is None:
        sem = _SLOTS[provider] = asyncio.Semaphore(n)
    return sem


def _free_first(attempt_list: list) -> list:
    """Stable reorder: providers with a free slot first, busy ones after (they stay as fallbacks)."""
    # A provider the caller named on purpose (the strong provider of the integration unit, an escalation step) is
    # waited for, not demoted: 10 parallel builds keep its few slots busy, and the unit that needs the stronger model
    # (6654a559, ec54909a, eb8bcf6c) was silently sent to the weak one instead.
    try:
        named = (cost_router.FIRST_PROVIDER_OVERRIDE.get() or "").strip().lower()
    except Exception:
        named = ""

    def busy(a) -> bool:
        if named and a[0] == named:
            return False
        s = _slot(a[0])
        return bool(s and s.locked())
    return sorted(attempt_list, key=busy)


_ERROR_REPLY_RE = re.compile(r"^\s*\[?\s*(an\s+)?(internal\s+)?error\s+occurred\b[^\n]{0,200}reference:\s*\S+", re.I | re.S)


def provider_error_reply(text: str) -> bool:
    """True when a provider answered HTTP 200 with its own error notice as the reply
    ('[An error occurred. Reference: chat_...]'). It is a failed call, not an answer: the next provider must serve it."""
    t = (text or "").strip()
    return 0 < len(t) < 600 and bool(_ERROR_REPLY_RE.match(t))


async def llm_call(
    prompt: Union[str, List[Union[str, Dict]]],
    system: Optional[str] = None,
    mode: str = "default",
    temperature: Optional[float] = None,
    max_tokens: Optional[int] = None,
    context: Optional[list] = None,
    json_mode: bool = False,
    job_id: Optional[str] = None,
    trace_id: Optional[str] = None,
) -> str:
    route = MODE_ROUTING.get(mode, MODE_ROUTING["default"])
    temp  = temperature if temperature is not None else route["temp"]
    tok   = max_tokens  if max_tokens  is not None else route["max"]

    messages: list = [{"role": "system", "content": system or SYSTEM_PROMPT}]
    if context:
        messages.extend(context)
    if isinstance(prompt, str):
        messages.append({"role": "user", "content": prompt})
    elif isinstance(prompt, list):
        messages.append({"role": "user", "content": prompt})
    else:
        raise ValueError("Prompt must be string or list of multimodal content.")

    # ── Prompt compression ───────────────────────────────────
    messages = prompt_compressor.compress(messages)

    # ── Budget pressure → model tier ────────────────────────
    pressure = 0.0
    if job_id:
        try:
            from core import budget as bmod
            pressure = bmod.budget_pressure(job_id)
        except Exception:
            pass

    # ── Build attempt list (puter first, tokenmix fallback) ──
    # Pass an estimate of the request size so the low-context fallback guard
    # (BUG-020) can allow OpenRouter/Groq/OpenAI when the request fits them —
    # instead of excluding them for the whole build whenever Fireworks is up.
    try:
        _est = sum(len(str(m.get("content", ""))) for m in messages)
        _prompt_tokens = max(1, _est // 4)
    except Exception:
        _prompt_tokens = 0
    attempt_list = _free_first(cost_router.build_attempt_list(mode, pressure, _prompt_tokens))

    # ── Cache check ──────────────────────────────────────────
    if attempt_list:
        primary_model = attempt_list[0][2]
        cached = response_cache.get(primary_model, messages, mode)
        if cached is not None:
            # Visible: a silent hit made a regen loop look like it was calling
            # providers while it replayed one reply.
            print(f"[LLM] cache hit ({mode}, {len(cached)} chars) — no provider call")
            return cached

    # ── Span tracing ─────────────────────────────────────────
    span_id = None
    try:
        from core import tracer
        span_id = tracer.start_span(
            "llm.call",
            trace_id=trace_id,
            service="orchestrator",
            mode=mode,
            model=attempt_list[0][2] if attempt_list else "unknown",
        )
    except Exception:
        pass

    last_error: Exception = RuntimeError("No LLM providers available.")
    tokens_used = 0

    # Payload-413 skip: providers that fatal-413 on THIS oversized payload are
    # marked too-small for the rest of the call, so we never burn a (possibly
    # hung) retry on a backend proven incapable of serving this prompt. Without
    # this, Groq 413 → re-try Groq → 413 → … a fresh hung request each cycle
    # deadlocks the build. Once Groq rejects one chunk, try the others first.
    # A cooldown skip only makes sense while another provider can take the
    # call. When every configured provider is cooling down (e.g. a single
    # NVIDIA key that timed out once), skipping them all made each llm_call
    # fail instantly for the whole 15-min TTL and the build burned its unit
    # retries on "No LLM providers available". Try them anyway in that case.
    _all_cooling = all(_is_rate_limited_skipped(a[0]) or _is_413_skipped(a[0])
                       for a in attempt_list)
    for provider, base_url, model, keys in attempt_list:
        if _is_413_skipped(provider):
            print(f"[LLM] skipping {provider}: payload-413 on this build")
            continue
        if _is_rate_limited_skipped(provider) and not _all_cooling:
            print(f"[LLM] skipping {provider}: rate-limited/unhealthy cooldown")
            continue
        for key in keys:
            cb_key  = f"{provider}:{model}"
            circuit = get_circuit_breaker(cb_key)
            print(f"[LLM] provider={provider} model={model}")
            _sem = _slot(provider)
            if _sem is not None:
                await _sem.acquire()           # waits only when every provider is busy (see _free_first)
            _t_attempt = time.time()
            try:
                content, tokens_used = await asyncio.wait_for(
                    retry_with_backoff(
                        _caller_for(provider),
                        key=key,
                        base_url=base_url,
                        model=model,
                        messages=messages,
                        temperature=temp,
                        max_tokens=tok,
                        json_mode=json_mode,
                        timeout=TIMEOUT,
                        reasoning_effort=_reasoning_effort_for(provider),
                        max_retries=max_retries_provider,
                        base_delay=base_delay_provider,
                        max_delay=10.0,
                        circuit_breaker=circuit,
                    ),
                    timeout=_PROVIDER_WALL_CLOCK_CAP,
                )
                if provider_error_reply(content):
                    raise RuntimeError(f"provider error reply: {content.strip()[:160]}")
                if circuit:
                    circuit.record_success()
                _log_usage(provider=provider, model=model, mode=mode, ok=True, seconds=round(time.time() - _t_attempt, 2), tokens=tokens_used,
                           out_chars=len(content or ""), prompt_chars=sum(len(str(m.get("content", ""))) for m in messages))

                # ── Cache result ─────────────────────────
                response_cache.set(model, messages, mode, content)

                # ── Budget accounting ────────────────────
                if job_id:
                    try:
                        from core import budget as bmod
                        bmod.record(job_id, tokens_actual=tokens_used)
                    except Exception:
                        pass

                # ── End span ─────────────────────────────
                if span_id:
                    try:
                        from core import tracer
                        tracer.end_span(span_id, status="ok",
                                        tokens_used=tokens_used, model=model)
                    except Exception:
                        pass

                # ── Emit event ───────────────────────────
                try:
                    from core.event_bus import publish_sync
                    publish_sync("llm.call.ok", provider=provider, model=model,
                                 tokens=tokens_used, mode=mode)
                except Exception:
                    pass

                return content

            except PartialReply as pr:
                # Not cached: a later call with the same prompt must hit the
                # provider again rather than replay a cut-off answer.
                print(f"[LLM] {provider}:{model} returned a {pr}")
                _log_usage(provider=provider, model=model, mode=mode, ok=False, partial=True, seconds=round(time.time() - _t_attempt, 2), out_chars=len(pr.content or ""))
                return pr.content
            except Exception as e:
                print(f"[LLM] {provider}:{model} failed: {e}")
                _log_usage(provider=provider, model=model, mode=mode, ok=False, seconds=round(time.time() - _t_attempt, 2), error=f"{type(e).__name__}: {str(e)[:160]}")
                # A 413 (payload too large) proves this provider can NEVER serve
                # this request size. Record it so the rest of this call skips it
                # (see _payload_413_skip) instead of retrying a dead end — which
                # was the Groq → hung-request build wedge.
                if "413" in str(e) or "payload too large" in str(e).lower() \
                        or "request too large" in str(e).lower() \
                        or "request body too large" in str(e).lower():
                    _mark_413_skipped(provider)
                # 429 / sustained timeouts → cooldown so the next call skips
                # this provider entirely instead of re-burning its retry cycle.
                err_l = str(e).lower()
                if "currently unavailable" in err_l or "service_unavailable" in err_l or "provider error reply" in err_l:
                    _mark_rate_limited_skipped(provider, _RATE_LIMIT_SHORT_TTL)
                if "429" in str(e) or "rate limit" in err_l or "timed out" in err_l \
                        or "timeout" in err_l:
                    _slow = "timed out" in err_l or "timeout" in err_l or "retry-after" in err_l
                    _mark_rate_limited_skipped(provider, None if _slow else _RATE_LIMIT_SHORT_TTL)
                # 402 / exhausted balance cannot heal within a build: skip the
                # provider (CodeCraft ran out mid-build and every call first
                # burned a round trip on it before falling back).
                # 412 / suspended account (Fireworks: monthly spend limit reached) is
                # just as permanent for the build; park it so the chain moves on.
                if "412 precondition" in err_l or "suspended" in err_l \
                        or "401 unauthorized" in err_l or "403 forbidden" in err_l:
                    _mark_rate_limited_skipped(provider)
                # An open breaker heals in ~30 s: park the provider for that long, not 15 minutes (Vyce sat out 15 minutes
                # while the integration unit, which needs the stronger model, ran on the weaker one).
                if "circuit breaker open" in err_l and provider != attempt_list[-1][0]:
                    _mark_rate_limited_skipped(provider, _RATE_LIMIT_SHORT_TTL)
                elif "402" in str(e) or "insufficient" in err_l or "balance" in err_l \
                        or "peer closed" in err_l or "incomplete chunked" in err_l:
                    _mark_rate_limited_skipped(provider)
                if circuit:
                    circuit.rearm(e)
                last_error = e
                continue
            finally:
                if _sem is not None:
                    _sem.release()

    if span_id:
        try:
            from core import tracer
            tracer.end_span(span_id, status="error", error=str(last_error))
        except Exception:
            pass

    raise last_error


async def llm_stream(
    prompt: str,
    system: Optional[str] = None,
    mode: str = "default",
    context: Optional[list] = None,
) -> AsyncGenerator[str, None]:
    result = await llm_call(prompt, system=system, mode=mode, context=context)
    yield result


async def llm_call_with_tools(
    prompt: Union[str, List[Union[str, Dict]]],
    system: Optional[str] = None,
    mode: str = "default",
    temperature: Optional[float] = None,
    max_tokens: Optional[int] = None,
    context: Optional[list] = None,
    extra_tools: Optional[List[Dict]] = None,
    job_id: Optional[str] = None,
) -> str:
    """
    LLM call augmented with the full MCP tool-calling loop (v5.5).

    Injects all connected MCP tools as OpenAI function definitions, runs a
    multi-turn loop while the model calls tools, and returns the final text.

    Falls back to a plain llm_call() if no MCP tools are connected.

    Parameters
    ----------
    extra_tools : list of OpenAI-format function defs to inject alongside MCP tools
    All other params behave identically to llm_call().
    """
    try:
        from core.mcp_tool_bridge import tool_call_loop
        from core.mcp_registry import get_registry
        registry = get_registry()

        # If MCP tools exist, run the full tool-calling loop
        mcp_tools = registry.tools_as_openai_functions()
        all_tools  = mcp_tools + (extra_tools or [])

        if all_tools:
            prompt_str = prompt if isinstance(prompt, str) else json.dumps(prompt)
            return await tool_call_loop(
                prompt      = prompt_str,
                system      = system,
                mode        = mode,
                temperature = temperature,
                max_tokens  = max_tokens,
                extra_tools = extra_tools or [],
                job_id      = job_id,
            )
    except ImportError:
        pass
    except Exception as e:
        print(f"[LLM] tool loop fallback due to: {e}")

    # Fallback: plain call without tools
    return await llm_call(
        prompt      = prompt,
        system      = system,
        mode        = mode,
        temperature = temperature,
        max_tokens  = max_tokens,
        context     = context,
        job_id      = job_id,
    )
