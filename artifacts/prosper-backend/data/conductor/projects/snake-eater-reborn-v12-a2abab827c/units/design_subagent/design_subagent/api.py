"""FastAPI application for the Design Subagent."""

from fastapi import FastAPI, Query

from .models import AssetPrompt, ColorPalette, DesignSpec, HUDLayout, Typography
from .services import (
    generate_asset_prompt,
    generate_design_spec,
    generate_hud,
    generate_palette,
    generate_typography,
)

app = FastAPI(
    title="Design Subagent API",
    description="Provides genre-aware design specifications for Snake Eater Reborn.",
    version="1.0.0",
)


@app.get("/", tags=["health"])
def root() -> dict:
    """Health check endpoint."""
    return {"status": "ok", "service": "design_subagent"}


@app.get("/design/palette", response_model=ColorPalette, tags=["design"])
def get_palette(
    genre: str = Query("desert", min_length=1, description="Game genre"),
) -> ColorPalette:
    """Get a color palette for the specified genre."""
    return generate_palette(genre)


@app.get("/design/hud", response_model=HUDLayout, tags=["design"])
def get_hud(
    genre: str = Query("desert", min_length=1, description="Game genre"),
) -> HUDLayout:
    """Get a HUD layout for the specified genre."""
    return generate_hud(genre)


@app.get("/design/typography", response_model=Typography, tags=["design"])
def get_typography(
    genre: str = Query("desert", min_length=1, description="Game genre"),
) -> Typography:
    """Get typography settings for the specified genre."""
    return generate_typography(genre)


@app.get("/design/asset_prompt", response_model=AssetPrompt, tags=["design"])
def get_asset_prompt(
    genre: str = Query("desert", min_length=1, description="Game genre"),
) -> AssetPrompt:
    """Get an asset prompt for the specified genre."""
    return generate_asset_prompt(genre)


@app.get("/design/spec", response_model=DesignSpec, tags=["design"])
def get_design_spec(
    genre: str = Query("desert", min_length=1, description="Game genre"),
) -> DesignSpec:
    """Get a complete design specification for the specified genre."""
    return generate_design_spec(genre)