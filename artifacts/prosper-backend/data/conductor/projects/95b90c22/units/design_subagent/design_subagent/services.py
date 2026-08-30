from .models import ColorPalette, HUDLayout, Typography

def generate_asset_prompts(game_genre):
    if game_genre == "retro":
        return {
            "color_palette": ColorPalette("Retro", "#FF69B4", "#33CC33", "#000000").to_dict(),
            "hud_layout": HUDLayout("Classic", "top-left", "top-right").to_dict(),
            "typography": Typography("Arial", 24, "#FFFFFF").to_dict(),
            "asset_prompts": [
                "Create a retro-style spaceship with neon lights",
                "Design power-ups with a pixel art style"
            ]
        }
    elif game_genre == "futuristic":
        return {
            "color_palette": ColorPalette("Futuristic", "#008000", "#0000FF", "#CCCCCC").to_dict(),
            "hud_layout": HUDLayout("Modern", "bottom-left", "bottom-right").to_dict(),
            "typography": Typography("Calibri", 26, "#000000").to_dict(),
            "asset_prompts": [
                "Create a futuristic spaceship with sleek lines and glow effects",
                "Design holographic power-ups"
            ]
        }
    else:
        raise ValueError("Unsupported game genre for asset prompts")