import time

class InputHandler:
    def __init__(self, debounce_time=0.05):
        self.debounce_time = debounce_time
        self.last_tap_time = 0.0

    def handle_event(self, event_type, event_time=None):
        """
        Process an input event. Returns True if a tap is accepted (not debounced).
        event_type: string, e.g., 'tap', 'click', 'keydown'
        event_time: optional timestamp, defaults to current time.
        """
        if event_type not in ('tap', 'click', 'keydown'):
            return False
        now = event_time if event_time is not None else time.time()
        if now - self.last_tap_time >= self.debounce_time:
            self.last_tap_time = now
            return True
        return False

    def reset(self):
        self.last_tap_time = 0.0