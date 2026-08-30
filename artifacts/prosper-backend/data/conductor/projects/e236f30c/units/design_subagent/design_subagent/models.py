class ColorPalette:
    def __init__(self, primary, secondary, background):
        self.primary = primary
        self.secondary = secondary
        self.background = background

    @classmethod
    def sci_fi_default(cls):
        return cls("#3498db", "#2ecc71", "#2f4f4f")

class HUDLayout:
    def __init__(self, layout_type, font_size, margin):
        self.layout_type = layout_type
        self.font_size = font_size
        self.margin = margin

    @classmethod
    def arcade_style(cls):
        return cls("fullscreen", 24, 10)

class Typography:
    def __init__(self, font_family, font_sizes):
        self.font_family = font_family
        self.font_sizes = font_sizes

    @classmethod
    def game_typography(cls):
        return cls("Arial", {"title": 36, "body": 18})