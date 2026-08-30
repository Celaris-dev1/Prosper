"""
Integration module that wires together all game systems.
Ensures imports resolve and manages the game lifecycle.
"""

import pygame
from design_subagent import DesignSubagent
from player_controller import PlayerController
from level_system import LevelSystem
from enemy_ai import EnemyAI

class Game:
    """Main game controller that orchestrates all subsystems."""

    def __init__(self) -> None:
        pygame.init()
        self.screen = pygame.display.set_mode((1280, 720))
        pygame.display.set_caption("Neon Platformer v2")
        self.clock = pygame.time.Clock()
        self.running = True
        self.dt = 0.0

        # Initialize subsystems (order matters)
        self.design = DesignSubagent()
        self.level = LevelSystem()
        self.player = PlayerController()
        self.enemies = EnemyAI()

        # Apply design palette to background
        self.bg_color = self.design.get_palette()["background"]

        # Start first level
        self.level.load("level_01.tmx")

    def handle_events(self) -> None:
        """Process input and quit events."""
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            elif event.type == pygame.KEYDOWN:
                self.player.handle_keydown(event.key)
            elif event.type == pygame.KEYUP:
                self.player.handle_keyup(event.key)

    def update(self) -> None:
        """Update all game systems."""
        self.player.update(self.dt)
        self.enemies.update(self.dt, self.player)
        self.level.update(self.dt, self.player)
        # Check victory condition
        if self.level.check_flag_reached(self.player):
            self.running = False

    def render(self) -> None:
        """Draw everything to the screen."""
        self.screen.fill(self.bg_color)
        self.level.draw(self.screen)
        self.enemies.draw(self.screen)
        self.player.draw(self.screen)
        self.design.draw_hud(self.screen, self.player.get_score())
        pygame.display.flip()

    def run(self) -> None:
        """Main game loop."""
        while self.running:
            self.dt = self.clock.tick(60) / 1000.0  # delta time in seconds
            self.handle_events()
            self.update()
            self.render()
        pygame.quit()