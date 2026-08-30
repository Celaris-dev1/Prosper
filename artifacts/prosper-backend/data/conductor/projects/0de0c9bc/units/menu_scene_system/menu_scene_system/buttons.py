"""Button class for the menu scene."""
from enum import Enum

class ButtonState(Enum):
    NORMAL = "normal"
    HOVER = "hover"
    PRESSED = "pressed"

class Button:
    """A simple button with hover/press states."""
    def __init__(self, x, y, width, height, label, on_click=None):
        self.x = x
        self.y = y
        self.width = width
        self.height = height
        self.label = label
        self.on_click = on_click
        self.state = ButtonState.NORMAL

    def contains(self, x, y):
        """Check if point (x, y) is inside the button."""
        return (self.x <= x <= self.x + self.width and
                self.y <= y <= self.y + self.height)

    def set_hover(self, hovered):
        """Set hover state."""
        if hovered and self.state != ButtonState.PRESSED:
            self.state = ButtonState.HOVER
        elif not hovered and self.state == ButtonState.HOVER:
            self.state = ButtonState.NORMAL

    def press(self):
        """Press the button."""
        self.state = ButtonState.PRESSED

    def release(self):
        """Release the button and trigger click if still inside."""
        if self.state == ButtonState.PRESSED:
            self.state = ButtonState.NORMAL
            if self.on_click:
                self.on_click()

    def cancel_press(self):
        """Cancel press without triggering click."""
        if self.state == ButtonState.PRESSED:
            self.state = ButtonState.NORMAL

    def handle_pointer(self, x, y, pressed):
        """Handle pointer input. Returns True if button was clicked."""
        if pressed:
            if self.contains(x, y):
                self.press()
                return True
        else:
            if self.state == ButtonState.PRESSED:
                if self.contains(x, y):
                    self.release()
                    return True
                else:
                    self.cancel_press()
        return False