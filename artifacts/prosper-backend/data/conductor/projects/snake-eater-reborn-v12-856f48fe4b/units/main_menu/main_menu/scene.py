from .button_config import ButtonConfig
from .input_handler import InputHandler

class Scene:
    """Represents the main menu scene."""
    def __init__(self, storage=None):
        self.title = "Snake Eater Reborn"
        self.instructions = "Use arrow keys to move. Eat food to grow. Avoid walls and yourself."
        self.button_config = ButtonConfig(
            id="play",
            text="Play",
            x=100,
            y=200,
            width=200,
            height=50
        )
        self.input_handler = InputHandler(button_config=self.button_config)
        self.storage = storage
        self.sound_enabled = self._load_sound_setting()

    def _load_sound_setting(self):
        if self.storage:
            return self.storage.get("sound_enabled", True)
        return True

    def toggle_sound(self):
        """Toggle sound on/off and persist the setting."""
        self.sound_enabled = not self.sound_enabled
        if self.storage:
            self.storage.set("sound_enabled", self.sound_enabled)

    def handle_input(self, event):
        """Route an input event to the input handler."""
        if event.get("type") == "click":
            return self.input_handler.handle_click(event.get("x"), event.get("y"))
        elif event.get("type") == "key":
            return self.input_handler.handle_key(event.get("key"))
        return False

    def render(self):
        """Render the scene as an HTML string."""
        sound_status = "ON" if self.sound_enabled else "OFF"
        return f"""
        <div id="main-menu">
            <h1>{self.title}</h1>
            <p>{self.instructions}</p>
            <button id="{self.button_config.id}" style="left:{self.button_config.x}px; top:{self.button_config.y}px; width:{self.button_config.width}px; height:{self.button_config.height}px;">{self.button_config.text}</button>
            <button id="sound-toggle">Sound: {sound_status}</button>
        </div>
        """