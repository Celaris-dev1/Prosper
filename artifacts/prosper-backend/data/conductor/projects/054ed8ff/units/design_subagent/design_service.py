from design_spec import DesignSpec, ColorPalette, HUDLayout, Typography, AssetPrompts

def get_design_spec(genre: str = "platformer") -> DesignSpec:
    """Return the design specification for the given genre."""
    if genre != "platformer":
        raise ValueError(f"Unsupported genre: {genre}")
    return _platformer_spec()

def _platformer_spec() -> DesignSpec:
    palette = ColorPalette(
        background="#87CEEB",  # sky blue
        primary="#FFD700",      # gold
        secondary="#32CD32",    # lime green
        accent="#FF4500",       # orange red
        text="#FFFFFF",
        obstacle="#8B0000",     # dark red
        coin="#FFD700",
        platform="#8B4513",     # saddle brown
    )
    hud = HUDLayout(
        score_position=(10, 10),
        lives_position=(10, 50),
        timer_position=(10, 90),
        font_size=24,
        padding=10,
    )
    typography = Typography(
        font_family="Arial, sans-serif",
        title_size=48,
        subtitle_size=32,
        body_size=18,
        hud_size=24,
    )
    assets = AssetPrompts(
        player="A small cartoon character with a red cap, running pose",
        coin="A shiny gold coin with a star symbol",
        platform="A flat brown platform with grass on top",
        obstacle="A spiky red hazard block",
        background="A bright blue sky with fluffy clouds and distant hills",
    )
    return DesignSpec(
        genre="platformer",
        palette=palette,
        hud=hud,
        typography=typography,
        assets=assets,
    )

def validate_design_spec(spec: DesignSpec) -> bool:
    """Validate that the design spec has all required fields and non-empty strings."""
    # Basic validation: all fields present and non-empty
    if not spec.genre:
        return False
    for attr in ["palette", "hud", "typography", "assets"]:
        if not getattr(spec, attr):
            return False
    # Check palette colors are hex strings
    for color in [spec.palette.background, spec.palette.primary, spec.palette.secondary,
                  spec.palette.accent, spec.palette.text, spec.palette.obstacle,
                  spec.palette.coin, spec.palette.platform]:
        if not color.startswith("#") or len(color) != 7:
            return False
    # Check HUD positions are tuples of two numbers
    for pos in [spec.hud.score_position, spec.hud.lives_position, spec.hud.timer_position]:
        if not isinstance(pos, tuple) or len(pos) != 2 or not all(isinstance(v, (int, float)) for v in pos):
            return False
    # Check font sizes are positive ints
    for size in [spec.hud.font_size, spec.typography.title_size, spec.typography.subtitle_size,
                 spec.typography.body_size, spec.typography.hud_size]:
        if not isinstance(size, int) or size <= 0:
            return False
    # Check asset prompts are non-empty strings
    for prompt in [spec.assets.player, spec.assets.coin, spec.assets.platform,
                   spec.assets.obstacle, spec.assets.background]:
        if not isinstance(prompt, str) or not prompt.strip():
            return False
    return True