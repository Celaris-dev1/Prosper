class ColorPalette:
    def __init__(self, primary, secondary, background):
        self.primary = primary
        self.secondary = secondary
        self.background = background

class HUDLayout:
    def __init__(self, layout_type, font_size, visibility):
        self.layout_type = layout_type
        self.font_size = font_size
        self.visibility = visibility

class Typography:
    def __init__(self, font_family, size, color):
        self.font_family = font_family
        self.size = size
        self.color = color