from .models import DesignSpec, ColorPalette, HUDLayout, Typography, AssetPrompt

class DesignService:
    _specs = {
        "space_shooter": DesignSpec(
            genre="space_shooter",
            palette=ColorPalette(
                primary="#00ffcc",
                secondary="#ff6600",
                accent="#ffff00",
                background="#000022",
                text="#ffffff"
            ),
            hud=HUDLayout(
                health_bar_position="bottom_left",
                score_position="top_right",
                ammo_position="bottom_right",
                minimap_position="top_left"
            ),
            typography=Typography(
                font_family="Orbitron",
                font_size=16,
                heading_size=24
            ),
            asset_prompts=AssetPrompt(
                ship_prompt="Top-down spaceship, sleek, futuristic, neon accents",
                enemy_prompt="Hostile alien fighter, red glow, aggressive design",
                asteroid_prompt="Rough asteroid, gray with craters, space debris",
                background_prompt="Deep space, stars, nebula, dark blue and purple"
            )
        ),
        "fantasy_rpg": DesignSpec(
            genre="fantasy_rpg",
            palette=ColorPalette(
                primary="#c0a060",
                secondary="#8b0000",
                accent="#00ff00",
                background="#1a1a2e",
                text="#f0e6d2"
            ),
            hud=HUDLayout(
                health_bar_position="bottom_center",
                score_position="top_left",
                ammo_position="none",
                minimap_position="top_right"
            ),
            typography=Typography(
                font_family="MedievalSharp",
                font_size=14,
                heading_size=22
            ),
            asset_prompts=AssetPrompt(
                ship_prompt="Fantasy hero, medieval armor, sword and shield",
                enemy_prompt="Goblin, green skin, crude weapon",
                asteroid_prompt="Treasure chest, wooden, gold trim",
                background_prompt="Enchanted forest, ancient ruins, magical aura"
            )
        )
    }

    @classmethod
    def get_design_spec(cls, genre: str) -> DesignSpec:
        if genre not in cls._specs:
            raise ValueError(f"Unsupported genre: {genre}")
        return cls._specs[genre]