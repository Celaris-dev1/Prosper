from .models import ColorPalette, HUDLayout, Typography, Genre

class DesignSubagentService:
    def generate_color_palette(self, genre: Genre) -> ColorPalette:
        # Example implementation, adjust based on actual design rules
        palettes = {
            Genre.SCIENCE_FICTION: ColorPalette("blue", "silver", "black", Genre.SCIENCE_FICTION),
            Genre.FANTASY: ColorPalette("purple", "gold", "dark_gray", Genre.FANTASY),
            Genre.REALISTIC: ColorPalette("earth_tone", "gray", "light_gray", Genre.REALISTIC)
        }
        return palettes.get(genre, ColorPalette("default", "default", "default", Genre.SCIENCE_FICTION))

    def configure_hud_layout(self, color_palette: ColorPalette, layout_style: str = "standard") -> HUDLayout:
        return HUDLayout(layout_style, 14, color_palette)

    def select_typography(self, genre: Genre) -> Typography:
        # Simplified example
        if genre == Genre.SCIENCE_FICTION:
            return Typography("Arial", [12, 14, 16])
        elif genre == Genre.FANTASY:
            return Typography("Comic Sans", [13, 15, 17])
        else:
            return Typography("Times New Roman", [12, 14, 16])