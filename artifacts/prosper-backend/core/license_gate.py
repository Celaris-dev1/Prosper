"""The licence gate: one place that decides whether a request may reach the app.

In a release build every request needs a valid licence (core.license_verifier.check_license) except the few that let a user get one: the
health check, the setup wizard, activation, and the web UI's own files (the UI shows the activation screen). Everything else, including every
API and websocket, is refused with HTTP 402 until the licence is activated. The default is DENY: a licence check that errors counts as no licence.

A developer build (PROSPER_DEV_MODE / PROSPER_SKIP_LICENSE / DEBUG) skips the gate; a release build ignores those (core.release).
Pure ASGI, so it works for websockets and does not buffer responses.
"""
from __future__ import annotations

import json
import logging
import os
import time
from pathlib import Path
from typing import Callable, Dict, Iterable, Optional

from core import release

log = logging.getLogger("prosper.license")

ALLOW_EXACT = ("/", "/health", "/version", "/status", "/status/summary", "/favicon.ico", "/favicon.png", "/favicon.svg", "/activate")
ALLOW_PREFIX = ("/setup", "/activation",           # the wizard and the activate / status / deactivate routes
                "/payments/webhook", "/payments/checkout", "/payments/bank/info", "/payments/bank/order", "/payments/success", "/payments/cancel")   # the purchase flow (it runs on the owner's server, which has no customer licence)
_CACHE: Dict[str, object] = {"at": 0.0, "ok": False, "tier": "free"}


def invalidate() -> None:
    """Forget the cached verdict (call after activation or deactivation so the next request re-checks)."""
    _CACHE["at"] = 0.0


def _default_check() -> bool:
    try:
        from core.license_verifier import check_license
        info = check_license()
        _CACHE["tier"] = info.tier
        return True
    except Exception as e:                       # no licence, expired, wrong machine, bad signature, missing key: all the same to a request
        log.debug("licence check failed: %s", e)
        return False


class LicenseGate:
    def __init__(self, app, ui_dir: Optional[str] = None, ttl: float = 30.0, check: Optional[Callable[[], bool]] = None,
                 bypass: Optional[Callable[[], bool]] = None):
        self.app = app
        self.ui_dir = Path(ui_dir).resolve() if ui_dir else None
        self.ttl = ttl
        self.check = check or _default_check
        self.bypass = bypass or release.license_bypass_active

    def _licensed(self) -> bool:
        now = time.time()
        if now - float(_CACHE["at"]) > self.ttl:
            try:
                _CACHE["ok"] = bool(self.check())
            except Exception:
                _CACHE["ok"] = False
            _CACHE["at"] = now
        return bool(_CACHE["ok"])

    def _is_ui_file(self, path: str) -> bool:
        if not self.ui_dir or ".." in path:
            return False
        f = (self.ui_dir / path.lstrip("/")).resolve()
        return f.is_file() and self.ui_dir in f.parents

    def allowed(self, scope) -> bool:
        path, method = scope.get("path", "/"), scope.get("method", "GET")
        if scope["type"] == "websocket":
            return False
        if method == "OPTIONS":                   # CORS preflight carries no data
            return True
        if path in ALLOW_EXACT or any(path == p or path.startswith(p + "/") for p in ALLOW_PREFIX):
            return True
        return method in ("GET", "HEAD") and self._is_ui_file(path)

    async def __call__(self, scope, receive, send):
        if scope["type"] not in ("http", "websocket") or self.bypass() or self.allowed(scope) or self._licensed():
            return await self.app(scope, receive, send)
        if scope["type"] == "websocket":
            return await send({"type": "websocket.close", "code": 4402})
        body = json.dumps({"error": "license_required", "detail": "Prosper needs an active licence. Open / to activate it.", "setup": "/setup"}).encode()
        await send({"type": "http.response.start", "status": 402, "headers": [(b"content-type", b"application/json"), (b"content-length", str(len(body)).encode())]})
        await send({"type": "http.response.body", "body": body})
