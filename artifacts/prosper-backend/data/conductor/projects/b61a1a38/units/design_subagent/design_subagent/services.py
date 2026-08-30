from typing import TypeVar, List
from .models import (
    Genre, ColorPalette, Typography, HUDLayout, DesignElements,
    AssetPrompt, AssetPrompts, DesignSpec, DesignRequest
)

T = TypeVar("T")

class DesignGeneratorService:
    def __init__(self):
        pass

    def generate(self, request: DesignRequest) -> DesignSpec:
        # Placeholder implementation
        palette = get_palette(request.genre)
        typography = get_typography(request.genre)
        hud_layout = get_hud_layout(request.genre)
        elements = DesignElements()
        asset_prompts = get_asset_prompts(request.genre)
        return DesignSpec(
            genre=request.genre,
            palette=palette,
            typography=typography,
            hud_layout=hud_layout,
            elements=elements,
            asset_prompts=asset_prompts
        )

def get_palette(genre: Genre) -> ColorPalette:
    # Simple mapping
    palettes = {
        Genre.FANTASY: ColorPalette("#4B0082", "#8A2BE2", "#FFD700", "#1a1a2e"),
        Genre.SCI_FI: ColorPalette("#00FFFF", "#FF00FF", "#00FF00", "#000000"),
        Genre.MODERN: ColorPalette("#FFFFFF", "#000000", "#FF0000", "#F0F0F0"),
        Genre.HISTORICAL: ColorPalette("#8B4513", "#D2691E", "#FFD700", "#F5DEB3"),
    }
    return palettes.get(genre, palettes[Genre.MODERN])

def get_hud_layout(genre: Genre) -> HUDLayout:
    # Simple mapping
    layouts = {
        Genre.FANTASY: HUDLayout(True, True, False, {"health": "top-left"}),
        Genre.SCI_FI: HUDLayout(True, False, True, {"shield": "top-right"}),
        Genre.MODERN: HUDLayout(False, True, True, {"score": "bottom-right"}),
        Genre.HISTORICAL: HUDLayout(True, False, False, {"map": "top-center"}),
    }
    return layouts.get(genre, layouts[Genre.MODERN])

def get_typography(genre: Genre) -> Typography:
    fonts = {
        Genre.FANTASY: Typography("MedievalSharp", "Georgia", 18),
        Genre.SCI_FI: Typography("Orbitron", "Arial", 16),
        Genre.MODERN: Typography("Roboto", "Helvetica", 14),
        Genre.HISTORICAL: Typography("Times New Roman", "Garamond", 20),
    }
    return fonts.get(genre, fonts[Genre.MODERN])

def get_asset_prompts(genre: Genre) -> AssetPrompts:
    # Generate some prompts based on genre
    prompts = []
    if genre == Genre.FANTASY:
        prompts.append(AssetPrompt("dragon", "A majestic dragon", "character"))
        prompts.append(AssetPrompt("castle", "A medieval castle", "background"))
    elif genre == Genre.SCI_FI:
        prompts.append(AssetPrompt("spaceship", "A sleek spaceship", "vehicle"))
        prompts.append(AssetPrompt("neon_city", "A neon-lit city", "background"))
    else:
        prompts.append(AssetPrompt("hero", "A generic hero", "character"))
    return AssetPrompts(prompts=prompts)

def get_design_spec(request: DesignRequest) -> DesignSpec:
    service = DesignGeneratorService()
    return service.generate(request)