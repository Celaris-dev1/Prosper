"""
Retry utilities with exponential backoff, Retry-After awareness, and a
per-provider circuit breaker.

Designed for free-tier LLM keys where 429 (rate-limited) is the common
failure mode. When a 429 (or 503) response carries a `Retry-After`
header, we honour it instead of guessing with exponential backoff —
this is the difference between sleeping the right 12 seconds vs. burning
3 retries in 7 seconds and then getting 429'd again.
"""
from __future__ import annotations

import asyncio
import functools
import os
import random
import time
from dataclasses import dataclass
from email.utils import parsedate_to_datetime
from typing import Any, Callable, Optional, Set, TypeVar

import httpx

T = TypeVar("T")


class LLMTransientError(RuntimeError):
    """A provider failure that is inherently retryable and is NOT evidence the
    provider is down: empty body, malformed envelope. The retry layer retries
    these WITHOUT counting them toward the circuit breaker (BUG-011/014)."""

    is_llm_transient = True


# Hard cap on how long we'll honour a server's Retry-After.
# Free-tier providers occasionally return wildly long values (e.g. "until
# midnight UTC"); we don't want a single call to block a build for hours.
RETRY_AFTER_CAP_SECONDS = float(os.getenv("PROSPER_RETRY_AFTER_CAP", "120"))


@dataclass
class CircuitBreaker:
    """Circuit breaker to prevent cascading failures."""

    failure_count: int = 0
    last_failure_time: float = 0
    state: str = "closed"  # closed, open, half-open
    failure_threshold: int = 5
    recovery_timeout: float = 30.0  # seconds before trying again

    def record_success(self) -> None:
        self.failure_count = 0
        self.state = "closed"

    def record_failure(self) -> None:
        self.failure_count += 1
        self.last_failure_time = time.time()
        if self.failure_count >= self.failure_threshold:
            self.state = "open"

    def can_attempt(self) -> bool:
        if self.state == "closed":
            return True
        if self.state == "open":
            # Check if recovery timeout has passed
            if time.time() - self.last_failure_time > self.recovery_timeout:
                self.state = "half-open"
                return True
            return False
        # half-open: allow one attempt
        return True

    def is_open(self) -> bool:
        """True when the breaker is rejecting attempts (state open,
        recovery clock not yet elapsed)."""
        return self.state == "open" and time.time() - self.last_failure_time <= self.recovery_timeout

    def rearm(self, exc: BaseException) -> None:
        """Record a failure unless this exception is a circuit-open rejection.

        An 'open' rejection must NOT re-record failure: record_failure()
        refreshes last_failure_time, which resets the recovery clock every
        attempt and keeps the breaker open forever under sustained traffic
        (permanent wedge, BUG-018)."""
        if isinstance(exc, RuntimeError) and str(exc) == "Circuit breaker open":
            return
        self.record_failure()


# Global circuit breakers per provider
_circuit_breakers: dict[str, CircuitBreaker] = {}


def get_circuit_breaker(provider: str) -> CircuitBreaker:
    if provider not in _circuit_breakers:
        _circuit_breakers[provider] = CircuitBreaker()
    return _circuit_breakers[provider]


def reset_circuit_breakers() -> None:
    _circuit_breakers.clear()


def _parse_retry_after(value: Optional[str]) -> Optional[float]:
    """Parse an HTTP Retry-After header.

    Supports both formats per RFC 7231:
      - delta-seconds:   "120"
      - HTTP-date:       "Wed, 21 Oct 2026 07:28:00 GMT"

    Returns seconds-to-sleep (>= 0), or None if unparseable.
    """
    if not value:
        return None
    value = value.strip()
    # delta-seconds
    try:
        return max(0.0, float(value))
    except ValueError:
        pass
    # HTTP-date
    try:
        dt = parsedate_to_datetime(value)
        if dt is None:
            return None
        delta = dt.timestamp() - time.time()
        return max(0.0, delta)
    except (TypeError, ValueError):
        return None


def _retry_after_from_response(resp: Any) -> Optional[float]:
    """Pull a Retry-After from any object that quacks like an httpx.Response."""
    if resp is None:
        return None
    headers = getattr(resp, "headers", None)
    if headers is None:
        return None
    # Standard header
    seconds = _parse_retry_after(headers.get("retry-after"))
    if seconds is not None:
        return seconds
    # Provider-specific fallbacks (Groq, OpenAI-style)
    for k in ("x-ratelimit-reset", "x-ratelimit-reset-requests", "x-ratelimit-reset-tokens"):
        seconds = _parse_retry_after(headers.get(k))
        if seconds is not None:
            return seconds
    return None


