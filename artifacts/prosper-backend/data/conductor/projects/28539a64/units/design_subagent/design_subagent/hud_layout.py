"""
HUD layout definitions for the game.
"""

from typing import Dict, Any

def get_hud_layout(screen_width: int = 1920, screen_height: int = 1080) -> Dict[str, Any]:
    """
    Return HUD element positions based on screen dimensions.
    Positions are given as (x, y) coordinates (top-left origin).
    """
    margin = 20
    hud_width = 300
    hud_height = 80

    return {
        "health_bar": {
            "x": margin,
            "y": margin,
            "width": 200,
            "height": 20,
        },
        "ammo_counter": {
            "x": margin,
            "y": margin + 30,
            "width": 100,
            "height": 20,
        },
        "minimap": {
            "x": screen_width - margin - 200,
            "y": margin,
            "width": 200,
            "height": 200,
        },
        "chat": {
            "x": margin,
            "y": screen_height - margin - 150,
            "width": 400,
            "height": 150,
        },
        "scoreboard": {
            "x": screen_width - margin - 300,
            "y": screen_height - margin - 200,
            "width": 300,
            "height": 200,
        },
        "crosshair": {
            "x": screen_width // 2,
            "y": screen_height // 2,
            "size": 20,
        },
        "interaction_prompt": {
            "x": screen_width // 2,
            "y": screen_height // 2 + 50,
            "width": 200,
            "height": 30,
        },
        "kill_feed": {
            "x": screen_width // 2 - 150,
            "y": margin,
            "width": 300,
            "height": 100,
        },
        "objective_marker": {
            "x": screen_width // 2,
            "y": screen_height // 2 - 100,
            "size": 30,
        },
    }