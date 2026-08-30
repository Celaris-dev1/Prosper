from dataclasses import dataclass
from typing import Dict, List

@dataclass(frozen=True)
class ColorPalette:
    primary: str
    secondary: str
    accent: str
    background: str
    text: str

@dataclass(frozen=True)
class HUDLayout:
    health_bar_position: str
    score_position: str
    minimap_position: str
    inventory_position: str

@dataclass(frozen=True)
class Typography:
    font_family: str
    title_size: int
    body_size: int
    hud_size: int

@dataclass(frozen=True)
class AssetPrompts:
    character: str
    environment: str
    ui: str

@dataclass(frozen=True)
class DesignSpec:
    genre: str
    palette: ColorPalette
    hud: HUDLayout
    typography: Typography
    asset_prompts: AssetPrompts

DESIGN_SPECS: Dict[str, DesignSpec] = {
    "fantasy": DesignSpec(
        genre="fantasy",
        palette=ColorPalette(
            primary="#8B4513",
            secondary="#DAA520",
            accent="#FFD700",
            background="#2F4F4F",
            text="#F5F5DC",
        ),
        hud=HUDLayout(
            health_bar_position="top-left",
            score_position="top-right",
            minimap_position="bottom-right",
            inventory_position="bottom-left",
        ),
        typography=Typography(
            font_family="MedievalSharp, serif",
            title_size=48,
            body_size=18,
            hud_size=14,
        ),
        asset_prompts=AssetPrompts(
            character="A brave knight with ornate armor, fantasy style, vibrant colors",
            environment="Enchanted forest with glowing mushrooms, magical atmosphere",
            ui="Ornate wooden UI panels with gold trim, fantasy theme",
        ),
    ),
    "sci-fi": DesignSpec(
        genre="sci-fi",
        palette=ColorPalette(
            primary="#00BFFF",
            secondary="#7FFFD4",
            accent="#FF4500",
            background="#1C1C1C",
            text="#E0E0E0",
        ),
        hud=HUDLayout(
            health_bar_position="bottom-left",
            score_position="top-center",
            minimap_position="top-right",
            inventory_position="bottom-right",
        ),
        typography=Typography(
            font_family="Orbitron, sans-serif",
            title_size=42,
            body_size=16,
            hud_size=12,
        ),
        asset_prompts=AssetPrompts(
            character="A futuristic soldier with sleek armor, neon lights, sci-fi style",
            environment="Alien planet with metallic structures, holographic elements",
            ui="Holographic UI panels with neon blue accents, sci-fi theme",
        ),
    ),
    "horror": DesignSpec(
        genre="horror",
        palette=ColorPalette(
            primary="#8B0000",
            secondary="#2F2F2F",
            accent="#FF0000",
            background="#0D0D0D",
            text="#A9A9A9",
        ),
        hud=HUDLayout(
            health_bar_position="top-left",
            score_position="top-right",
            minimap_position="bottom-right",
            inventory_position="bottom-left",
        ),
        typography=Typography(
            font_family="Creepster, cursive",
            title_size=52,
            body_size=20,
            hud_size=16,
        ),
        asset_prompts=AssetPrompts(
            character="A terrifying monster with glowing eyes, dark horror style",
            environment="Abandoned asylum with flickering lights, eerie atmosphere",
            ui="Rusty metal UI panels with blood stains, horror theme",
        ),
    ),
    "casual": DesignSpec(
        genre="casual",
        palette=ColorPalette(
            primary="#FFB6C1",
            secondary="#87CEEB",
            accent="#FFD700",
            background="#FFF8DC",
            text="#333333",
        ),
        hud=HUDLayout(
            health_bar_position="top-center",
            score_position="top-left",
            minimap_position="bottom-left",
            inventory_position="bottom-right",
        ),
        typography=Typography(
            font_family="Comic Sans MS, cursive",
            title_size=36,
            body_size=14,
            hud_size=12,
        ),
        asset_prompts=AssetPrompts(
            character="A cute cartoon character with big eyes, pastel colors",
            environment="Bright sunny meadow with flowers, cheerful atmosphere",
            ui="Rounded UI panels with pastel colors, friendly theme",
        ),
    ),
}

def get_all_genres() -> List[str]:
    return list(DESIGN_SPECS.keys())