class ColorPalette:
    def __init__(self, primary, secondary, background):
        self.primary = primary
        self.secondary = secondary
        self.background = background

    @classmethod
    def default_space_blaster(cls):
        return cls("#3498db", "#f1c40f", "#2c3e50")

class HUDLayout:
    def __init__(self, score_font, health_font, font_size):
        self.score_font = score_font
        self.health_font = health_font
        self.font_size = font_size

    @classmethod
    def standard_hud(cls):
        return cls("Arial", "Arial Bold", 24)

class Typography:
    def __init__(self, font_family, font_size, color):
        self.font_family = font_family
        self.font_size = font_size
        self.color = color

    @classmethod
    def title_typography(cls):
        return cls("Courier New", 36, "#ffffff")