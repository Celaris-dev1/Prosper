"""FastAPI endpoints for the design subagent."""

from fastapi import FastAPI, Query, HTTPException
from .models import ColorPalette, HUDLayout, Typography, AssetPrompts, DesignSpec
from .services import (
    generate_color_palette,
    generate_hud_layout,
    generate_typography,
    generate_asset_prompts,
    generate_full_design,
)

app = FastAPI(title="Design Subagent API", version="1.0.0")


@app.get("/design/palette", response_model=ColorPalette)
def get_palette(genre: str = Query(..., description="Game genre")):
    try:
        return generate_color_palette(genre)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/design/hud", response_model=HUDLayout)
def get_hud(genre: str = Query(..., description="Game genre")):
    try:
        return generate_hud_layout(genre)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/design/typography", response_model=Typography)
def get_typography(genre: str = Query(..., description="Game genre")):
    try:
        return generate_typography(genre)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/design/asset-prompts", response_model=AssetPrompts)
def get_asset_prompts(genre: str = Query(..., description="Game genre")):
    try:
        return generate_asset_prompts(genre)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/design/full", response_model=DesignSpec)
def get_full_design(genre: str = Query(..., description="Game genre")):
    try:
        return generate_full_design(genre)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))