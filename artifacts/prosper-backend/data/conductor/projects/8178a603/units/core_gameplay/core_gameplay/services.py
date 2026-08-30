import random
from typing import Optional

from .models import GameState, Player, FallingObject, ObjectType


class GameService:
    CANVAS_WIDTH = 800
    CANVAS_HEIGHT = 600
    BASKET_WIDTH = 80
    BASKET_HEIGHT = 20
    BASKET_Y = CANVAS_HEIGHT - BASKET_HEIGHT - 10
    PLAYER_SPEED = 300  # pixels per second
    FRUIT_RADIUS = 15
    BOMB_RADIUS = 15
    FRUIT_SPEED_RANGE = (100, 200)
    BOMB_SPEED_RANGE = (150, 250)
    SPAWN_INTERVAL = 1.0
    WIN_SCORE = 100
    MAX_LIVES = 3

    def __init__(self) -> None:
        self.state: Optional[GameState] = None

    def new_game(self) -> GameState:
        player = Player(
            x=self.CANVAS_WIDTH / 2 - self.BASKET_WIDTH / 2,
            y=self.BASKET_Y,
            width=self.BASKET_WIDTH,
            height=self.BASKET_HEIGHT,
            speed=self.PLAYER_SPEED,
        )
        self.state = GameState(player=player)
        self.state.spawn_interval = self.SPAWN_INTERVAL
        self.state.lives = self.MAX_LIVES
        return self.state

    def move_player(self, direction: str, dt: float) -> None:
        if self.state is None or self.state.game_over:
            return
        if direction == "left":
            self.state.player.x -= self.state.player.speed * dt
        elif direction == "right":
            self.state.player.x += self.state.player.speed * dt
        else:
            raise ValueError("direction must be 'left' or 'right'")
        # Clamp to canvas bounds
        self.state.player.x = max(0, min(self.CANVAS_WIDTH - self.state.player.width, self.state.player.x))

    def update(self, dt: float) -> None:
        if self.state is None or self.state.game_over:
            return
        self.state.time += dt
        self.state.time_since_spawn += dt
        if self.state.time_since_spawn >= self.state.spawn_interval:
            self._spawn_object()
            self.state.time_since_spawn = 0.0

        # Move objects
        for obj in self.state.objects:
            obj.y += obj.speed * dt

        # Check collisions and off-screen
        self._check_collisions()
        self._check_off_screen()

        # Check win/lose
        if self.state.score >= self.WIN_SCORE:
            self.state.win = True
            self.state.game_over = True
        if self.state.lives <= 0:
            self.state.game_over = True

    def _spawn_object(self) -> None:
        if self.state is None:
            return
        # 70% fruit, 30% bomb
        if random.random() < 0.7:
            obj_type = ObjectType.FRUIT
            radius = self.FRUIT_RADIUS
            speed = random.uniform(*self.FRUIT_SPEED_RANGE)
        else:
            obj_type = ObjectType.BOMB
            radius = self.BOMB_RADIUS
            speed = random.uniform(*self.BOMB_SPEED_RANGE)
        x = random.uniform(radius, self.CANVAS_WIDTH - radius)
        obj = FallingObject(obj_type=obj_type, x=x, y=-radius, radius=radius, speed=speed)
        self.state.objects.append(obj)

    def _check_collisions(self) -> None:
        if self.state is None:
            return
        player = self.state.player
        basket_left = player.x
        basket_right = player.x + player.width
        basket_top = player.y
        basket_bottom = player.y + player.height

        for obj in self.state.objects[:]:
            obj_left = obj.x - obj.radius
            obj_right = obj.x + obj.radius
            obj_top = obj.y - obj.radius
            obj_bottom = obj.y + obj.radius

            if (obj_bottom >= basket_top and obj_top <= basket_bottom and
                obj_right >= basket_left and obj_left <= basket_right):
                if obj.obj_type == ObjectType.FRUIT:
                    self.state.score += 10
                else:  # bomb
                    self.state.lives -= 1
                self.state.objects.remove(obj)

    def _check_off_screen(self) -> None:
        if self.state is None:
            return
        for obj in self.state.objects[:]:
            if obj.y - obj.radius > self.CANVAS_HEIGHT:
                if obj.obj_type == ObjectType.FRUIT:
                    self.state.lives -= 1
                self.state.objects.remove(obj)

    def get_state(self) -> Optional[GameState]:
        return self.state