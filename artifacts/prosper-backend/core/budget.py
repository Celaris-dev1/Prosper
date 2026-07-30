"""
LLM Call & Token Budget V28
============================
V28 changes:
  - Caps ENABLED by default: MAX_CALLS_PER_JOB=200, MAX_TOKENS_PER_JOB=500_000
  - budget_pressure() returns 0.0–1.0 float used by cost_router for model downgrade
  - cost_usd_estimate() computes dollar estimate per job
  - record() now accepts tokens_actual from real API usage data
  - _trackers exposed for the inspector endpoint
"""
from __future__ import annotations
import os
from dataclasses import dataclass, field
from typing import Dict, Optional

# V28 defaults — ENABLED (set to 0 to disable)
MAX_CALLS_PER_JOB  = int(os.getenv("PROSPER_BUDGET_MAX_CALLS_PER_JOB",
                                    os.getenv("PROSPER_MAX_CALLS_PER_JOB", "200")))
MAX_TOKENS_PER_JOB = int(os.getenv("PROSPER_BUDGET_MAX_TOKENS_PER_JOB",
                                    os.getenv("PROSPER_MAX_TOKENS_PER_JOB", "500000")))

# Cost estimate: USD per 1K tokens (rough average across DeepSeek + Qwen)
COST_PER_1K_TOKENS = float(os.getenv("PROSPER_COST_PER_1K_TOKENS", "0.002"))

# Global aggregates (across all jobs, for dashboard)
_global_calls  = 0
_global_tokens = 0


def _chars_to_tokens(chars: int) -> int:
    return max(1, chars // 4)


@dataclass
class JobBudget:
    job_id: str
    calls: int            = 0   # was calls_made
    tokens: int           = 0   # was tokens_estimated — now actual when available
    aborted: bool         = False
    abort_reason: str     = ""

    # Legacy aliases for backward compat
    @property
    def calls_made(self) -> int:
        return self.calls

    @property
    def tokens_estimated(self) -> int:
        return self.tokens


_trackers: Dict[str, JobBudget] = {}    # exposed for inspector


def get(job_id: str) -> JobBudget:
    b = _trackers.get(job_id)
    if b is None:
        b = JobBudget(job_id=job_id)
        _trackers[job_id] = b
    return b


def allow(job_id: str, *, prompt_chars: int = 0) -> bool:
    global _global_calls
    b = get(job_id)
    if b.aborted:
        return False
    projected_calls = b.calls + 1
    projected_tokens = b.tokens + _chars_to_tokens(prompt_chars)
    if MAX_CALLS_PER_JOB > 0 and projected_calls > MAX_CALLS_PER_JOB:
        b.aborted = True
        b.abort_reason = f"call cap ({MAX_CALLS_PER_JOB}) reached"
        try:
            from core.event_bus import publish_sync
            publish_sync("budget.exceeded", job_id=job_id, reason=b.abort_reason)
        except Exception:
            pass
        return False
    if MAX_TOKENS_PER_JOB > 0 and projected_tokens > MAX_TOKENS_PER_JOB:
        b.aborted = True
        b.abort_reason = f"token cap ({MAX_TOKENS_PER_JOB}) reached"
        try:
            from core.event_bus import publish_sync
            publish_sync("budget.exceeded", job_id=job_id, reason=b.abort_reason)
        except Exception:
            pass
        return False
    b.calls = projected_calls
    b.tokens = projected_tokens
    _global_calls += 1
    # Emit warning at 80% usage
    if MAX_CALLS_PER_JOB > 0 and b.calls == int(MAX_CALLS_PER_JOB * 0.8):
        try:
            from core.event_bus import publish_sync
            publish_sync("budget.warning", job_id=job_id, calls=b.calls, tokens=b.tokens)
        except Exception:
            pass
    return True


def record(job_id: str, *, response_chars: int = 0, tokens_actual: int = 0) -> None:
    global _global_tokens
    b = get(job_id)
    if tokens_actual > 0:
        b.tokens = b.tokens + tokens_actual
    else:
        b.tokens += _chars_to_tokens(response_chars)
    _global_tokens += tokens_actual or _chars_to_tokens(response_chars)
    if MAX_TOKENS_PER_JOB > 0 and b.tokens > MAX_TOKENS_PER_JOB and not b.aborted:
        b.aborted = True
        b.abort_reason = f"token cap ({MAX_TOKENS_PER_JOB}) exceeded after response"


def budget_pressure(job_id: str) -> float:
    """
    Return 0.0 (no pressure) to 1.0 (at cap) for the cost router.
    Uses whichever cap is tighter (calls or tokens).
    """
    b = get(job_id)
    pressures = []
    if MAX_CALLS_PER_JOB > 0:
        pressures.append(b.calls / MAX_CALLS_PER_JOB)
    if MAX_TOKENS_PER_JOB > 0:
        pressures.append(b.tokens / MAX_TOKENS_PER_JOB)
    return round(min(max(pressures, default=0.0), 1.0), 3)


def cost_usd_estimate(job_id: str) -> float:
    b = get(job_id)
    return round(b.tokens / 1000 * COST_PER_1K_TOKENS, 6)


def snapshot(job_id: str) -> Dict:
    b = get(job_id)
    return {
        "calls_made":       b.calls,
        "tokens_estimated": b.tokens,
        "max_calls":        MAX_CALLS_PER_JOB,
        "max_tokens":       MAX_TOKENS_PER_JOB,
        "aborted":          b.aborted,
        "abort_reason":     b.abort_reason,
        "budget_pressure":  budget_pressure(job_id),
        "cost_usd_estimate": cost_usd_estimate(job_id),
    }


def reset(job_id: str) -> None:
    _trackers.pop(job_id, None)


def all_snapshots() -> Dict[str, Dict]:
    return {jid: snapshot(jid) for jid in _trackers}
