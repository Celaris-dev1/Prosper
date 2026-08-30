class ColorPalette:
    def __init__(self, primary, secondary, background):
        self.primary = primary
        self.secondary = secondary
        self.background = background

class HUDLayout:
    def __init__(self, layout_type, font_size, padding):
        self.layout_type = layout_type
        self.font_size = font_size
        self.padding = padding

class Typography:
    def __init__(self, font_family, font_size, line_height):
        self.font_family = font_family
        self.font_size = font_size
        self.line_height = line_height