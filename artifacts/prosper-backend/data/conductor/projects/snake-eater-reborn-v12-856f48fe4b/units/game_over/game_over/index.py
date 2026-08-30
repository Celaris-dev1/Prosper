"""Entry point for the Game Over System.

Orchestrates the scene, input handling, and result display.
"""

from typing import Optional, Dict, Any

from .scene import GameOverScene
from .input_handler import InputHandler
from .result_display import ResultDisplay


class GameOverController:
    """High-level controller for the game over flow.

    Wraps a GameOverScene and exposes a simple interface for the rest of the
    application to trigger and manage the game over state.
    """

    def __init__(self, session: Optional[Dict[str, Any]] = None) -> None:
        """Initialize the controller.

        Args:
            session: Dictionary containing at least 'score' and 'level'.
                     If None, the controller will be in an invalid state until
                     a session is provided via `set_session`.
        """
        self._scene = GameOverScene(session)
        self._input_handler = InputHandler()
        self._result_display = ResultDisplay()

    def set_session(self, session: Dict[str, Any]) -> None:
        """Set or replace the game session data.

        Args:
            session: Must contain 'score' and 'level' keys.
        """
        self._scene.set_session(session)

    def handle_key(self, key: str) -> Optional[str]:
        """Process a keyboard input.

        Args:
            key: A single character string (e.g., 'r', 'm').

        Returns:
            The action taken ('restart' or 'menu') if a transition was
            triggered, otherwise None.
        """
        action = self._input_handler.process_key(key)
        if action:
            return self._scene.transition(action)
        return None

    def handle_click(self, x: int, y: int) -> Optional[str]:
        """Process a mouse click (simplified for backend).

        Args:
            x, y: Coordinates (ignored in this backend implementation).

        Returns:
            The action taken if a button was clicked, else None.
        """
        # In a real client this would map coordinates to buttons.
        # For the backend service we treat any click as a restart request.
        action = self._input_handler.process_click()
        if action:
            return self._scene.transition(action)
        return None

    def get_result_text(self) -> str:
        """Return the formatted result display text.

        Returns:
            A string with the final score and level.
        """
        return self._result_display.format(self._scene.session)

    @property
    def is_valid(self) -> bool:
        """Whether the scene has a valid session."""
        return self._scene.has_session