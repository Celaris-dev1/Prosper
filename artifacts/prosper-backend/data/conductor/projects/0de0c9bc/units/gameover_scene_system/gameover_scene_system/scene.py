from .display import GameOverDisplay
from .restart import RestartHandler
from highscore_system import update_high_score, get_high_score
from config_system import get_config
from audio_system import play_sound


class GameOverScene:
    def __init__(self, scene_data=None):
        self.scene_data = scene_data or {}
        self.score = self._validate_score(self.scene_data.get('score'))
        self.config = get_config()
        self.display = GameOverDisplay(self.score, self.config)
        self.restart_handler = RestartHandler(self._restart_callback)
        self.restart_handler.set_button_rect(self.display.button_rect)
        self.is_new_high_score = False
        self._check_high_score()

    def _validate_score(self, score):
        if score is None:
            raise ValueError("Score is required")
        if not isinstance(score, (int, float)) or score < 0:
            raise ValueError("Score must be a non-negative number")
        return int(score)

    def _check_high_score(self):
        high_score = get_high_score()
        if self.score > high_score:
            self.is_new_high_score = True
            update_high_score(self.score)
            play_sound('high_score')
        else:
            self.is_new_high_score = False

    def _restart_callback(self):
        # Override this method in the scene manager to trigger restart
        pass

    def enter(self):
        self.display.start_fade_in()
        self.restart_handler.attach()

    def exit(self):
        self.restart_handler.detach()
        self.display.cleanup()

    def update(self, dt):
        self.display.update(dt)

    def render(self, screen):
        self.display.render(screen)

    def handle_input(self, event):
        self.restart_handler.handle_event(event)