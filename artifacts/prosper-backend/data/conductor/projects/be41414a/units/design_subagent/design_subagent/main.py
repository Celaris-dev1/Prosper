"""FastAPI service for the design subagent."""
from fastapi import FastAPI, Depends, HTTPException, Header, Request
from fastapi.middleware.cors import CORSMiddleware
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from pydantic import BaseModel
from typing import Dict, List

from .config import settings
from .palette import get_palette
from .hud import get_hud_layout
from .typography import get_typography
from .asset_prompts import get_asset_prompt
from .genres import SUPPORTED_GENRES, SUPPORTED_ASSET_TYPES

# Rate limiter
limiter = Limiter(key_func=get_remote_address)

app = FastAPI(
    title="Design Subagent",
    description="Genre-aware design assets for the MMO prototype.",
    version="1.0.0",
)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# CORS (allow all for prototype; restrict in production)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Security headers middleware
@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["X-XSS-Protection"] = "1; mode=block"
    response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    return response

# API key dependency
async def verify_api_key(x_api_key: str = Header(...)):
    if x_api_key != settings.api_key:
        raise HTTPException(status_code=401, detail="Invalid API key")
    return x_api_key

# Request/Response models
class PaletteRequest(BaseModel):
    genre: str

class PaletteResponse(BaseModel):
    genre: str
    palette: List[str]
    description: str

class HudRequest(BaseModel):
    genre: str

class HudResponse(BaseModel):
    genre: str
    layout: Dict

class TypographyRequest(BaseModel):
    genre: str

class TypographyResponse(BaseModel):
    genre: str
    fonts: Dict

class AssetPromptRequest(BaseModel):
    genre: str
    asset_type: str

class AssetPromptResponse(BaseModel):
    genre: str
    asset_type: str
    prompt: str

# Health endpoint (public)
@app.get("/health")
async def health():
    return {"status": "ok"}

# Palette endpoint
@app.post("/palette", response_model=PaletteResponse, dependencies=[Depends(verify_api_key)])
@limiter.limit(f"{settings.rate_limit_per_minute}/minute")
async def palette_endpoint(request: Request, body: PaletteRequest):
    try:
        result = get_palette(body.genre)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return PaletteResponse(genre=body.genre, palette=result["palette"], description=result["description"])

# HUD endpoint
@app.post("/hud", response_model=HudResponse, dependencies=[Depends(verify_api_key)])
@limiter.limit(f"{settings.rate_limit_per_minute}/minute")
async def hud_endpoint(request: Request, body: HudRequest):
    try:
        layout = get_hud_layout(body.genre)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return HudResponse(genre=body.genre, layout=layout)

# Typography endpoint
@app.post("/typography", response_model=TypographyResponse, dependencies=[Depends(verify_api_key)])
@limiter.limit(f"{settings.rate_limit_per_minute}/minute")
async def typography_endpoint(request: Request, body: TypographyRequest):
    try:
        fonts = get_typography(body.genre)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return TypographyResponse(genre=body.genre, fonts=fonts)

# Asset prompt endpoint
@app.post("/asset-prompt", response_model=AssetPromptResponse, dependencies=[Depends(verify_api_key)])
@limiter.limit(f"{settings.rate_limit_per_minute}/minute")
async def asset_prompt_endpoint(request: Request, body: AssetPromptRequest):
    try:
        prompt = get_asset_prompt(body.genre, body.asset_type)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return AssetPromptResponse(genre=body.genre, asset_type=body.asset_type, prompt=prompt)