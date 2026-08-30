from .models import ColorPalette, HUDLayout, Typography, AssetPrompt, DesignSpec


def get_design_spec(genre: str = "desert_snake") -> DesignSpec:
    """Return a genre-aware design specification.

    Args:
        genre: The game genre identifier. Currently only "desert_snake" is supported.

    Returns:
        A fully populated DesignSpec instance.

    Raises:
        ValueError: If the genre is not supported.
    """
    if genre == "desert_snake":
        palette = ColorPalette(
            background="#f4a460",  # sandy brown
            primary="#8b4513",      # saddle brown
            secondary="#d2b48c",    # tan
            accent="#ffd700",       # gold
            text="#2f4f4f",         # dark slate gray
            danger="#ff4500",       # orange red
            success="#32cd32"       # lime green
        )
        hud = HUDLayout(
            score_position="top-left",
            lives_position="top-right",
            level_position="top-center",
            font_size=24,
            padding=10
        )
        typography = Typography(
            font_family="'Courier New', monospace",
            title_size=48,
            body_size=18,
            hud_size=20
        )
        asset_prompts = AssetPrompt(
            background="A vast desert landscape with dunes and a clear sky, warm colors, game background",
            snake_head="A stylized snake head with a desert theme, wearing a small hat, cartoon style",
            snake_body="A segmented snake body with scale texture, desert colors, cartoon style",
            food="A glowing green cactus fruit or a date, pixel art style",
            obstacle="A rock or a skull, desert theme, pixel art style"
        )
        return DesignSpec(
            genre=genre,
            palette=palette,
            hud=hud,
            typography=typography,
            asset_prompts=asset_prompts
        )
    else:
        raise ValueError(f"Unsupported genre: {genre}")