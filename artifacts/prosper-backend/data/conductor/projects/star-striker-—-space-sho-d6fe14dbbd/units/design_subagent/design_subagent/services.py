from .models import ColorPalette, HUDLayout, Typography, AssetPrompt, DesignSpec

def generate_design_spec(genre: str) -> DesignSpec:
    """Generate a design spec for a given genre."""
    genre = genre.strip().lower()
    if genre == "space shooter":
        palette = ColorPalette(
            primary="#00bfff",  # deep sky blue
            secondary="#ff4500",  # orange red
            accent="#ffff00",  # yellow
            background="#000000",  # black
            text="#ffffff"  # white
        )
        hud = HUDLayout(
            score_position="top-left",
            health_position="bottom-left",
            ammo_position="bottom-right",
            minimap_position="top-right"
        )
        typography = Typography(
            font_family="Orbitron, sans-serif",
            base_size=16,
            heading_size=32,
            weight="bold"
        )
        asset_prompts = [
            AssetPrompt(
                kind="spaceship",
                prompt="A sleek futuristic spaceship, top-down view, glowing engines, detailed, sci-fi",
                style="digital art"
            ),
            AssetPrompt(
                kind="enemy",
                prompt="A menacing alien enemy ship, top-down view, red accents, aggressive design",
                style="digital art"
            ),
            AssetPrompt(
                kind="asteroid",
                prompt="A rocky asteroid, irregular shape, craters, space background",
                style="digital art"
            )
        ]
        return DesignSpec(
            genre=genre,
            palette=palette,
            hud=hud,
            typography=typography,
            asset_prompts=asset_prompts
        )
    else:
        # Fallback generic
        palette = ColorPalette("#333333", "#666666", "#999999", "#111111", "#eeeeee")
        hud = HUDLayout("top-left", "bottom-left", "bottom-right")
        typography = Typography("Arial, sans-serif", 14, 24, "normal")
        asset_prompts = []
        return DesignSpec(genre, palette, hud, typography, asset_prompts)

def generate_asset_prompt(kind: str, genre: str) -> AssetPrompt:
    """Generate a single asset prompt for a given kind and genre."""
    prompts = {
        "spaceship": "A {genre} spaceship, top-down view, detailed",
        "enemy": "A {genre} enemy ship, top-down view, menacing",
        "asteroid": "A {genre} asteroid, rocky, space background"
    }
    if kind not in prompts:
        raise ValueError(f"Unknown asset kind: {kind}")
    prompt = prompts[kind].format(genre=genre)
    return AssetPrompt(kind=kind, prompt=prompt, style="digital art")