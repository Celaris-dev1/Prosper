class ColorPalette:
    def __init__(self, primary, secondary, background):
        self.primary = primary
        self.secondary = secondary
        self.background = background

    @classmethod
    def space_defender_default(cls):
        return cls("#3498db", "#2ecc71", "#2c3e50")

class HUDLayout:
    def __init__(self, font_size, font_family, layout_style):
        self.font_size = font_size
        self.font_family = font_family
        self.layout_style = layout_style

    @classmethod
    def retro_arcade(cls):
        return cls(24, "Arial", "classic")

class Typography:
    def __init__(self, font, size, color):
        self.font = font
        self.size = size
        self.color = color

    @classmethod
    def game_title(cls):
        return cls("Comic Sans MS", 48, "#ffffff")