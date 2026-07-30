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
    max_retries: int = 3,
    base_delay: float = 1.0,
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
    if retry_on_status is None:
        retry_on_status = {429, 500, 502, 503, 504}

    last_exception: Optional[BaseException] = None

    for attempt in range(max_retries + 1):
        suggested_delay: Optional[float] = None
        try:
            # Check circuit breaker
            if circuit_breaker and not circuit_breaker.can_attempt():
                raise RuntimeError("Circuit breaker open")

            try:
                result = await func(*args, **kwargs)
                if circuit_breaker:
                    circuit_breaker.record_success()
                return result
            except asyncio.TimeoutError:
                if not retry_on_timeout or attempt >= max_retries:
                    raise
                last_exception = asyncio.TimeoutError(f"Attempt {attempt + 1} timed out")
            except httpx.HTTPStatusError as e:
                status_code = e.response.status_code
                if status_code not in retry_on_status or attempt >= max_retries:
                    raise
                last_exception = e
                suggested_delay = _retry_after_from_response(e.response)
                if circuit_breaker:
                    circuit_breaker.record_failure()
            except httpx.RequestError as e:
                # Network errors, connection errors
                if attempt >= max_retries:
                    raise
                last_exception = e
                if circuit_breaker:
                    circuit_breaker.record_failure()
            except Exception as e:
                error_str = str(e).lower()
                is_circuit_open = isinstance(e, RuntimeError) and str(e) == "Circuit breaker open"
                if any(x in error_str for x in ["timeout", "connection", "temporarily", "unavailable", "rate limit", "429"]) or is_circuit_open:
                    if attempt >= max_retries:
                        raise
                    last_exception = e
                    if circuit_breaker and not is_circuit_open:
                        circuit_breaker.record_failure()
                else:
                    raise
        except RuntimeError as e:
            if str(e) == "Circuit breaker open":
                if circuit_breaker:
                    circuit_breaker.record_failure()
                last_exception = e
            else:
                raise

        # Calculate delay
        if attempt < max_retries:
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
