class ColorPalette:
    def __init__(self, primary, secondary, background):
        self.primary = primary
        self.secondary = secondary
        self.background = background

    @classmethod
    def genre_aware(cls, genre="cave_mining"):
        if genre == "cave_mining":
            return cls("#2F4F4F", "#6495ED", "#000000")
        else:
            raise NotImplementedError("Only 'cave_mining' genre supported")

class HUDLayout:
    def __init__(self, health_bar_position, energy_bar_position, score_position):
        self.health_bar_position = health_bar_position
        self.energy_bar_position = energy_bar_position
        self.score_position = score_position

    @classmethod
    def default(cls):
        return cls("top-left", "top-right", "bottom-right")

class Typography:
    def __init__(self, font_family, font_sizes):
        self.font_family = font_family
        self.font_sizes = font_sizes

    @classmethod
    def standard(cls):
        return cls("Arial", {"title": 24, "body": 12})