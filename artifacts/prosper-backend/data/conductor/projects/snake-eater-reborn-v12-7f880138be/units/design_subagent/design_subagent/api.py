"""FastAPI router for design subagent endpoints."""

from fastapi import APIRouter, HTTPException, Query
from .models import DesignConfig, ColorPalette, HUDLayout, Typography, AssetPrompt
from .services import get_design_config, get_color_palette, get_hud_layout, get_typography, get_asset_prompts

router = APIRouter(prefix="/design", tags=["design"])


@router.get("/config", response_model=DesignConfig)
async def read_design_config(
    genre: str = Query("desert", description="Game genre"),
) -> DesignConfig:
    """Get full design configuration for a genre."""
    try:
        return get_design_config(genre)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/palette", response_model=ColorPalette)
async def read_color_palette(
    genre: str = Query("desert", description="Game genre"),
) -> ColorPalette:
    """Get color palette for a genre."""
    try:
        return get_color_palette(genre)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/hud", response_model=HUDLayout)
async def read_hud_layout(
    genre: str = Query("desert", description="Game genre"),
) -> HUDLayout:
    """Get HUD layout for a genre."""
    try:
        return get_hud_layout(genre)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/typography", response_model=Typography)
async def read_typography(
    genre: str = Query("desert", description="Game genre"),
) -> Typography:
    """Get typography for a genre."""
    try:
        return get_typography(genre)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/asset-prompts", response_model=list[AssetPrompt])
async def read_asset_prompts(
    genre: str = Query("desert", description="Game genre"),
) -> list[AssetPrompt]:
    """Get asset prompts for a genre."""
    try:
        return get_asset_prompts(genre)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))