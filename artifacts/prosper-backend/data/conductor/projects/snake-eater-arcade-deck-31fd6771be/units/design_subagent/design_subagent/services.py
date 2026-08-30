from .models import Genre, DesignSpec, ColorPalette, HUDLayout, Typography, AssetPrompt

_DESIGN_SPECS = {
    Genre.ARCADE: DesignSpec(
        genre=Genre.ARCADE,
        palette=ColorPalette(
            primary="#FF6B35",
            secondary="#FFD166",
            accent="#06D6A0",
            background="#073B4C",
            text="#FFFFFF"
        ),
        hud=HUDLayout(
            top_left="Score",
            top_right="High Score",
            bottom_left="Lives",
            bottom_right="Level",
            center="Pause"
        ),
        typography=Typography(
            font_family="Press Start 2P",
            font_size=16,
            font_weight="bold"
        ),
        asset_prompts=AssetPrompt(
            background="Retro arcade grid with neon glow",
            player="Pixelated snake with gradient scales",
            enemy="Blocky maze walls with neon edges",
            powerup="Glowing orb with star icon"
        )
    ),
    Genre.PUZZLE: DesignSpec(
        genre=Genre.PUZZLE,
        palette=ColorPalette(
            primary="#4A90E2",
            secondary="#50E3C2",
            accent="#F5A623",
            background="#2C3E50",
            text="#FFFFFF"
        ),
        hud=HUDLayout(
            top_left="Moves",
            top_right="Time",
            bottom_left="Hints",
            bottom_right="Level",
            center="Menu"
        ),
        typography=Typography(
            font_family="Roboto",
            font_size=18,
            font_weight="normal"
        ),
        asset_prompts=AssetPrompt(
            background="Clean minimal gradient",
            player="Simple geometric shape",
            enemy="Puzzle pieces",
            powerup="Lightbulb icon"
        )
    ),
    Genre.RPG: DesignSpec(
        genre=Genre.RPG,
        palette=ColorPalette(
            primary="#8E44AD",
            secondary="#3498DB",
            accent="#E74C3C",
            background="#1A1A2E",
            text="#F5F5F5"
        ),
        hud=HUDLayout(
            top_left="Health",
            top_right="Mana",
            bottom_left="Inventory",
            bottom_right="Quest",
            center="Map"
        ),
        typography=Typography(
            font_family="Cinzel",
            font_size=20,
            font_weight="bold"
        ),
        asset_prompts=AssetPrompt(
            background="Fantasy landscape with mystical aura",
            player="Hero character with armor",
            enemy="Dragon or monster",
            powerup="Magic scroll"
        )
    ),
    Genre.SHOOTER: DesignSpec(
        genre=Genre.SHOOTER,
        palette=ColorPalette(
            primary="#E74C3C",
            secondary="#F1C40F",
            accent="#2ECC71",
            background="#2C3E50",
            text="#ECF0F1"
        ),
        hud=HUDLayout(
            top_left="Ammo",
            top_right="Health",
            bottom_left="Weapon",
            bottom_right="Kills",
            center="Crosshair"
        ),
        typography=Typography(
            font_family="Orbitron",
            font_size=14,
            font_weight="bold"
        ),
        asset_prompts=AssetPrompt(
            background="Futuristic battlefield with neon lights",
            player="Soldier with futuristic armor",
            enemy="Alien or robot",
            powerup="Shield icon"
        )
    )
}

def get_design_spec(genre: Genre) -> DesignSpec:
    """Return the design specification for the given genre."""
    if genre not in _DESIGN_SPECS:
        raise ValueError(f"Unsupported genre: {genre}")
    return _DESIGN_SPECS[genre]