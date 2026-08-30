"""
Design Subagent Service
Exposes design tokens (palette, HUD layout, typography, asset prompts) via REST API.
"""

from typing import Dict, List, Union
from fastapi import FastAPI, HTTPException, Request, status
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
import time
from collections import defaultdict, deque
from .design_data import DESIGN_PALETTE, HUD_LAYOUT, TYPOGRAPHY, ASSET_PROMPTS, get_asset_prompts

# -----------------------------------------------------------------------------
# Rate Limiting (simple in-memory sliding window)
# -----------------------------------------------------------------------------
class RateLimiter:
    def __init__(self, max_requests: int = 100, window_seconds: int = 60):
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self.requests: Dict[str, deque] = defaultdict(deque)

    def is_allowed(self, client_id: str) -> bool:
        now = time.time()
        window_start = now - self.window_seconds
        client_requests = self.requests[client_id]
        # Remove old timestamps
        while client_requests and client_requests[0] < window_start:
            client_requests.popleft()
        if len(client_requests) >= self.max_requests:
            return False
        client_requests.append(now)
        return True

rate_limiter = RateLimiter()

# -----------------------------------------------------------------------------
# FastAPI app
# -----------------------------------------------------------------------------
app = FastAPI(
    title="Design Subagent",
    description="Provides design tokens for the space MMO.",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# -----------------------------------------------------------------------------
# Middleware for rate limiting
# -----------------------------------------------------------------------------
@app.middleware("http")
async def rate_limit_middleware(request: Request, call_next):
    client_ip = request.client.host
    if not rate_limiter.is_allowed(client_ip):
        return JSONResponse(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            content={"detail": "Rate limit exceeded. Try again later."}
        )
    return await call_next(request)

# -----------------------------------------------------------------------------
# Response models
# -----------------------------------------------------------------------------
class PaletteResponse(BaseModel):
    palette: Dict[str, Dict[str, str]]

class HudResponse(BaseModel):
    layout: Dict[str, Dict[str, Union[str, list]]]

class TypographyResponse(BaseModel):
    typography: Dict[str, Union[str, Dict]]

class AssetPromptsResponse(BaseModel):
    asset_type: str
    prompts: List[str]

class HealthResponse(BaseModel):
    status: str

# -----------------------------------------------------------------------------
# Endpoints
# -----------------------------------------------------------------------------
@app.get("/health", response_model=HealthResponse, tags=["System"])
async def health_check():
    """Health check endpoint."""
    return HealthResponse(status="ok")

@app.get("/palette", response_model=PaletteResponse, tags=["Design"])
async def get_palette():
    """Return the full color palette."""
    return PaletteResponse(palette=DESIGN_PALETTE)

@app.get("/hud", response_model=HudResponse, tags=["Design"])
async def get_hud_layout():
    """Return HUD layout specifications."""
    return HudResponse(layout=HUD_LAYOUT)

@app.get("/typography", response_model=TypographyResponse, tags=["Design"])
async def get_typography():
    """Return typography system."""
    return TypographyResponse(typography=TYPOGRAPHY)

@app.get("/asset-prompts/{asset_type}", response_model=AssetPromptsResponse, tags=["Design"])
async def get_asset_prompts(asset_type: str):
    """
    Return asset prompts for a given type (ship, station, planet, nebula).
    """
    try:
        prompts = get_asset_prompts(asset_type)
    except KeyError as e:
        raise HTTPException(status_code=404, detail=str(e))
    return AssetPromptsResponse(asset_type=asset_type, prompts=prompts)

# -----------------------------------------------------------------------------
# Root endpoint for convenience
# -----------------------------------------------------------------------------
@app.get("/", tags=["System"])
async def root():
    return {"message": "Design Subagent API. See /docs for details."}