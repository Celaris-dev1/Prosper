"""
Design Subagent for Snake Micro.
Provides genre-aware visual design decisions: color palette, typography,
HUD layout, and asset prompts. All outputs are deterministic and pure.
"""

from typing import Dict, List

class DesignSubagent:
    """
    Encapsulates all design decisions for the Snake Micro game.
    """

    @staticmethod
    def get_palette() -> Dict[str, str]:
        """
        Return a neon/retro arcade palette suitable for a snake game.
        Colors are hex strings.
        """
        return {
            "background": "#0f0f23",      # deep space blue
            "snake_head": "#00ff9f",      # neon green
            "snake_body": "#00cc6a",      # darker green
            "food": "#ff2e63",            # hot pink/red
            "wall": "#4a4a6a",            # muted purple
            "text_primary": "#ffffff",    # white
            "text_secondary": "#8a8aaa",  # light gray-blue
            "hud_background": "#1a1a2e",  # slightly lighter than bg
            "game_over_overlay": "#000000aa"  # semi-transparent black
        }

    @staticmethod
    def get_typography() -> Dict[str, Dict[str, str]]:
        """
        Return font choices for headings, body, and HUD.
        Uses common web-safe fonts with fallback.
        """
        return {
            "heading": {
                "family": "'Press Start 2P', 'Courier New', monospace",
                "size": "24px",
                "weight": "bold"
            },
            "body": {
                "family": "'Roboto Mono', 'Courier New', monospace",
                "size": "14px",
                "weight": "normal"
            },
            "hud": {
                "family": "'Press Start 2P', 'Courier New', monospace",
                "size": "12px",
                "weight": "normal"
            }
        }

    @staticmethod
    def get_hud_layout() -> Dict[str, Dict[str, object]]:
        """
        Return HUD layout specs: score display, game over overlay, and
        control hints. Coordinates are percentages of screen size.
        """
        return {
            "score": {
                "position": "top-left",
                "x": 10,   # percent
                "y": 10,   # percent
                "font": "hud",
                "format": "SCORE: {score}"
            },
            "high_score": {
                "position": "top-right",
                "x": 80,
                "y": 10,
                "font": "hud",
                "format": "HI: {high_score}"
            },
            "game_over_overlay": {
                "position": "center",
                "background": "game_over_overlay",
                "text": "GAME OVER\nFINAL SCORE: {score}\nPRESS ENTER TO RESTART",
                "font": "heading"
            },
            "controls_hint": {
                "position": "bottom-center",
                "x": 50,
                "y": 90,
                "font": "body",
                "text": "ARROWS/WASD TO MOVE"
            }
        }

    @staticmethod
    def get_asset_prompts() -> List[Dict[str, str]]:
        """
        Return prompts for generating game assets (sprites, tiles).
        Each dict has 'id', 'type', and 'prompt' fields.
        """
        return [
            {
                "id": "snake_head",
                "type": "sprite",
                "prompt": "16x16 pixel art snake head, neon green with dark eyes, facing right, transparent background"
            },
            {
                "id": "snake_body",
                "type": "sprite",
                "prompt": "16x16 pixel art snake body segment, neon green with darker outline, transparent background"
            },
            {
                "id": "food",
                "type": "sprite",
                "prompt": "16x16 pixel art apple, hot pink/red with small leaf, transparent background"
            },
            {
                "id": "wall",
                "type": "tile",
                "prompt": "16x16 pixel art brick wall, muted purple tones, seamless tile"
            },
            {
                "id": "background",
                "type": "tile",
                "prompt": "16x16 pixel art dark space background with subtle stars, deep blue, seamless tile"
            }
        ]


# Usage example:
if __name__ == "__main__":
    subagent = DesignSubagent()
    palette = subagent.get_palette()
    typography = subagent.get_typography()
    hud = subagent.get_hud_layout()
    assets = subagent.get_asset_prompts()

    print("Palette:", palette)
    print("Typography:", typography)
    print("HUD Layout:", hud)
    print("Asset Prompts:", assets)