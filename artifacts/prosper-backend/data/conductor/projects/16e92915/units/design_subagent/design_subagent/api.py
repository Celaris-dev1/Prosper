"""FastAPI router for the design subagent.

Exposes design tokens over HTTP for downstream systems (renderer, HUD, audio,
asset pipeline). All endpoints are read-only and rate-limited per IP.
"""

import time
from collections import defaultdict, deque
from typing import Dict, List

from fastapi import APIRouter, HTTPException, Query, Request

from .models import (
    AssetPrompt,
    ColorPalette,
    DesignSystem,
    Genre,
    HudLayout,
    HudMode,
    Typography,
    TypographyStyle,
)
from .services import DesignService

router = APIRouter(prefix="/design", tags=["design"])

_service = DesignService()

# ---------------------------------------------------------------------------
# Simple in-memory per-IP rate limiter (60 req/min).
# ---------------------------------------------------------------------------


class _RateLimiter:
    def __init__(self, max_requests: int = 60, window_seconds: int = 60) -> None:
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._hits: Dict[str, deque] = defaultdict(deque)

    def allow(self, key: str) -> bool:
        now = time.monotonic()
        window = self._hits[key]
        while window and now - window[0] > self.window_seconds:
            window.popleft()
        if len(window) >= self.max_requests:
            return False
        window.append(now)
        return True


_rate_limiter = _RateLimiter()


def _check_rate_limit(request: Request) -> None:
    client = request.client
    key = client.host if client is not None else "unknown"
    if not _rate_limiter.allow(key):
        raise HTTPException(status_code=429, detail="Rate limit exceeded. Try again shortly.")


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------


@router.get("/palette/{genre}", response_model=ColorPalette)
def get_palette(genre: Genre, request: Request) -> ColorPalette:
    """Return the color palette for a genre."""
    _check_rate_limit(request)
    try:
        return _service.get_palette(genre)
    except KeyError:
        raise HTTPException(status_code=404, detail=f"Unknown genre: {genre!r}")


@router.get("/hud/{mode}", response_model=HudLayout)
def get_hud(mode: HudMode, request: Request) -> HudLayout:
    """Return the HUD layout for a mode."""
    _check_rate_limit(request)
    try:
        return _service.get_hud_layout(mode)
    except KeyError:
        raise HTTPException(status_code=404, detail=f"Unknown HUD mode: {mode!r}")


@router.get("/typography/{style}", response_model=Typography)
def get_typography(style: TypographyStyle, request: Request) -> Typography:
    """Return the typography tokens for a style."""
    _check_rate_limit(request)
    try:
        return _service.get_typography(style)
    except KeyError:
        raise HTTPException(status_code=404, detail=f"Unknown typography style: {style!r}")


@router.get("/assets/{theme}", response_model=List[AssetPrompt])
def get_assets(
    theme: str = Query(..., min_length=1, max_length=64),
    request: Request = None,  # type: ignore[assignment]
) -> List[AssetPrompt]:
    """Return asset-generation prompts for a theme (falls back to 'snake')."""
    _check_rate_limit(request)
    return _service.get_asset_prompts(theme)


@router.get("/system", response_model=DesignSystem)
def get_system(
    genre: Genre = Genre.ARCADE,
    mode: HudMode = HudMode.CLASSIC,
    style: TypographyStyle = TypographyStyle.RETRO,
    theme: str = Query("snake", min_length=1, max_length=64),
    request: Request = None,  # type: ignore[assignment]
) -> DesignSystem:
    """Return a complete design system assembled from all token groups."""
    _check_rate_limit(request)
    return _service.build_design_system(genre, mode, style, theme)