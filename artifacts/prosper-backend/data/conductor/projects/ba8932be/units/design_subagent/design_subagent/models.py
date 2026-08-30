class ColorPalette:
    def __init__(self, genre):
        self.genre = genre
        self.palettes = {
            "sci-fi": ["#FF69B4", "#33CC33", "#6666FF"],
            "fantasy": ["#FFD700", "#008000", "#800080"],
            # Add more genres and palettes as needed
        }
    
    def get_palette(self):
        return self.palettes.get(self.genre, ["#FFFFFF", "#000000", "#808080"])

class HUDLayout:
    def __init__(self, genre):
        self.genre = genre
        self.layouts = {
            "sci-fi": "fullscreen",
            "fantasy": "windowed",
            # Add more genres and layouts as needed
        }
    
    def get_layout(self):
        return self.layouts.get(self.genre, "fullscreen")

class Typography:
    def __init__(self, genre):
        self.genre = genre
        self.fonts = {
            "sci-fi": "Arial",
            "fantasy": "Times New Roman",
            # Add more genres and fonts as needed
        }
    
    def get_font(self):
        return self.fonts.get(self.genre, "Arial")

class AssetPrompts:
    def __init__(self, genre):
        self.genre = genre
        self.prompts = {
            "sci-fi": "Generate a futuristic cityscape.",
            "fantasy": "Generate a medieval castle.",
            # Add more genres and prompts as needed
        }
    
    def get_prompt(self):
        return self.prompts.get(self.genre, "Generate a generic landscape.")