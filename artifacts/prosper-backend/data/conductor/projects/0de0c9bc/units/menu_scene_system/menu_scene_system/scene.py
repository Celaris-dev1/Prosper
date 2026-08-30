"""Menu scene implementation."""
from .buttons import Button, ButtonState
from .style import (BACKGROUND_COLOR, TITLE_COLOR, BUTTON_COLOR,
                    BUTTON_HOVER_COLOR, BUTTON_PRESSED_COLOR,
                    TEXT_COLOR, HIGH_SCORE_COLOR, TITLE_FONT,
                    BUTTON_FONT, TEXT_FONT, TITLE_SIZE, BUTTON_SIZE,
                    TEXT_SIZE, TITLE_Y, BUTTON_Y, HIGH_SCORE_Y)

# Dependencies from other units (assumed to exist)
from config_system import get_config
from audio_system import play_sound
from highscore_system import get_high_score

class MenuScene:
    """Singleton menu scene."""
    _instance = None

    def __new__(cls, *args, **kwargs):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self, on_start_game=None):
        if hasattr(self, '_initialized'):
            return
        self._initialized = True
        self.key = "menu"
        self.on_start_game = on_start_game
        self.config = get_config()
        self.high_score = get_high_score()
        self.title_text = "SNAKE EATER"
        self.start_button = Button(
            x=self.config.get("menu_button_x", 100),
            y=self.config.get("menu_button_y", BUTTON_Y),
            width=self.config.get("menu_button_width", 200),
            height=self.config.get("menu_button_height", 50),
            label="START",
            on_click=self._start_game
        )
        self._listeners = []  # to track event listeners for cleanup
        self._register_listeners()

    def _register_listeners(self):
        """Register event listeners (simulated)."""
        # In a real client, this would attach to DOM/Phaser events.
        # Here we just record them for cleanup.
        self._listeners.append(("pointerdown", self._on_pointer_down))
        self._listeners.append(("pointerup", self._on_pointer_up))
        self._listeners.append(("keydown", self._on_key_down))

    def _on_pointer_down(self, x, y):
        """Handle pointer down."""
        self.start_button.handle_pointer(x, y, True)

    def _on_pointer_up(self, x, y):
        """Handle pointer up."""
        self.start_button.handle_pointer(x, y, False)

    def _on_key_down(self, key):
        """Handle keyboard input."""
        if key == "Enter":
            self._start_game()

    def _start_game(self):
        """Start the game."""
        play_sound("start")
        if self.on_start_game:
            self.on_start_game()

    def handle_pointer(self, x, y, pressed):
        """Public method to handle pointer input."""
        if pressed:
            self._on_pointer_down(x, y)
        else:
            self._on_pointer_up(x, y)

    def handle_key(self, key):
        """Public method to handle keyboard input."""
        self._on_key_down(key)

    def update(self, pointer_x=None, pointer_y=None):
        """Update hover states based on pointer position."""
        if pointer_x is not None and pointer_y is not None:
            hovered = self.start_button.contains(pointer_x, pointer_y)
            self.start_button.set_hover(hovered)

    def shutdown(self):
        """Clean up event listeners."""
        self._listeners.clear()
        # In a real client, we'd remove event listeners here.
        # Since we're simulating, we just clear the list.
        # Also reset singleton for potential recreation.
        MenuScene._instance = None

    def get_render_data(self):
        """Return data needed to render the scene (for client)."""
        return {
            "key": self.key,
            "background_color": BACKGROUND_COLOR,
            "title": {
                "text": self.title_text,
                "color": TITLE_COLOR,
                "font": TITLE_FONT,
                "size": TITLE_SIZE,
                "y": TITLE_Y
            },
            "start_button": {
                "x": self.start_button.x,
                "y": self.start_button.y,
                "width": self.start_button.width,
                "height": self.start_button.height,
                "label": self.start_button.label,
                "state": self.start_button.state.value,
                "colors": {
                    "normal": BUTTON_COLOR,
                    "hover": BUTTON_HOVER_COLOR,
                    "pressed": BUTTON_PRESSED_COLOR
                },
                "font": BUTTON_FONT,
                "size": BUTTON_SIZE
            },
            "high_score": {
                "value": self.high_score,
                "color": HIGH_SCORE_COLOR,
                "font": TEXT_FONT,
                "size": TEXT_SIZE,
                "y": HIGH_SCORE_Y
            }
        }