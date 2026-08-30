class ColorPalette:
    def __init__(self, primary, secondary, background):
        self.primary = primary
        self.secondary = secondary
        self.background = background

class HUDLayout:
    def __init__(self, score_position, health_position, font_size):
        self.score_position = score_position
        self.health_position = health_position
        self.font_size = font_size

class Typography:
    def __init__(self, font_family, font_size, color):
        self.font_family = font_family
        self.font_size = font_size
        self.color = color