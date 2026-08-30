"""
Design Subagent Service

Provides genre-aware design specifications (color palette, HUD layout, typography, asset prompts)
for the Coop Arena Shooter project. Consumed by downstream systems.
"""

import os
from enum import Enum
from typing import Dict, Any

from dotenv import load_dotenv
from fastapi import FastAPI, Depends, HTTPException, Header, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded

# Load environment variables
load_dotenv()

# -----------------------------------------------------------------------------
# Configuration
# -----------------------------------------------------------------------------
API_KEY = os.getenv("DESIGN_SUBAGENT_API_KEY", "dev-insecure-key")
if API_KEY == "dev-insecure-key":
    print("WARNING: Using insecure default API key. Set DESIGN_SUBAGENT_API_KEY.")

# -----------------------------------------------------------------------------
# Rate Limiting
# -----------------------------------------------------------------------------
limiter = Limiter(key_func=get_remote_address)
app = FastAPI(title="Design Subagent", version="1.0.0")
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# -----------------------------------------------------------------------------
# Data Models
# -----------------------------------------------------------------------------
class Genre(str, Enum):
    ARENA_SHOOTER = "arena_shooter"
    BATTLE_ROYALE = "battle_royale"
    TACTICAL_SHOOTER = "tactical_shooter"
    HORROR = "horror"

class DesignResponse(BaseModel):
    genre: Genre
    palette: Dict[str, str] = Field(..., description="Color palette as hex codes")
    hud_layout: Dict[str, Any] = Field(..., description="HUD layout specifications")
    typography: Dict[str, Any] = Field(..., description="Typography specifications")
    asset_prompts: Dict[str, str] = Field(..., description="Prompts for asset generation")

# -----------------------------------------------------------------------------
# Design Data Store
# -----------------------------------------------------------------------------
def _get_design(genre: Genre) -> Dict[str, Any]:
    """Return design specification for the given genre."""
    # Base design for arena shooter (default)
    base = {
        "palette": {
            "primary": "#FF6B35",
            "secondary": "#004E89",
            "accent": "#F7C548",
            "background": "#1A1A2E",
            "text": "#FFFFFF",
            "danger": "#E63946",
            "success": "#2A9D8F"
        },
        "hud_layout": {
            "health_bar": {"position": "bottom_left", "size": "medium", "style": "horizontal"},
            "ammo_counter": {"position": "bottom_right", "size": "small", "style": "numeric"},
            "minimap": {"position": "top_right", "size": "small", "style": "circular"},
            "objective_marker": {"position": "top_center", "size": "medium", "style": "arrow"},
            "scoreboard": {"position": "top_left", "size": "large", "style": "table"}
        },
        "typography": {
            "font_family": "Orbitron",
            "heading_size": 24,
            "body_size": 16,
            "weight_bold": 700,
            "weight_normal": 400,
            "line_height": 1.5
        },
        "asset_prompts": {
            "character": "Sci-fi soldier with armored suit, futuristic weapon, dynamic pose, high detail, 4K",
            "enemy": "Alien creature with glowing eyes, menacing posture, dark environment, high detail, 4K",
            "environment": "Futuristic arena with neon lights, metallic surfaces, dynamic lighting, 4K"
        }
    }

    # Genre-specific overrides
    if genre == Genre.BATTLE_ROYALE:
        base["palette"].update({
            "primary": "#4CAF50",
            "secondary": "#FFC107",
            "accent": "#FF5722",
            "background": "#263238"
        })
        base["hud_layout"].update({
            "health_bar": {"position": "bottom_left", "size": "medium", "style": "radial"},
            "minimap": {"position": "top_right", "size": "large", "style": "square"}
        })
        base["asset_prompts"]["environment"] = "Large open map with varied terrain, scattered buildings, natural lighting, 4K"
    elif genre == Genre.TACTICAL_SHOOTER:
        base["palette"].update({
            "primary": "#607D8B",
            "secondary": "#B0BEC5",
            "accent": "#FF7043",
            "background": "#37474F"
        })
        base["hud_layout"].update({
            "health_bar": {"position": "bottom_left", "size": "small", "style": "horizontal"},
            "ammo_counter": {"position": "bottom_right", "size": "medium", "style": "numeric"},
            "minimap": {"position": "top_right", "size": "small", "style": "square"}
        })
        base["typography"]["font_family"] = "Rajdhani"
        base["asset_prompts"]["character"] = "Tactical operator with modern gear, realistic textures, stealthy pose, 4K"
        base["asset_prompts"]["environment"] = "Urban combat zone with cover, realistic lighting, 4K"
    elif genre == Genre.HORROR:
        base["palette"].update({
            "primary": "#8B0000",
            "secondary": "#2F4F4F",
            "accent": "#FF4500",
            "background": "#1C1C1C"
        })
        base["hud_layout"].update({
            "health_bar": {"position": "bottom_left", "size": "small", "style": "horizontal"},
            "ammo_counter": {"position": "bottom_right", "size": "small", "style": "numeric"},
            "minimap": {"position": "top_right", "size": "small", "style": "circular", "opacity": 0.5}
        })
        base["typography"]["font_family"] = "Creepster"
        base["asset_prompts"]["character"] = "Terrifying monster with shadowy features, horror atmosphere, high detail, 4K"
        base["asset_prompts"]["enemy"] = "Grotesque creature with distorted anatomy, dark environment, 4K"
        base["asset_prompts"]["environment"] = "Dark labyrinth with flickering lights, eerie fog, 4K"

    return base

# -----------------------------------------------------------------------------
# Authentication Dependency
# -----------------------------------------------------------------------------
async def verify_api_key(x_api_key: str = Header(..., alias="X-API-Key")):
    """Verify API key from header."""
    if x_api_key != API_KEY:
        raise HTTPException(status_code=401, detail="Invalid API key")
    return x_api_key

# -----------------------------------------------------------------------------
# API Endpoints
# -----------------------------------------------------------------------------
@app.get("/", tags=["meta"])
async def root():
    """Service info."""
    return {"service": "Design Subagent", "version": "1.0.0"}

@app.get("/design/{genre}", response_model=DesignResponse, tags=["design"])
@limiter.limit("10/minute")
async def get_design(
    request: Request,
    genre: Genre,
    api_key: str = Depends(verify_api_key)
):
    """Return design specification for the given genre."""
    try:
        design_data = _get_design(genre)
        return DesignResponse(genre=genre, **design_data)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Design generation failed: {str(e)}")

# -----------------------------------------------------------------------------
# Error Handling
# -----------------------------------------------------------------------------
@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    """Custom HTTP exception handler."""
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.detail},
    )

# -----------------------------------------------------------------------------
# Main Entry Point
# -----------------------------------------------------------------------------
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

# -----------------------------------------------------------------------------
# Usage Example (run with uvicorn main:app)
# -----------------------------------------------------------------------------
# To test locally:
#   export DESIGN_SUBAGENT_API_KEY=test-key
#   uvicorn main:app --reload
# Then:
#   curl -X GET "http://localhost:8000/design/arena_shooter" -H "X-API-Key: test-key"
# Should return JSON with palette, HUD, typography, and asset prompts.