from fastapi import APIRouter, HTTPException

from .models import (
    Genre,
    PaletteRequest,
    PaletteResponse,
    HudLayoutRequest,
    HudLayoutResponse,
    TypographyRequest,
    TypographyResponse,
    AssetPromptRequest,
    AssetPromptResponse,
)
from .services import (
    get_palette,
    get_hud_layout,
    get_typography,
    get_asset_prompt,
)

router = APIRouter(prefix="/design", tags=["design"])


@router.post("/palette", response_model=PaletteResponse)
async def palette(request: PaletteRequest):
    return get_palette(request.genre)


@router.post("/hud-layout", response_model=HudLayoutResponse)
async def hud_layout(request: HudLayoutRequest):
    return get_hud_layout(request.genre)


@router.post("/typography", response_model=TypographyResponse)
async def typography(request: TypographyRequest):
    return get_typography(request.genre)


@router.post("/asset-prompt", response_model=AssetPromptResponse)
async def asset_prompt(request: AssetPromptRequest):
    try:
        return get_asset_prompt(request.genre, request.asset_type)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))