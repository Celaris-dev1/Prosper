from .physics import Physics
from .input import InputHandler
from .collision import CollisionDetector
from .game_state import GameState  # will be defined later

class PlayerController:
    def __init__(self, config=None):
        config = config or {}
        self.physics = Physics(
            gravity=config.get('gravity', 9.8),
            flap_impulse=config.get('flap_impulse', -5.0),
            max_fall_speed=config.get('max_fall_speed', 10.0),
            min_y=config.get('min_y', 0),
            max_y=config.get('max_y', 800)
        )
        self.input_handler = InputHandler(debounce_time=config.get('debounce_time', 0.05))
        self.collision_detector = CollisionDetector(player_radius=config.get('player_radius', 10))
        self.game_state = GameState()
        self.player_x = config.get('player_x', 100)  # fixed x position

    def handle_input(self, event_type, event_time=None):
        if self.game_state.state == 'GAME_OVER':
            # If game over, any tap restarts
            if self.input_handler.handle_event(event_type, event_time):
                self.restart()
            return
        if self.input_handler.handle_event(event_type, event_time):
            self.physics.flap()

    def update(self, dt, asteroids):
        if self.game_state.state != 'PLAYING':
            return
        self.physics.update(dt)
        # Check collisions
        if self.collision_detector.check_collision(self.player_x, self.physics.y, asteroids):
            self.game_state.game_over()
        else:
            self.game_state.increment_score(dt)  # maybe score based on time or distance

    def restart(self):
        self.physics.reset()
        self.game_state.reset()
        self.input_handler.reset()

    def get_state(self):
        return {
            'state': self.game_state.state,
            'score': self.game_state.score,
            'y': self.physics.y,
            'velocity': self.physics.velocity
        }