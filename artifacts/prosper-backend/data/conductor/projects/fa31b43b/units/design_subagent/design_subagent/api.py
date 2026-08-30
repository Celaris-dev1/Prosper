"""HTTP API for the design subagent.

Exposes genre-aware design specifications over a small REST API.
"""

from __future__ import annotations

import time
from collections import defaultdict, deque
from typing import Deque, Dict

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse

from .services import build_design_spec, list_genres

app = FastAPI(
    title="Snake Eater Design Subagent",
    description="Genre-aware design specification service.",
    version="1.0.0",
)

# ---------------------------------------------------------------------------
# Simple in-memory rate limiting (per client IP)
# ---------------------------------------------------------------------------

_RATE_LIMIT_WINDOW_SECONDS = 60
_RATE_LIMIT_MAX_REQUESTS = 120
_request_log: Dict[str, Deque[float]] = defaultdict(deque)


def _rate_limit(request: Request) -> None:
    """Enforce a simple sliding-window rate limit per client IP."""
    client_ip = request.client.host if request.client else "unknown"
    now = time.monotonic()
    window = _request_log[client_ip]
    while window and now - window[0] > _RATE_LIMIT_WINDOW_SECONDS:
        window.popleft()
    if len(window) >= _RATE_LIMIT_MAX_REQUESTS:
        raise HTTPException(status_code=429, detail="rate limit exceeded")
    window.append(now)


@app.middleware("http")
async def rate_limit_middleware(request: Request, call_next):
    """Apply the sliding-window rate limit to every request."""
    try:
        _rate_limit(request)
    except HTTPException as exc:
        return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail})
    return await call_next(request)


@app.get("/health")
def health() -> dict:
    """Health check endpoint."""
    return {"status": "ok"}


@app.get("/genres")
def genres() -> dict:
    """List supported genres."""
    return {"genres": list_genres()}


@app.get("/design/spec/{genre}")
def design_spec(genre: str) -> dict:
    """Return the complete design specification for a genre."""
    try:
        return build_design_spec(genre).as_dict()
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc