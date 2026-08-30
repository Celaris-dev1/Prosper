from fastapi import APIRouter, HTTPException, Query
from .models import DesignSpec, ColorPalette, HUDLayout, Typography, AssetPrompt
from .services import design_service

router = APIRouter(prefix="/api/v1/design", tags=["design"])

@router.get("/spec", response_model=DesignSpec)
async def get_design_spec(
    genre: str = Query(..., description="Game genre (e.g., space, fantasy, cyberpunk)"),
    style: str = Query("detailed", description="Art style for asset prompts"),
):
    """Get a complete design specification for a genre."""
    try:
        return design_service.get_design_spec(genre, style)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.get("/palette", response_model=ColorPalette)
async def get_palette(genre: str = Query(..., description="Game genre")):
    """Get color palette for a genre."""
    return design_service.get_palette(genre)

@router.get("/hud", response_model=HUDLayout)
async def get_hud_layout(genre: str = Query(..., description="Game genre")):
    """Get HUD layout for a genre."""
    return design_service.get_hud_layout(genre)

@router.get("/typography", response_model=Typography)
async def get_typography(genre: str = Query(..., description="Game genre")):
    """Get typography for a genre."""
    return design_service.get_typography(genre)

@router.get("/asset-prompt", response_model=AssetPrompt)
async def get_asset_prompt(
    genre: str = Query(..., description="Game genre"),
    asset_type: str = Query(..., description="Asset type (ship, planet, ui_icon)"),
    style: str = Query("detailed", description="Art style"),
):
    """Get an asset prompt for a specific asset type."""
    try:
        return design_service.get_asset_prompt(genre, asset_type, style)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.get("/health")
async def health_check():
    return {"status": "ok"}