class InputHandler:
    """Maps keyboard keys to game actions and tracks pressed state."""
    def __init__(self):
        self.key_map = {
            'forward': 'w',
            'backward': 's',
            'left': 'a',
            'right': 'd',
            'turn_left': 'q',
            'turn_right': 'e',
            'boost': 'shift',
        }
        self.pressed_keys = set()

    def set_key(self, action, key):
        """Rebind a key for an action."""
        if action not in self.key_map:
            raise ValueError(f"Unknown action: {action}")
        self.key_map[action] = key

    def press_key(self, key):
        """Mark a key as pressed."""
        self.pressed_keys.add(key)

    def release_key(self, key):
        """Mark a key as released."""
        self.pressed_keys.discard(key)

    def get_actions(self):
        """Return a dict of action -> bool indicating if the action is active."""
        actions = {}
        for action, key in self.key_map.items():
            actions[action] = key in self.pressed_keys
        return actions