"""FastAPI router for design subagent endpoints."""

from fastapi import APIRouter, HTTPException, Query

from .models import (
    ColorPalette,
    HudLayout,
    Typography,
    AssetPrompt,
    DesignSpec,
)
from .services import (
    get_palette,
    get_layout,
    get_typography,
    get_asset_prompt,
    generate_design,
    SUPPORTED_GENRES,
)

router = APIRouter(prefix="/design", tags=["design"])


@router.get("/genres", response_model=list[str])
async def list_genres() -> list[str]:
    """List all supported genres."""
    return list(SUPPORTED_GENRES)


@router.get("/{genre}", response_model=DesignSpec)
async def get_design(genre: str) -> DesignSpec:
    """Get the complete design specification for a genre."""
    try:
        return generate_design(genre)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.get("/{genre}/palette", response_model=ColorPalette)
async def get_design_palette(genre: str) -> ColorPalette:
    """Get the color palette for a genre."""
    try:
        return get_palette(genre)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.get("/{genre}/layout", response_model=HudLayout)
async def get_design_layout(genre: str) -> HudLayout:
    """Get the HUD layout for a genre."""
    try:
        return get_layout(genre)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.get("/{genre}/typography", response_model=Typography)
async def get_design_typography(genre: str) -> Typography:
    """Get the typography settings for a genre."""
    try:
        return get_typography(genre)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.get("/{genre}/asset-prompt", response_model=AssetPrompt)
async def get_design_asset_prompt(genre: str) -> AssetPrompt:
    """Get the asset prompt for a genre."""
    try:
        return get_asset_prompt(genre)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))