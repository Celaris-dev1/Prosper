"""Game engine and service layer for Fruit Catch."""

from __future__ import annotations

import random
import threading
from typing import Dict, Optional

from .models import Direction, GameState, Item, ItemType


class GameEngine:
    """Core game logic: movement, spawning, collision, scoring."""

    def __init__(self, width: int = 800, height: int = 600) -> None:
        self.state = GameState(width=width, height=height)
        self._lock = threading.Lock()
        self._rng = random.Random()

    def start(self) -> GameState:
        """Reset and start a new game."""
        with self._lock:
            self.state = GameState(
                width=self.state.width,
                height=self.state.height,
                basket_x=self.state.width / 2,
            )
            return self._snapshot()

    def move(self, direction: Direction) -> GameState:
        """Move the basket left or right by a fixed step."""
        with self._lock:
            if self.state.game_over:
                return self._snapshot()
            step = 20.0
            if direction == Direction.LEFT:
                self.state.basket_x = max(
                    self.state.basket_width / 2,
                    self.state.basket_x - step,
                )
            elif direction == Direction.RIGHT:
                self.state.basket_x = min(
                    self.state.width - self.state.basket_width / 2,
                    self.state.basket_x + step,
                )
            return self._snapshot()

    def tick(self, dt: float) -> GameState:
        """Advance the game by dt seconds."""
        if dt <= 0:
            raise ValueError("dt must be positive")
        with self._lock:
            if self.state.game_over:
                return self._snapshot()

            self.state.time_elapsed += dt
            self.state.time_since_spawn += dt

            # Increase difficulty over time
            self.state.game_speed = 1.0 + self.state.time_elapsed / 30.0

            # Spawn new items
            if self.state.time_since_spawn >= self.state.spawn_interval:
                self._spawn_item()
                self.state.time_since_spawn = 0.0

            # Move items and check collisions
            self._update_items(dt)

            # Remove off-screen items
            self.state.items = [
                item for item in self.state.items if item.y - item.radius <= self.state.height
            ]

            return self._snapshot()

    def get_state(self) -> GameState:
        """Return a copy of the current state."""
        with self._lock:
            return self._snapshot()

    def _spawn_item(self) -> None:
        """Create a new falling item at a random x position."""
        # 80% fruit, 20% bomb
        item_type = (
            ItemType.FRUIT
            if self._rng.random() < 0.8
            else ItemType.BOMB
        )
        x = self._rng.uniform(
            self.state.basket_width / 2,
            self.state.width - self.state.basket_width / 2,
        )
        speed = self._rng.uniform(80, 150) * self.state.game_speed
        item = Item(
            type=item_type,
            x=x,
            y=0.0,
            speed=speed,
            radius=15.0,
        )
        self.state.items.append(item)

    def _update_items(self, dt: float) -> None:
        """Move items downward and handle collisions with the basket."""
        basket_left = self.state.basket_x - self.state.basket_width / 2
        basket_right = self.state.basket_x + self.state.basket_width / 2
        basket_top = self.state.basket_y - 20  # approximate basket height

        for item in self.state.items[:]:
            item.y += item.speed * dt

            # Collision check
            if (
                item.y + item.radius >= basket_top
                and item.y - item.radius <= self.state.basket_y
                and basket_left <= item.x <= basket_right
            ):
                if item.type == ItemType.FRUIT:
                    self.state.score += 10
                else:
                    self.state.lives -= 1
                    if self.state.lives <= 0:
                        self.state.game_over = True
                self.state.items.remove(item)

    def _snapshot(self) -> GameState:
        """Return a deep copy of the state to avoid external mutation."""
        import copy

        return copy.deepcopy(self.state)


class GameService:
    """Manages multiple game sessions (in-memory)."""

    def __init__(self) -> None:
        self._games: Dict[str, GameEngine] = {}
        self._lock = threading.Lock()

    def create_game(self) -> str:
        """Create a new game and return its ID."""
        import uuid

        game_id = str(uuid.uuid4())
        engine = GameEngine()
        engine.start()
        with self._lock:
            self._games[game_id] = engine
        return game_id

    def get_engine(self, game_id: str) -> Optional[GameEngine]:
        """Retrieve an engine by ID."""
        with self._lock:
            return self._games.get(game_id)

    def delete_game(self, game_id: str) -> None:
        """Remove a game session."""
        with self._lock:
            self._games.pop(game_id, None)