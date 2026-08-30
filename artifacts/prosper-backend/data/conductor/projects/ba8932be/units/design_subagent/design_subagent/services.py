from .models import ColorPalette, HUDLayout, Typography, AssetPrompts

class DesignService:
    def __init__(self, genre):
        self.genre = genre
        self.color_palette = ColorPalette(genre)
        self.hud_layout = HUDLayout(genre)
        self.typography = Typography(genre)
        self.asset_prompts = AssetPrompts(genre)
    
    def get_design_elements(self):
        return {
            "color_palette": self.color_palette.get_palette(),
            "hud_layout": self.hud_layout.get_layout(),
            "typography": self.typography.get_font(),
            "asset_prompt": self.asset_prompts.get_prompt()
        }