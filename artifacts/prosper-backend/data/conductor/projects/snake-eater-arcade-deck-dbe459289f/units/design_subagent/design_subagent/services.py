from .models import DesignSpec, ColorPalette, HudLayout, Typography, AssetPrompt

def _default_spec(genre: str) -> DesignSpec:
    return DesignSpec(
        genre=genre,
        palette=ColorPalette(
            primary="#00ff00",
            secondary="#008000",
            accent="#ffff00",
            background="#000000",
            text="#ffffff"
        ),
        hud=HudLayout(),
        typography=Typography(),
        asset_prompts=[
            AssetPrompt(id="snake", description="A pixel art snake head"),
            AssetPrompt(id="food", description="A pixel art apple"),
            AssetPrompt(id="obstacle", description="A pixel art wall")
        ]
    )

def get_design_spec(genre: str) -> DesignSpec:
    if not genre or not genre.isalnum() or len(genre) > 20:
        raise ValueError("Invalid genre")
    return _default_spec(genre)