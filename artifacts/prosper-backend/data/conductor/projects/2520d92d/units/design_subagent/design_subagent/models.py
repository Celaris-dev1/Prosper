class ColorPalette:
    def __init__(self, primary, secondary, background):
        self.primary = primary
        self.secondary = secondary
        self.background = background

    @classmethod
    def default_cogame(cls):
        return cls("#3498db", "#f1c40f", "#2c3e50")

class HUDLayout:
    def __init__(self, font_size, margin, layout_style):
        self.font_size = font_size
        self.margin = margin
        self.layout_style = layout_style

    @classmethod
    def standard_cogame(cls):
        return cls(24, 10, "horizontal")

class Typography:
    def __init__(self, font_family, font_color, shadow):
        self.font_family = font_family
        self.font_color = font_color
        self.shadow = shadow

    @classmethod
    def game_default(cls):
        return cls("Arial", "#ffffff", True)