from .models import ColorPalette, HUDLayout, Typography

class DesignService:
    @staticmethod
    def generate_design_package():
        palette = ColorPalette.space_defender_default()
        layout = HUDLayout.retro_arcade()
        title_typography = Typography.game_title()
        return {
            "color_palette": palette.__dict__,
            "hud_layout": layout.__dict__,
            "title_typography": title_typography.__dict__
        }