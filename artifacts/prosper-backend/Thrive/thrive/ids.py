"""ID / canonicalization / hashing helpers (assessment 2.3, 2.5)."""
from __future__ import annotations

import hashlib
import json
import secrets
import uuid
from datetime import datetime, timezone


def new_id(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4().hex[:20]}"


def new_token() -> str:
    return secrets.token_urlsafe(32)


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def iso(ts: datetime | None = None) -> str:
    return (ts or utcnow()).isoformat()


def canonical_json(obj) -> str:
    """Deterministic JSON: sorted keys, no whitespace — stable hashes."""
    return json.dumps(obj, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, default=str)


def args_hash(tool_name: str, tool_args: dict, tool_version: str = "1",
              policy_version: str = "1") -> str:
    """Immutable identity of an action: exact tool/version + canonical args.

    Approvals bind to this hash; any change to arguments invalidates them.
    """
    payload = canonical_json({
        "tool": tool_name,
        "version": tool_version,
        "policy_version": policy_version,
        "args": _normalize_args(tool_args),
    })
    return hashlib.sha256(payload.encode()).hexdigest()


def idempotency_key(goal_id: str, action_hash: str) -> str:
    return f"{goal_id}:{action_hash}"


def _normalize_args(args):
    if isinstance(args, dict):
        return {k: _normalize_args(v) for k, v in sorted(args.items())}
    if isinstance(args, (list, tuple)):
        return [_normalize_args(v) for v in args]
    return args