async def retry_with_backoff(
    func: Callable[..., T],
    *args,
    max_retries: Optional[int] = None,
    base_delay: Optional[float] = None,
    max_delay: float = 30.0,
    exponential_base: float = 2.0,
    retry_on_timeout: bool = True,
    retry_on_status: Optional[Set[int]] = None,
    circuit_breaker: Optional[CircuitBreaker] = None,
    **kwargs,
) -> T:
    """Retry an async function with exponential backoff + Retry-After awareness.

    When a response carries `Retry-After` (or an `X-RateLimit-Reset`
    fallback), the next sleep is the server-suggested value, capped at
    `PROSPER_RETRY_AFTER_CAP` (default 120s). Otherwise we fall back to
    `min(base_delay * exponential_base ** attempt, max_delay)` plus jitter.
    """
    if max_retries is None:
        max_retries = int(os.getenv("PROSPER_RETRY_COUNT", "5"))
    if base_delay is None:
        base_delay = float(os.getenv("PROSPER_RETRY_DELAY", "5.0"))
    if retry_on_status is None:
        # Retry every server-side / 4xx-rate-limit / 5xx error. 413 is deliberately
        # NOT here: a 413 (payload too large) can never heal on the same provider,
        # so it must fail fast to the 413-skip in llm.py, not burn retries.
        retry_on_status = {408, 429, 500, 502, 503, 504, 507}

    last_exception: Optional[BaseException] = None

    # Reasoning providers (Fireworks deepseek-v4-flash) intermittently return
    # HTTP 200 with EMPTY `content` (the entire budget going to hidden
    # `reasoning_content` under load) even though the model is healthy — live
    # probes show the SAME request returns real content on the next attempt. A
    # fixed 3-retry cap falls through to Gemini (no key → 429) / Groq (413 TPM
    # ceiling) and the build wedges. When an empty-content transient fires, keep
    # a generous retry budget on the SAME provider so the self-healing blip
    # converges instead of degrading to a provider that can never serve it.
    # Empty-content waivers extend the retry budget only while the SAME provider
    # keeps returning benign empties (self-healing blips). `_empty_waived` is the
    # number of extra attempts granted, applied when we actually see one.
    _EMPTY_WAIVE_CAP = 9
    _waives = [0]  # shared mutable so the exception branch above can bump it
    _drops = [0]   # consecutive mid-stream disconnects
    _open_waits = [0]  # recovery windows waited out on an open breaker
    attempt = 0
    while True:
        _budget = max_retries + _waives[0]
        suggested_delay: Optional[float] = None
        try:
            # Check circuit breaker. While it is open, wait out the recovery
            # window instead of spending attempts: six builds sharing one
            # provider each burned their retries in the 30 s a trip lasts, and
            # Grave Hand (12bf7d38) failed on nothing but "Circuit breaker open".
            if circuit_breaker and not circuit_breaker.can_attempt():
                if _open_waits[0] < 2:
                    _open_waits[0] += 1
                    left = circuit_breaker.recovery_timeout - (time.time() - circuit_breaker.last_failure_time)
                    await asyncio.sleep(max(1.0, left) + random.uniform(0, 3))
                    continue
                raise RuntimeError("Circuit breaker open")

            try:
                result = await func(*args, **kwargs)
                if circuit_breaker:
                    circuit_breaker.record_success()
                return result
            except asyncio.TimeoutError:
                if not retry_on_timeout or attempt >= _budget:
                    raise
                last_exception = asyncio.TimeoutError(f"Attempt {attempt + 1} timed out")
            except httpx.HTTPStatusError as e:
                status_code = e.response.status_code
                if status_code not in retry_on_status or attempt >= _budget:
                    raise
                suggested_delay = _retry_after_from_response(e.response)
                # A Retry-After far beyond what we're willing to sleep for
                # (e.g. a provider's own quota/allowance reset, seen live as
                # "3600" for a 429 that was actually a 7-day quota wall, not
                # a transient throttle) used to still get retried: capped to
                # RETRY_AFTER_CAP_SECONDS and slept anyway, up to max_retries
                # times — burning ~10 minutes per call on a provider that
                # cannot possibly succeed before the server's own clock says
                # so. Treat "wants us back well past the cap" as "not
                # retryable on this provider right now" instead: raise
                # immediately so the caller's rate-limited-skip logic (see
                # llm.py's _mark_rate_limited_skipped) parks this provider
                # and moves to the next one, rather than sleeping through a
                # capped-but-still-futile retry budget first.
                if suggested_delay is not None and suggested_delay > RETRY_AFTER_CAP_SECONDS:
                    if circuit_breaker:
                        circuit_breaker.record_failure()
                    raise
                last_exception = e
                if circuit_breaker:
                    circuit_breaker.record_failure()
            except httpx.RequestError as e:
                # Network errors, connection errors
                if attempt >= _budget:
                    raise
                # A provider that cuts the stream mid-reply twice in a row is
                # not blipping (Vyce did it on every attempt for hours, 5
                # retries ~10 min per call). Give up so llm.py arms its skip
                # cooldown and the next provider runs now.
                if isinstance(e, httpx.RemoteProtocolError):
                    _drops[0] += 1
                    if _drops[0] >= 2:
                        if circuit_breaker:
                            circuit_breaker.record_failure()
                        print(f"[retry] {_drops[0]} dropped streams in a row — "
                              f"giving up on this provider for this call")
                        raise
                last_exception = e
                if circuit_breaker:
                    circuit_breaker.record_failure()
            except Exception as e:
                if type(e).__name__ == "PartialReply":
                    raise  # carries usable text; llm_call returns it
                error_str = str(e).lower()
                is_circuit_open = isinstance(e, RuntimeError) and str(e) == "Circuit breaker open"
                is_provider_transient = getattr(e, "is_llm_transient", False)
                # A lightweight transient (empty body / malformed envelope from a
                # provider under load) should be retried WITHOUT counting toward
                # the circuit breaker: it is a self-healing blip, not evidence
                # the provider is down. Only provider/network errors and rate
                # limits advance the breaker. (BUG-011/014.)
                if is_provider_transient:
                    # Empty-content waivers: grant extra attempts so a reasoning
                    # model that transiently returns empty `content` gets room to
                    # converge on the SAME healthy provider, instead of falling
                    # through to a provider that can never serve the payload
                    # (Groq 413 TPM, Gemini-with-no-key 429).
                    if _waives[0] < _EMPTY_WAIVE_CAP:
                        _waives[0] += 1
                    if attempt >= max_retries + _EMPTY_WAIVE_CAP:
                        raise
                    last_exception = e
                elif "currently unavailable" in error_str or "service_unavailable" in error_str:
                    # The provider says this model is down: retrying the same model burned ~2 minutes per
                    # attempt (G7, 7 attempts) before the chain reached the next provider. Fail over now.
                    raise
                elif any(x in error_str for x in ["timeout", "connection", "temporarily", "unavailable", "rate limit", "429"]) or is_circuit_open:
                    if attempt >= max_retries:
                        raise
                    last_exception = e
                    if circuit_breaker and not is_circuit_open:
                        circuit_breaker.record_failure()
                else:
                    raise
        except RuntimeError as e:
            if str(e) == "Circuit breaker open":
                # A request blocked *while* the breaker is already open must
                # NOT re-record failure: record_failure() refreshes
                # last_failure_time, which resets the recovery clock every
                # attempt and keeps the breaker open forever under sustained
                # traffic (permanent wedge). Only the *underlying* provider
                # errors (handled above) are allowed to advance the counter.
                #
                # Fail FAST instead of falling through to the sleep-then-
                # retry loop below: this used to burn a full retry budget
                # (~40-50s of real sleep, confirmed by direct repro) checking
                # an already-open breaker that has no way to heal within a
                # few seconds — and if the 30s recovery_timeout DOES elapse
                # mid-loop, the resulting half-open probe (one real call) can
                # itself fail and reopen the breaker with a fresh clock,
                # making a single provider attempt take up to a minute before
                # this fallback chain even reaches the NEXT provider. The
                # caller (llm.py's attempt_list loop) already provides real
                # fallback — trying the next provider immediately — so there
                # is no benefit to retrying an open breaker inside this call;
                # observed live as 7-8 provider attempts each burning ~45s
                # this way, adding up to 900+ second builder calls.
                raise

        # Surface each swallowed attempt error: without this a provider that
        # fails every attempt (breaker then opens) leaves no trace in the logs.
        if last_exception is not None:
            print(f"[retry] attempt {attempt + 1} failed: "
                  f"{type(last_exception).__name__}: {str(last_exception)[:200]}")

        # Calculate delay
        if attempt < _budget:
            if suggested_delay is not None:
                # Honour the server. Cap so a single 429 with a huge
                # Retry-After can't stall a build for hours.
                delay = min(suggested_delay, RETRY_AFTER_CAP_SECONDS)
                # Tiny jitter so a fleet doesn't thunder back at the same
                # millisecond and immediately re-trigger 429.
                delay += random.random() * 0.5
            else:
                delay = min(base_delay * (exponential_base ** attempt), max_delay)
                # Add jitter (0-25% of delay)
                delay += delay * random.random() * 0.25
            await asyncio.sleep(delay)

        attempt += 1
        if attempt > max_retries + _waives[0]:
            break

    if last_exception is not None:
        raise last_exception
    raise RuntimeError("retry_with_backoff exited without returning or raising")


def async_retry(
    max_retries: int = 3,
    base_delay: float = 1.0,
    max_delay: float = 30.0,
    exponential_base: float = 2.0,
    retry_on_timeout: bool = True,
    retry_on_status: Optional[Set[int]] = None,
):
    """Decorator wrapper around `retry_with_backoff`."""

    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        async def wrapper(*args, **kwargs):
            return await retry_with_backoff(
                func,
                *args,
                max_retries=max_retries,
                base_delay=base_delay,
                max_delay=max_delay,
                exponential_base=exponential_base,
                retry_on_timeout=retry_on_timeout,
                retry_on_status=retry_on_status,
                **kwargs,
            )

        return wrapper

    return decorator
