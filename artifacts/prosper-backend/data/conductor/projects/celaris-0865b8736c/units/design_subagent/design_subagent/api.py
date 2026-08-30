from fastapi import FastAPI, Query, HTTPException
from typing import Optional
from .models import ColorPalette, HUDLayout, Typography, AssetPrompt, DesignPackage
from .services import get_design_package, generate_asset_prompt, validate_genre, SUPPORTED_GENRES, SHIP_CLASSES

app = FastAPI(title="Design Subagent", version="1.0.0")

@app.get("/design/palette", response_model=ColorPalette)
def get_palette(genre: Optional[str] = Query(None, description="Genre name")):
    package = get_design_package(genre)
    return package.palette

@app.get("/design/hud", response_model=HUDLayout)
def get_hud(genre: Optional[str] = Query(None, description="Genre name")):
    package = get_design_package(genre)
    return package.hud

@app.get("/design/typography", response_model=Typography)
def get_typography(genre: Optional[str] = Query(None, description="Genre name")):
    package = get_design_package(genre)
    return package.typography

@app.get("/design/asset-prompt", response_model=AssetPrompt)
def get_asset_prompt(
    ship_class: str = Query(..., description="Ship class"),
    genre: Optional[str] = Query(None, description="Genre name")
):
    if ship_class not in SHIP_CLASSES:
        raise HTTPException(status_code=400, detail=f"Invalid ship class. Must be one of {SHIP_CLASSES}")
    return generate_asset_prompt(ship_class, genre)

@app.get("/design/package", response_model=DesignPackage)
def get_package(genre: Optional[str] = Query(None, description="Genre name")):
    return get_design_package(genre)