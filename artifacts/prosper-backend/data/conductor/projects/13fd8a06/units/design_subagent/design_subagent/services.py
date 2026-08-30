from typing import Dict, List
from .models import DesignSpec, ColorPalette, HUDLayout, HUDElement, Typography, AssetPrompt

class DesignService:
    """Service to generate design specifications based on genre."""

    _palettes: Dict[str, ColorPalette] = {
        "space": ColorPalette(
            primary="#00d4ff",
            secondary="#7b2ff7",
            accent="#ff6b6b",
            background="#0a0a1a",
            text="#e0e0e0",
            muted="#6c6c8a",
        ),
        "fantasy": ColorPalette(
            primary="#c9a227",
            secondary="#6b8e23",
            accent="#8b0000",
            background="#1a1a2e",
            text="#f5f5dc",
            muted="#8a8a7a",
        ),
        "cyberpunk": ColorPalette(
            primary="#00ff9f",
            secondary="#ff00ff",
            accent="#ffff00",
            background="#0d0d0d",
            text="#ffffff",
            muted="#808080",
        ),
        "default": ColorPalette(
            primary="#3498db",
            secondary="#2ecc71",
            accent="#e74c3c",
            background="#2c3e50",
            text="#ecf0f1",
            muted="#95a5a6",
        ),
    }

    _hud_layouts: Dict[str, HUDLayout] = {
        "space": HUDLayout(
            layout_type="immersive",
            elements=[
                HUDElement(name="health", position="bottom-left", size="medium", opacity=0.8),
                HUDElement(name="shields", position="bottom-left", size="medium", opacity=0.8),
                HUDElement(name="minimap", position="top-right", size="large", opacity=0.6),
                HUDElement(name="target", position="center", size="small", opacity=0.9),
            ],
        ),
        "fantasy": HUDLayout(
            layout_type="classic",
            elements=[
                HUDElement(name="health", position="bottom-left", size="medium", opacity=0.9),
                HUDElement(name="mana", position="bottom-right", size="medium", opacity=0.9),
                HUDElement(name="quest", position="top-right", size="small", opacity=0.7),
            ],
        ),
        "cyberpunk": HUDLayout(
            layout_type="minimal",
            elements=[
                HUDElement(name="health", position="bottom-left", size="small", opacity=0.9),
                HUDElement(name="ammo", position="bottom-right", size="small", opacity=0.9),
                HUDElement(name="map", position="top-right", size="medium", opacity=0.5),
            ],
        ),
        "default": HUDLayout(
            layout_type="classic",
            elements=[
                HUDElement(name="health", position="bottom-left", size="medium", opacity=0.8),
                HUDElement(name="inventory", position="bottom-right", size="medium", opacity=0.8),
            ],
        ),
    }

    _typographies: Dict[str, Typography] = {
        "space": Typography(
            font_family="Orbitron, sans-serif",
            heading_font="Exo 2, sans-serif",
            body_font="Roboto, sans-serif",
            base_size=16,
            scale_factor=1.25,
        ),
        "fantasy": Typography(
            font_family="Cinzel, serif",
            heading_font="MedievalSharp, cursive",
            body_font="Georgia, serif",
            base_size=18,
            scale_factor=1.2,
        ),
        "cyberpunk": Typography(
            font_family="Share Tech Mono, monospace",
            heading_font="Rajdhani, sans-serif",
            body_font="Roboto Mono, monospace",
            base_size=14,
            scale_factor=1.3,
        ),
        "default": Typography(
            font_family="Arial, sans-serif",
            heading_font="Helvetica, sans-serif",
            body_font="Arial, sans-serif",
            base_size=16,
            scale_factor=1.2,
        ),
    }

    _asset_prompt_templates: Dict[str, Dict[str, str]] = {
        "space": {
            "ship": "A sleek {style} spaceship with glowing {accent} accents, dark hull, detailed paneling, sci-fi concept art",
            "planet": "A {style} planet with {primary} atmosphere, rings, starfield background, high detail",
            "ui_icon": "A {style} UI icon for {name}, using {primary} and {accent} colors, flat design",
        },
        "fantasy": {
            "ship": "A majestic {style} sailing ship with ornate carvings, magical glow, fantasy art",
            "planet": "A {style} fantasy world with floating islands, magical aura, vibrant colors",
            "ui_icon": "A {style} UI icon for {name}, using {primary} and {accent} colors, ornate border",
        },
        "cyberpunk": {
            "ship": "A {style} cyberpunk vehicle with neon lights, chrome, dark city background",
            "planet": "A {style} neon-lit planet with holographic elements, cyberpunk style",
            "ui_icon": "A {style} UI icon for {name}, using {primary} and {accent} colors, glitch effect",
        },
        "default": {
            "ship": "A {style} vehicle, generic design",
            "planet": "A {style} planet, generic design",
            "ui_icon": "A {style} UI icon for {name}, generic design",
        },
    }

    def get_design_spec(self, genre: str, style: str = "detailed") -> DesignSpec:
        """Generate a full design specification for a given genre."""
        genre = genre.lower().strip()
        if not genre:
            raise ValueError("Genre cannot be empty")

        palette = self._palettes.get(genre, self._palettes["default"])
        hud = self._hud_layouts.get(genre, self._hud_layouts["default"])
        typography = self._typographies.get(genre, self._typographies["default"])

        asset_prompts = []
        for asset_type in ["ship", "planet", "ui_icon"]:
            template = self._asset_prompt_templates.get(genre, self._asset_prompt_templates["default"]).get(asset_type, "")
            if template:
                prompt = template.format(style=style, accent=palette.accent, primary=palette.primary, name=asset_type)
                asset_prompts.append(AssetPrompt(asset_type=asset_type, prompt=prompt, style=style))

        return DesignSpec(
            genre=genre,
            palette=palette,
            hud=hud,
            typography=typography,
            asset_prompts=asset_prompts,
        )

    def get_palette(self, genre: str) -> ColorPalette:
        """Get color palette for a genre."""
        return self._palettes.get(genre.lower().strip(), self._palettes["default"])

    def get_hud_layout(self, genre: str) -> HUDLayout:
        """Get HUD layout for a genre."""
        return self._hud_layouts.get(genre.lower().strip(), self._hud_layouts["default"])

    def get_typography(self, genre: str) -> Typography:
        """Get typography for a genre."""
        return self._typographies.get(genre.lower().strip(), self._typographies["default"])

    def get_asset_prompt(self, genre: str, asset_type: str, style: str = "detailed") -> AssetPrompt:
        """Get an asset prompt for a specific asset type."""
        genre = genre.lower().strip()
        asset_type = asset_type.lower().strip()
        if not genre or not asset_type:
            raise ValueError("Genre and asset_type are required")

        template = self._asset_prompt_templates.get(genre, self._asset_prompt_templates["default"]).get(asset_type, "")
        if not template:
            raise ValueError(f"No asset prompt template for genre '{genre}' and asset type '{asset_type}'")

        palette = self.get_palette(genre)
        prompt = template.format(style=style, accent=palette.accent, primary=palette.primary, name=asset_type)
        return AssetPrompt(asset_type=asset_type, prompt=prompt, style=style)

design_service = DesignService()