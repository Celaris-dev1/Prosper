class ColorPalette:
    def __init__(self, name, primary, secondary, background):
        self.name = name
        self.primary = primary
        self.secondary = secondary
        self.background = background

    def to_dict(self):
        return {
            "name": self.name,
            "primary": self.primary,
            "secondary": self.secondary,
            "background": self.background
        }

class HUDLayout:
    def __init__(self, layout_name, health_bar_position, score_position):
        self.layout_name = layout_name
        self.health_bar_position = health_bar_position
        self.score_position = score_position

    def to_dict(self):
        return {
            "layout_name": self.layout_name,
            "health_bar_position": self.health_bar_position,
            "score_position": self.score_position
        }

class Typography:
    def __init__(self, font_family, font_size, color):
        self.font_family = font_family
        self.font_size = font_size
        self.color = color

    def to_dict(self):
        return {
            "font_family": self.font_family,
            "font_size": self.font_size,
            "color": self.color
        }