from .models import DesignSpec, ColorPalette, HUDLayout, Typography, AssetPrompts

DESIGN_SPECS = {
    "fantasy": DesignSpec(
        genre="fantasy",
        color_palette=ColorPalette(
            primary="#7B2D8E",
            secondary="#D4A017",
            accent="#2E8B57",
            background="#1A1A2E",
            text="#F5F5DC"
        ),
        hud_layout=HUDLayout(
            top_bar={"position": "top", "height": 60, "elements": ["health", "mana", "gold"]},
            bottom_bar={"position": "bottom", "height": 80, "elements": ["hotbar", "inventory", "map"]},
            left_panel={"position": "left", "width": 200, "elements": ["quests", "party"]},
            right_panel={"position": "right", "width": 200, "elements": ["chat", "minimap"]}
        ),
        typography=Typography(
            font_family="MedievalSharp",
            base_size=16,
            heading_size=32,
            subheading_size=24
        ),
        asset_prompts=AssetPrompts(
            character="Fantasy hero with ornate armor and glowing sword",
            environment="Enchanted forest with ancient ruins and magical flora",
            ui="Ornate UI with gold trim and parchment textures"
        )
    ),
    "sci-fi": DesignSpec(
        genre="sci-fi",
        color_palette=ColorPalette(
            primary="#00FFFF",
            secondary="#FF00FF",
            accent="#00FF00",
            background="#0D0D0D",
            text="#FFFFFF"
        ),
        hud_layout=HUDLayout(
            top_bar={"position": "top", "height": 50, "elements": ["shield", "energy", "credits"]},
            bottom_bar={"position": "bottom", "height": 70, "elements": ["weapons", "items", "map"]},
            left_panel={"position": "left", "width": 180, "elements": ["missions", "crew"]},
            right_panel={"position": "right", "width": 180, "elements": ["comms", "scanner"]}
        ),
        typography=Typography(
            font_family="Orbitron",
            base_size=14,
            heading_size=28,
            subheading_size=20
        ),
        asset_prompts=AssetPrompts(
            character="Space marine with sleek exosuit and plasma rifle",
            environment="Futuristic space station with neon lights and holograms",
            ui="Sleek UI with holographic elements and neon accents"
        )
    ),
    "horror": DesignSpec(
        genre="horror",
        color_palette=ColorPalette(
            primary="#8B0000",
            secondary="#2F4F4F",
            accent="#FF4500",
            background="#000000",
            text="#C0C0C0"
        ),
        hud_layout=HUDLayout(
            top_bar={"position": "top", "height": 40, "elements": ["sanity", "health"]},
            bottom_bar={"position": "bottom", "height": 60, "elements": ["inventory", "map"]},
            left_panel={"position": "left", "width": 150, "elements": ["notes", "clues"]},
            right_panel={"position": "right", "width": 150, "elements": ["journal", "audio"]}
        ),
        typography=Typography(
            font_family="Creepster",
            base_size=18,
            heading_size=36,
            subheading_size=28
        ),
        asset_prompts=AssetPrompts(
            character="Terrifying monster with twisted limbs and glowing eyes",
            environment="Abandoned asylum with flickering lights and bloodstains",
            ui="Gritty UI with rusted metal and dark shadows"
        )
    ),
    "cyberpunk": DesignSpec(
        genre="cyberpunk",
        color_palette=ColorPalette(
            primary="#FF00FF",
            secondary="#00FFFF",
            accent="#FFFF00",
            background="#1A1A2E",
            text="#00FF00"
        ),
        hud_layout=HUDLayout(
            top_bar={"position": "top", "height": 50, "elements": ["hack", "credits", "wanted"]},
            bottom_bar={"position": "bottom", "height": 70, "elements": ["weapons", "augments", "map"]},
            left_panel={"position": "left", "width": 200, "elements": ["missions", "contacts"]},
            right_panel={"position": "right", "width": 200, "elements": ["net", "inventory"]}
        ),
        typography=Typography(
            font_family="Share Tech Mono",
            base_size=16,
            heading_size=30,
            subheading_size=22
        ),
        asset_prompts=AssetPrompts(
            character="Cyberpunk hacker with neon tattoos and cybernetic implants",
            environment="Rain-soaked neon city with flying cars and holographic ads",
            ui="Glitchy UI with neon borders and digital distortion"
        )
    ),
    "medieval": DesignSpec(
        genre="medieval",
        color_palette=ColorPalette(
            primary="#8B4513",
            secondary="#DAA520",
            accent="#556B2F",
            background="#2F1B0E",
            text="#F5DEB3"
        ),
        hud_layout=HUDLayout(
            top_bar={"position": "top", "height": 50, "elements": ["health", "stamina", "gold"]},
            bottom_bar={"position": "bottom", "height": 70, "elements": ["hotbar", "inventory", "map"]},
            left_panel={"position": "left", "width": 180, "elements": ["quests", "skills"]},
            right_panel={"position": "right", "width": 180, "elements": ["chat", "reputation"]}
        ),
        typography=Typography(
            font_family="Cinzel",
            base_size=16,
            heading_size=32,
            subheading_size=24
        ),
        asset_prompts=AssetPrompts(
            character="Knight in shining armor with heraldic shield",
            environment="Medieval castle with stone walls and banners",
            ui="Rustic UI with leather and iron accents"
        )
    )
}

def get_design_spec(genre: str) -> DesignSpec:
    return DESIGN_SPECS.get(genre.lower())