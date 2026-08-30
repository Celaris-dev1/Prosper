from typing import Optional, Callable
from dataclasses import dataclass, field
import time

from gameplay_scene_system.snake import Snake
from gameplay_scene_system.food import Food
from gameplay_scene_system.collisions import check_wall_collision, check_self_collision, check_food_collision

# Dependencies (assumed to exist)
from config_system import get_config
from input_system import InputHandler
from audio_system import AudioManager
from highscore_system import HighscoreManager

@dataclass
class GameplayScene:
    grid_width: int = 20
    grid_height: int = 20
    initial_speed: float = 5.0  # ticks per second
    speed_increment: float = 0.5
    score: int = 0
    game_over: bool = False
    snake: Snake = None
    food: Food = None
    tick_interval: float = 0.2  # seconds per tick
    last_tick_time: float = 0.0
    input_handler: InputHandler = None
    audio_manager: AudioManager = None
    highscore_manager: HighscoreManager = None
    on_game_over: Optional[Callable[[int, bool], None]] = None

    def __post_init__(self):
        # Load config
        config = get_config()
        self.grid_width = config.get('grid_width', self.grid_width)
        self.grid_height = config.get('grid_height', self.grid_height)
        self.initial_speed = config.get('initial_speed', self.initial_speed)
        self.speed_increment = config.get('speed_increment', self.speed_increment)
        self.tick_interval = 1.0 / self.initial_speed

        # Initialize dependencies
        self.input_handler = InputHandler()
        self.audio_manager = AudioManager()
        self.highscore_manager = HighscoreManager()

        # Initialize game objects
        self.reset()

    def reset(self):
        self.snake = Snake(start_pos=(self.grid_width // 2, self.grid_height // 2))
        self.food = Food()
        self.food.spawn(self.grid_width, self.grid_height, self.snake.body)
        self.score = 0
        self.game_over = False
        self.tick_interval = 1.0 / self.initial_speed
        self.last_tick_time = time.time()

    def handle_input(self):
        direction = self.input_handler.get_direction()
        if direction:
            self.snake.change_direction(direction)

    def update(self, current_time: float):
        if self.game_over:
            return

        # Handle input
        self.handle_input()

        # Fixed timestep
        if current_time - self.last_tick_time >= self.tick_interval:
            self.last_tick_time = current_time
            self.step()

    def step(self):
        # Move snake
        self.snake.move()

        # Check collisions
        head = self.snake.head
        if check_wall_collision(head, self.grid_width, self.grid_height):
            self.end_game()
            return

        if check_self_collision(self.snake.body):
            self.end_game()
            return

        # Check food
        if self.food.is_at(head):
            self.snake.grow()
            self.score += 10
            self.audio_manager.play_eat()
            # Speed up
            self.tick_interval = max(0.05, self.tick_interval - self.speed_increment / self.initial_speed)
            # Spawn new food
            if not self.food.spawn(self.grid_width, self.grid_height, self.snake.body):
                # Snake filled the grid -> win
                self.end_game(win=True)
                return

    def end_game(self, win: bool = False):
        self.game_over = True
        self.audio_manager.play_game_over()
        self.highscore_manager.save_score(self.score)
        # Pass score to gameover scene (via callback)
        if self.on_game_over:
            self.on_game_over(self.score, win)