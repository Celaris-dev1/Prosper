"""Main game orchestrator."""

import logging
import sys
from typing import Optional

import pygame

from config import GameConfig
from integration import create_player_and_level, attach_enemy_spawner, validate_system_imports

class Game:
    """Top-level game class that coordinates all subsystems."""

    def __init__(self, config: GameConfig):
        self.config = config
        self.screen: Optional[pygame.Surface] = None
        self.clock = pygame.time.Clock()
        self.running = False

        # Subsystems (initialized after pygame setup)
        self.player = None
        self.level = None
        self.enemy_spawner = None

        self._setup_logging()
        self._setup_pygame()

    def _setup_logging(self) -> None:
        logging.basicConfig(
            level=getattr(logging, self.config.log_level),
            format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
        )
        self.logger = logging.getLogger("NeonPlatformer")
        self.logger.info("Logging initialized")

    def _setup_pygame(self) -> None:
        pygame.init()
        self.screen = pygame.display.set_mode((self.config.width, self.config.height))
        pygame.display.set_caption("Neon Platformer")
        self.logger.info("Pygame initialized")

    def initialize_systems(self) -> None:
        """Create all game objects and wire them together."""
        validate_system_imports()
        self.player, self.level = create_player_and_level(self.config)
        self.enemy_spawner = attach_enemy_spawner(self.level, self.player)
        # Additional design elements from design_subagent (palette, HUD) would be applied here.
        self.logger.info("All systems initialized")

    def handle_events(self) -> None:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    self.running = False

    def update(self, dt: float) -> None:
        """Update all subsystems."""
        self.player.update(dt)
        self.enemy_spawner.update(dt)
        self.level.update(dt)

    def render(self) -> None:
        """Render the current frame."""
        self.screen.fill((0, 0, 0))  # Placeholder background
        self.level.render(self.screen)
        self.player.render(self.screen)
        self.enemy_spawner.render(self.screen)
        pygame.display.flip()

    def run(self) -> None:
        """Main game loop."""
        self.initialize_systems()
        self.running = True
        while self.running:
            dt = self.clock.tick(self.config.fps) / 1000.0
            self.handle_events()
            self.update(dt)
            self.render()
        pygame.quit()
        sys.exit(0)