from .models import ColorPalette, HUDLayout, Typography

class DesignService:
    @staticmethod
    def generate_design_package(genre="cave_mining"):
        return {
            "color_palette": ColorPalette.genre_aware(genre),
            "hud_layout": HUDLayout.default(),
            "typography": Typography.standard()
        }