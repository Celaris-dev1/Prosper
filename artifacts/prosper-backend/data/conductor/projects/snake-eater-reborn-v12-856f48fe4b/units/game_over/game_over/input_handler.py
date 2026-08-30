import time


class InputHandler:
    """
    Handles keyboard and mouse input for the game over scene.
    Debounces input to prevent accidental double-triggering.
    """

    def __init__(self, on_restart, on_menu, debounce_ms=300):
        self._on_restart = on_restart
        self._on_menu = on_menu
        self._debounce_ms = debounce_ms
        self._last_trigger_time = 0.0
        self._triggered = False  # state flag to prevent multiple triggers

    def handle_event(self, event):
        """
        Process an event. Event can be a dict with 'type' and 'key' or 'x','y'.
        """
        if self._triggered:
            return
        now = time.time() * 1000  # milliseconds
        if now - self._last_trigger_time < self._debounce_ms:
            return
        # Determine action
        action = None
        if event.get('type') == 'key':
            key = event.get('key', '').lower()
            if key == 'r':
                action = self._on_restart
            elif key == 'm':
                action = self._on_menu
        elif event.get('type') == 'click':
            # Assume click coordinates; in a real game we'd check button regions.
            # For simplicity, we treat any click as restart.
            action = self._on_restart
        if action:
            self._last_trigger_time = now
            self._triggered = True
            action()

    def reset(self):
        """Reset the debounce state (e.g., when scene is shown again)."""
        self._triggered = False
        self._last_trigger_time = 0.0