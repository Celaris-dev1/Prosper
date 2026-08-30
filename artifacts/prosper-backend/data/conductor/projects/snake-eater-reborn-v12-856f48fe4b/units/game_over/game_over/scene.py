from .result_display import ResultDisplay
from .input_handler import InputHandler


class GameOverScene:
    """
    Manages the game over scene. Validates the game session, displays results,
    and handles user input to restart or return to the main menu.
    """

    def __init__(self, game_session=None):
        self._game_session = None
        self._result_display = None
        self._input_handler = None
        self._transitioning = False  # state flag to prevent double transitions
        self.set_game_session(game_session)

    def set_game_session(self, game_session):
        """
        Validate and set the game session. If the session is missing or invalid,
        the scene will show a default result.
        """
        if game_session is None:
            # No session: use defaults
            self._game_session = None
            self._result_display = ResultDisplay()
        else:
            # Validate required attributes
            if not hasattr(game_session, 'score') or not hasattr(game_session, 'level'):
                raise ValueError("game_session must have 'score' and 'level' attributes")
            self._game_session = game_session
            self._result_display = ResultDisplay(score=game_session.score, level=game_session.level)

        # Recreate input handler with callbacks bound to this scene
        self._input_handler = InputHandler(on_restart=self.restart, on_menu=self.menu)

    def show(self):
        """Display the game over scene (e.g., render to screen)."""
        if self._transitioning:
            return None
        # In a real game, this would draw the scene.
        # For now, we just return the rendered result.
        return self._result_display.render()

    def handle_event(self, event):
        """
        Process an input event (keyboard or mouse).
        Delegates to the input handler.
        """
        if self._transitioning:
            return
        self._input_handler.handle_event(event)

    def restart(self):
        """Callback for restart action. Prevents double transitions."""
        if self._transitioning:
            return
        self._transitioning = True
        # In a real game, this would trigger a scene change to gameplay.
        # For now, we just set a flag or call a registered callback.
        if hasattr(self, 'on_restart_callback'):
            self.on_restart_callback()

    def menu(self):
        """Callback for menu action. Prevents double transitions."""
        if self._transitioning:
            return
        self._transitioning = True
        if hasattr(self, 'on_menu_callback'):
            self.on_menu_callback()

    def reset_transition(self):
        """Allow the scene to be reused after a transition completes."""
        self._transitioning = False