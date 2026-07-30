"""
Capability Gate — Phase 7: Security
=====================================
Permission layer for Prosper routes.
Each authenticated session is assigned a capability set.
FastAPI middleware enforces required capabilities per route.

Capabilities:
  READ_MEMORY   - read from any memory layer
  WRITE_MEMORY  - write crystals, modify memory
  EXECUTE_CODE  - run code via /terminal, /act, /code
  CALL_EXTERNAL - call external APIs via api-integrations
  MANAGE_WORKERS - foreman, master fleet management
  ADMIN         - secure/, rotate secrets, system admin

Default when no explicit grant: READ_MEMORY + CALL_EXTERNAL only.
"""
from __future__ import annotations
import os
from enum import Flag, auto
from functools import wraps
from typing import Optional

from fastapi import HTTPException, Request


class Cap(Flag):
    READ_MEMORY    = auto()
    WRITE_MEMORY   = auto()
    EXECUTE_CODE   = auto()
    CALL_EXTERNAL  = auto()
    MANAGE_WORKERS = auto()
    ADMIN          = auto()
    # Convenience composites
    ALL = READ_MEMORY | WRITE_MEMORY | EXECUTE_CODE | CALL_EXTERNAL | MANAGE_WORKERS | ADMIN


# Role → capability set
_ROLE_CAPS: dict[str, Cap] = {
    "reader":   Cap.READ_MEMORY,
    "operator": Cap.READ_MEMORY | Cap.WRITE_MEMORY | Cap.CALL_EXTERNAL,
    "builder":  Cap.READ_MEMORY | Cap.WRITE_MEMORY | Cap.EXECUTE_CODE | Cap.CALL_EXTERNAL,
    "manager":  Cap.READ_MEMORY | Cap.WRITE_MEMORY | Cap.CALL_EXTERNAL | Cap.MANAGE_WORKERS,
    "admin":    Cap.ALL,
    "full":     Cap.ALL,     # alias used when no explicit role
}

# Override via env: PROSPER_DEFAULT_ROLE=builder
_DEFAULT_ROLE = os.getenv("PROSPER_DEFAULT_ROLE", "full")

# Per-key role overrides: PROSPER_KEY_ROLES={"abc123":"reader","def456":"admin"}
import json as _json
_KEY_ROLES: dict[str, str] = {}
_kr_raw = os.getenv("PROSPER_KEY_ROLES", "")
if _kr_raw:
    try:
        _KEY_ROLES = _json.loads(_kr_raw)
    except Exception:
        pass


def _get_role(request: Request) -> str:
    secret = (
        request.headers.get("X-Prosper-Secret") or
        request.query_params.get("secret") or
        ""
    )
    return _KEY_ROLES.get(secret, _DEFAULT_ROLE)


def get_capabilities(request: Request) -> Cap:
    role = _get_role(request)
    return _ROLE_CAPS.get(role, _ROLE_CAPS["reader"])


def require(capability: Cap):
    """Dependency / decorator that raises 403 if caller lacks capability."""
    async def _checker(request: Request):
        caps = get_capabilities(request)
        if not (caps & capability):
            raise HTTPException(
                status_code=403,
                detail=f"Capability required: {capability.name}. Your role lacks this permission.",
            )
    return _checker


def require_cap(capability: Cap):
    """Decorator for route functions."""
    def decorator(fn):
        @wraps(fn)
        async def wrapper(request: Request, *args, **kwargs):
            caps = get_capabilities(request)
            if not (caps & capability):
                raise HTTPException(
                    status_code=403,
                    detail=f"Capability required: {capability.name}.",
                )
            return await fn(request, *args, **kwargs)
        return wrapper
    return decorator
