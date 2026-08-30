import random
from typing import Optional
from .models import Direction, Point, PowerUp, PowerUpType, GameState, GameConfig, GameStatus


class GameEngine:
    def __init__(self, config: GameConfig):
        self.config = config
        self.state = GameState(config)
        self.reset()

    def reset(self):
        self.state = GameState(self.config)
        self._place_food()
        self._place_powerup()

    def _place_food(self):
        while True:
            x = random.randint(0, self.config.width - 1)
            y = random.randint(0, self.config.height - 1)
            pos = Point(x, y)
            if not self._is_occupied(pos):
                self.state.food = pos
                break

    def _place_powerup(self):
        # Place a powerup with some probability, e.g., 20% chance each step
        if random.random() < 0.2:
            while True:
                x = random.randint(0, self.config.width - 1)
                y = random.randint(0, self.config.height - 1)
                pos = Point(x, y)
                if not self._is_occupied(pos) and pos != self.state.food:
                    self.state.powerups.append(PowerUp(pos, random.choice(list(PowerUpType))))
                    break

    def _is_occupied(self, pos: Point) -> bool:
        if pos in self.state.snake:
            return True
        if pos in self.config.obstacles:
            return True
        if self.state.food and pos == self.state.food:
            return True
        for p in self.state.powerups:
            if p.position == pos:
                return True
        return False

    def set_direction(self, direction: Direction):
        # Prevent reversing into itself
        if (direction == Direction.UP and self.state.direction != Direction.DOWN) or \
           (direction == Direction.DOWN and self.state.direction != Direction.UP) or \
           (direction == Direction.LEFT and self.state.direction != Direction.RIGHT) or \
           (direction == Direction.RIGHT and self.state.direction != Direction.LEFT):
            self.state.direction = direction

    def step(self) -> GameState:
        if self.state.status != GameStatus.PLAYING:
            return self.state

        # Move snake
        head = self.state.snake[0]
        dx, dy = self.state.direction.value
        new_head = Point(head.x + dx, head.y + dy)

        # Check wall collision
        if not (0 <= new_head.x < self.config.width and 0 <= new_head.y < self.config.height):
            self._lose()
            return self.state

        # Check obstacle collision
        if new_head in self.config.obstacles:
            self._lose()
            return self.state

        # Check self collision (except tail if moving)
        if new_head in self.state.snake[:-1] if self.state.growth_pending == 0 else new_head in self.state.snake:
            # If shield active, consume shield and continue
            if self.state.shield_active:
                self.state.shield_active = False
                # Allow the move; snake will overlap itself but game continues
            else:
                self._lose()
                return self.state

        # Insert new head
        self.state.snake.insert(0, new_head)

        # Check food
        if self.state.food and new_head == self.state.food:
            self.state.score += 10
            self.state.growth_pending += 1
            self._place_food()
            # Check win condition
            if self.state.score >= self.config.win_score:
                self.state.status = GameStatus.WON
                return self.state

        # Check powerups
        for powerup in self.state.powerups[:]:
            if powerup.position == new_head:
                if powerup.type == PowerUpType.SHIELD:
                    self.state.shield_active = True
                elif powerup.type == PowerUpType.SLOW_GROWTH:
                    self.state.slow_growth_active = True
                self.state.powerups.remove(powerup)

        # Handle growth
        if self.state.growth_pending > 0:
            if self.state.slow_growth_active:
                # Slow growth: only grow every other step
                if self.state.steps % 2 == 0:
                    self.state.growth_pending -= 1
                else:
                    # Still remove tail (no growth this step)
                    self.state.snake.pop()
            else:
                self.state.growth_pending -= 1
                # Keep tail (grow)
        else:
            self.state.snake.pop()

        # Update speed based on level (increase every 50 points)
        self.state.level = self.state.score // 50 + 1
        self.state.speed = self.config.initial_speed * (1 + (self.state.level - 1) * 0.1)

        self.state.steps += 1

        # Place new powerup occasionally
        self._place_powerup()

        return self.state

    def _lose(self):
        self.state.status = GameStatus.LOST