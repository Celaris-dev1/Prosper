class ButtonConfig:
    """Configuration for a menu button."""
    def __init__(self, id, text, x, y, width, height):
        self.id = id
        self.text = text
        self.x = x
        self.y = y
        self.width = width
        self.height = height

    def validate(self):
        """Validate that the button configuration is complete and usable."""
        return bool(self.id and self.text and self.width > 0 and self.height > 0)

    def to_dict(self):
        """Return a dictionary representation of the config."""
        return {
            "id": self.id,
            "text": self.text,
            "x": self.x,
            "y": self.y,
            "width": self.width,
            "height": self.height
        }