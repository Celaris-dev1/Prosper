import json
import os
import tempfile

class Storage:
    """Simple localStorage-like persistence using a JSON file."""
    def __init__(self, filepath=None):
        self.filepath = filepath or os.path.join(tempfile.gettempdir(), "snake_eater_storage.json")
        self._data = self._load()

    def _load(self):
        try:
            with open(self.filepath, "r") as f:
                return json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            return {}

    def _save(self):
        with open(self.filepath, "w") as f:
            json.dump(self._data, f)

    def get(self, key, default=None):
        return self._data.get(key, default)

    def set(self, key, value):
        self._data[key] = value
        self._save()


class MainMenu:
    """Main entry point for the main menu system."""
    def __init__(self, storage=None):
        self.storage = storage or Storage()
        self.scene = Scene(storage=self.storage)
        self.running = False

    def start(self):
        """Start the main menu loop (blocking in a real app)."""
        self.running = True
        while self.running:
            # In a real client, this would be an event loop.
            # For this unit, we expose handle_input for external calls.
            pass

    def stop(self):
        """Stop the main menu loop."""
        self.running = False

    def handle_input(self, event):
        """Process a user input event. Returns True if the game should start."""
        return self.scene.handle_input(event)

    def render(self):
        """Return the current scene as a string (e.g., HTML)."""
        return self.scene.render()