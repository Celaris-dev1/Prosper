"""
Prompt Compressor — Phase 1: Runtime Cost Intelligence
======================================================
Trims message lists that exceed a token budget before sending to the LLM.
Keeps: system message (always), last N turns, inserts a summary for dropped context.
"""
from __future__ import annotations
import os
from typing import Optional

try:
    import tiktoken
    _ENCODING = tiktoken.get_encoding("cl100k_base")
except Exception:
    _ENCODING = None

# Rough chars-per-token estimate (fallback)
_CHARS_PER_TOKEN = 4

# Default context windows per tier (in tokens)
_CTX_HARD_LIMIT = int(os.getenv("PROSPER_MAX_PROMPT_TOKENS", "24000"))

# Summary injection when context is trimmed
_TRIM_NOTICE = (
    "[Context trimmed by Prosper: {dropped} earlier messages removed to fit context window. "
    "The conversation continues from recent messages below.]"
)


def estimate_tokens(text: str) -> int:
    """Return number of tokens in a string."""
    if _ENCODING is not None:
        return len(_ENCODING.encode(text))
    # Fallback to character-based estimate
    return max(1, len(text) // _CHARS_PER_TOKEN)


def estimate_messages_tokens(messages: list[dict]) -> int:
    """Estimate tokens for a list of message dicts."""
    total = 0
    for m in messages:
        content = m.get("content") or ""
        if isinstance(content, list):
            content = " ".join(p.get("text", "") for p in content if isinstance(p, dict))
        # Count tokens in content plus per-message overhead (roles, formatting, etc.)
        total += estimate_tokens(str(content)) + 4  # per-message overhead
    return total


def compress(
    messages: list[dict],
    max_tokens: Optional[int] = None,
    keep_system: bool = True,
) -> list[dict]:
    """
    Trim messages list so total estimated tokens ≤ max_tokens.
    Always keeps the system message first and last N user/assistant turns.
    Inserts a trim notice where messages were dropped.
    """
    limit = max_tokens or _CTX_HARD_LIMIT
    if estimate_messages_tokens(messages) <= limit:
        return messages

    system_msgs = [m for m in messages if m.get("role") == "system"] if keep_system else []
    non_system  = [m for m in messages if m.get("role") != "system"]

    system_tokens = estimate_messages_tokens(system_msgs)
    # Reserve space for the trim notice and a small buffer
    budget = limit - system_tokens - estimate_tokens(_TRIM_NOTICE.format(dropped=0)) - 50

    # Walk backwards, keeping recent messages
    kept: list[dict] = []
    used = 0
    for m in reversed(non_system):
        content = m.get("content") or ""
        if isinstance(content, list):
            content = " ".join(p.get("text", "") for p in content if isinstance(p, dict))
        t = estimate_tokens(str(content)) + 4
        if used + t > budget:
            break
        kept.insert(0, m)
        used += t

    # The newest message is the request itself: never drop it. A single build
    # prompt over the budget used to be dropped whole, leaving only the system
    # prompt and the trim notice — a constant cache key, so every oversized
    # request replayed one cached reply with no provider call (a80199bd's
    # integration_pass: 8 regen rounds, zero calls). Cut its middle instead,
    # keeping the head (task, plan) and the tail (the output contract).
    if not kept and non_system:
        last = dict(non_system[-1])
        content = last.get("content") or ""
        if isinstance(content, str):
            room = max(1000, budget * _CHARS_PER_TOKEN)
            head, tail = room * 2 // 5, room * 3 // 5
            cut = len(content) - head - tail
            if cut > 0:
                last["content"] = (content[:head]
                                   + f"\n\n[... {cut} characters trimmed by Prosper to fit the context window ...]\n\n"
                                   + content[-tail:])
                print(f"[prompt_compressor] ⚠️  request of ~{estimate_tokens(content)} tokens over the "
                      f"{limit}-token limit: trimmed {cut} chars from its middle")
        kept = [last]

    dropped = len(non_system) - len(kept)
    if dropped == 0:
        return system_msgs + kept

    notice = {"role": "system", "content": _TRIM_NOTICE.format(dropped=dropped)}
    return system_msgs + [notice] + kept
