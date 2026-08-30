class ColorPalette:
    def __init__(self, primary, secondary, background):
        self.primary = primary
        self.secondary = secondary
        self.background = background

    @classmethod
    def default_crb(cls):
        return cls("#FFD700", "#008000", "#FFFFFF")

class HUDLayout:
    def __init__(self, coin_counter_pos, finish_line_pos):
        self.coin_counter_pos = coin_counter_pos
        self.finish_line_pos = finish_line_pos

    @classmethod
    def standard_crb(cls):
        return cls((10, 10), (300, 20))

class Typography:
    def __init__(self, font_family, font_sizes):
        self.font_family = font_family
        self.font_sizes = font_sizes

    @classmethod
    def game_typography(cls):
        return cls("Arial", {"title": 24, "body": 18})