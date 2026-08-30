"""
Design data for the space MMO.
Centralized design tokens consumed by all downstream systems.
"""

# Color palette for the game's genre (space sci-fi)
DESIGN_PALETTE = {
    "primary": {
        "space_blue": "#0B0C10",
        "nebula_purple": "#1F2833",
        "star_gold": "#F3E5AB",
        "hud_cyan": "#45A29E",
        "danger_red": "#C5C6C7",
        "success_green": "#6FCF97"
    },
    "secondary": {
        "deep_space": "#000000",
        "distant_star": "#FFFFFF",
        "asteroid_gray": "#666666",
        "plasma_orange": "#FF6B35"
    },
    "accents": {
        "warp_green": "#00FFAA",
        "shield_blue": "#00AAFF",
        "engine_red": "#FF0044"
    }
}

# HUD layout specifications (screen-relative coordinates)
HUD_LAYOUT = {
    "top_bar": {
        "height": "60px",
        "background": "rgba(11,12,16,0.8)",
        "elements": ["ship_status", "location", "time"]
    },
    "bottom_bar": {
        "height": "80px",
        "background": "rgba(11,12,16,0.8)",
        "elements": ["chat", "inventory", "system_menu"]
    },
    "left_panel": {
        "width": "240px",
        "background": "rgba(31,40,51,0.6)",
        "elements": ["radar", "missions", "faction"]
    },
    "right_panel": {
        "width": "200px",
        "background": "rgba(31,40,51,0.6)",
        "elements": ["target_info", "cargo", "skills"]
    },
    "center_view": {
        "type": "fullscreen",
        "background": "transparent"
    }
}

# Typography system
TYPOGRAPHY = {
    "font_family": "'Orbitron', 'Rajdhani', sans-serif",
    "base_size": "16px",
    "scale": {
        "small": "12px",
        "normal": "16px",
        "medium": "20px",
        "large": "28px",
        "hud_title": "24px",
        "hud_subtitle": "18px"
    },
    "weights": {
        "regular": 400,
        "medium": 500,
        "bold": 700
    },
    "colors": {
        "primary_text": "#FFFFFF",
        "secondary_text": "#C5C6C7",
        "hud_highlight": "#45A29E",
        "warning": "#FF6B35",
        "error": "#FF0044"
    }
}

# Asset prompts for procedural generation
ASSET_PROMPTS = {
    "ship": [
        "sleek interstellar fighter with glowing cyan thrusters",
        "bulky cargo freighter with rusted hull and orange warning stripes",
        "stealth corvette with angular dark panels and minimal reflections"
    ],
    "station": [
        "orbital trading post with rotating ring and docking bays",
        "military outpost with heavy armor and turrets",
        "abandoned research station with flickering lights and cracked hull"
    ],
    "planet": [
        "desert planet with red dunes and twin moons",
        "ice giant with swirling blue storms and metallic rings",
        "earth-like world with green continents and white clouds"
    ],
    "nebula": [
        "vibrant purple and blue nebula with dense star clusters",
        "dark dust cloud with faint orange glow and hidden protostars",
        "green and teal nebula with ethereal filaments"
    ]
}

def get_asset_prompts(asset_type: str):
    """Return asset prompts for a given type, or raise KeyError."""
    if asset_type not in ASSET_PROMPTS:
        raise KeyError(f"Unknown asset type: {asset_type}")
    return ASSET_PROMPTS[asset_type]