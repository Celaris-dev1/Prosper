#!/usr/bin/env python3
"""
Snake Clone Game
A fully functional Snake game built with Pygame featuring:
- Grid-based movement
- Food spawning
- Collision detection
- Scoring system
- Game over with restart capability
"""

import pygame
import random
import sys
from enum import Enum
from typing import List, Tuple, Optional

# Initialize Pygame
pygame.init()

# ==================== CONFIGURATION ====================
class Config:
    """Game configuration constants."""
    
    # Window settings
    WINDOW_WIDTH = 800
    WINDOW_HEIGHT = 600
    
    # Grid settings
    GRID_SIZE = 20
    GRID_COLS = WINDOW_WIDTH // GRID_SIZE
    GRID_ROWS = WINDOW_HEIGHT // GRID_SIZE
    
    # Colors
    BLACK = (0, 0, 0)
    WHITE = (255, 255, 255)
    GREEN = (0, 255, 0)
    DARK_GREEN = (0, 200, 0)
    RED = (255, 0, 0)
    GRAY = (40, 40, 40)
    
    # Game settings
    INITIAL_SPEED = 10  # Frames per second
    SPEED_INCREMENT = 1  # Speed increase per food eaten
    MAX_SPEED = 25  # Maximum speed cap
    
    # Snake settings
    SNAKE_COLOR = GREEN
    SNAKE_HEAD_COLOR = DARK_GREEN


class Direction(Enum):
    """Direction enumeration for snake movement."""
    UP = (0, -1)
    DOWN = (0, 1)
    LEFT = (-1, 0)
    RIGHT = (1, 0)


class GameState(Enum):
    """Game state enumeration."""
    PLAYING = "playing"
    GAME_OVER = "game_over"
    PAUSED = "paused"


class Snake:
    """Represents the snake entity."""
    
    def __init__(self, start_pos: Tuple[int, int] = None):
        self.body: List[Tuple[int, int]] = []
        self.direction = Direction.RIGHT
        self.next_direction = Direction.RIGHT
        self.grow_pending = False
        
        if start_pos is None:
            start_pos = (Config.GRID_COLS // 2, Config.GRID_ROWS // 2)
        
        # Initialize snake with length of 3
        self._initialize_snake(start_pos)
    
    def _initialize_snake(self, head_pos: Tuple[int, int]):
        """Initialize the snake body starting from head position."""
        self.body = [head_pos]
        for i in range(1, 3):
            self.body.append((head_pos[0] - i, head_pos[1]))
    
    def get_head(self) -> Tuple[int, int]:
        """Get the current head position."""
        return self.body[0]
    
    def set_direction(self, new_direction: Direction):
        """Set the next direction (prevents 180-degree turns)."""
        opposite = {
            Direction.UP: Direction.DOWN,
            Direction.DOWN: Direction.UP,
            Direction.LEFT: Direction.RIGHT,
            Direction.RIGHT: Direction.LEFT
        }

        # Prevent reversing direction - check against the pending next direction
        if new_direction != opposite[self.next_direction]:
            self.next_direction = new_direction
    
    def update(self) -> bool:
        """
        Update snake position.
        Returns True if food was eaten (snake grew), False otherwise.
        """
        # Apply the next direction
        self.direction = self.next_direction
        
        dx, dy = self.direction.value
        head_x, head_y = self.get_head()
        new_head = (head_x + dx, head_y + dy)
        
        # Add new head
        self.body.insert(0, new_head)
        
        # Check if we need to grow
        if self.grow_pending:
            self.grow_pending = False
            return True
        else:
            # Remove tail
            self.body.pop()
            return False
    
    def check_self_collision(self) -> bool:
        """Check if snake collides with itself."""
        head = self.get_head()
        return head in self.body[1:]
    
    def check_wall_collision(self) -> bool:
        """Check if snake hits the wall."""
        head = self.get_head()
        return (head[0] < 0 or 
                head[0] >= Config.GRID_COLS or 
                head[1] < 0 or 
                head[1] >= Config.GRID_ROWS)
    
    def draw(self, surface: pygame.Surface):
        """Draw the snake on the given surface."""
        for i, segment in enumerate(self.body):
            x = segment[0] * Config.GRID_SIZE
            y = segment[1] * Config.GRID_SIZE
            
            # Draw head differently
            if i == 0:
                color = Config.SNAKE_HEAD_COLOR
            else:
                color = Config.SNAKE_COLOR
            
            rect = pygame.Rect(x, y, Config.GRID_SIZE - 1, Config.GRID_SIZE - 1)
            pygame.draw.rect(surface, color, rect)


class Food:
    """Represents food item on the grid."""
    
    def __init__(self):
        self.position: Tuple[int, int] = (0, 0)
    
    def spawn(self, snake_body: List[Tuple[int, int]]):
        """Spawn food at a random position not occupied by snake."""
        while True:
            x = random.randint(0, Config.GRID_COLS - 1)
            y = random.randint(0, Config.GRID_ROWS - 1)
            
            if (x, y) not in snake_body:
                self.position = (x, y)
                break
    
    def draw(self, surface: pygame.Surface):
        """Draw the food on the given surface."""
        x = self.position[0] * Config.GRID_SIZE
        y = self.position[1] * Config.GRID_SIZE
        
        # Draw as a circle
        center = (x + Config.GRID_SIZE // 2, y + Config.GRID_SIZE // 2)
        radius = Config.GRID_SIZE // 2 - 2
        pygame.draw.circle(surface, Config.RED, center, radius)


class Game:
    """Main game class handling all game logic."""
    
    def __init__(self):
        self.screen = pygame.display.set_mode(
            (Config.WINDOW_WIDTH, Config.WINDOW_HEIGHT)
        )
        pygame.display.set_caption("Snake Clone")
        self.clock = pygame.time.Clock()
        self.font = pygame.font.Font(None, 36)
        self.large_font = pygame.font.Font(None, 72)
        
        self.reset_game()
    
    def reset_game(self):
        """Reset game to initial state."""
        self.snake = Snake()
        self.food = Food()
        self.food.spawn(self.snake.body)
        self.score = 0
        self.speed = Config.INITIAL_SPEED
        self.state = GameState.PLAYING
        self.high_score = self.load_high_score()
    
    def load_high_score(self) -> int:
        """Load high score from file."""
        try:
            with open("high_score.txt", "r") as f:
                return int(f.read().strip())
        except (FileNotFoundError, ValueError):
            return 0
    
    def save_high_score(self):
        """Save high score to file."""
        with open("high_score.txt", "w") as f:
            f.write(str(self.high_score))
    
    def handle_events(self):
        """Handle pygame events."""
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False
            
            if event.type == pygame.KEYDOWN:
                if self.state == GameState.PLAYING:
                    if event.key in (pygame.K_UP, pygame.K_w):
                        self.snake.set_direction(Direction.UP)
                    elif event.key in (pygame.K_DOWN, pygame.K_s):
                        self.snake.set_direction(Direction.DOWN)
                    elif event.key in (pygame.K_LEFT, pygame.K_a):
                        self.snake.set_direction(Direction.LEFT)
                    elif event.key in (pygame.K_RIGHT, pygame.K_d):
                        self.snake.set_direction(Direction.RIGHT)
                    elif event.key == pygame.K_ESCAPE:
                        self.state = GameState.PAUSED
                
                elif self.state == GameState.PAUSED:
                    if event.key == pygame.K_ESCAPE:
                        self.state = GameState.PLAYING
                
                elif self.state == GameState.GAME_OVER:
                    if event.key == pygame.K_r:
                        self.reset_game()
                    elif event.key == pygame.K_q:
                        return False
        
        return True
    
    def update(self):
        """Update game state."""
        if self.state != GameState.PLAYING:
            return
        
        # Move snake
        ate_food = self.snake.update()
        
        if ate_food:
            self.score += 1
            self.food.spawn(self.snake.body)
            self.snake.grow_pending = False
            
            # Increase speed
            if self.speed < Config.MAX_SPEED:
                self.speed += Config.SPEED_INCREMENT
        
        # Check collisions
        if self.snake.check_wall_collision():
            self.game_over()
        elif self.snake.check_self_collision():
            self.game_over()
    
    def game_over(self):
        """Handle game over state."""
        self.state = GameState.GAME_OVER
        if self.score > self.high_score:
            self.high_score = self.score
            self.save_high_score()
    
    def draw_grid(self):
        """Draw the game grid."""
        for x in range(0, Config.WINDOW_WIDTH, Config.GRID_SIZE):
            pygame.draw.line(self.screen, Config.GRAY, (x, 0), (x, Config.WINDOW_HEIGHT))
        for y in range(0, Config.WINDOW_HEIGHT, Config.GRID_SIZE):
            pygame.draw.line(self.screen, Config.GRAY, (0, y), (Config.WINDOW_WIDTH, y))
    
    def draw_ui(self):
        """Draw UI elements (score, etc.)."""
        # Score display
        score_text = self.font.render(f"Score: {self.score}", True, Config.WHITE)
        self.screen.blit(score_text, (10, 10))
        
        # High score display
        high_score_text = self.font.render(f"High Score: {self.high_score}", True, Config.WHITE)
        self.screen.blit(high_score_text, (10, 40))
        
        # Speed display
        speed_text = self.font.render(f"Speed: {self.speed}", True, Config.WHITE)
        self.screen.blit(speed_text, (Config.WINDOW_WIDTH - 120, 10))
    
    def draw_game_over(self):
        """Draw game over screen."""
        # Semi-transparent overlay
        overlay = pygame.Surface((Config.WINDOW_WIDTH, Config.WINDOW_HEIGHT))
        overlay.fill(Config.BLACK)
        overlay.set_alpha(180)
        self.screen.blit(overlay, (0, 0))
        
        # Game Over text
        game_over_text = self.large_font.render("GAME OVER", True, Config.RED)
        text_rect = game_over_text.get_rect(center=(Config.WINDOW_WIDTH // 2, Config.WINDOW_HEIGHT // 2 - 50))
        self.screen.blit(game_over_text, text_rect)
        
        # Final score
        final_score_text = self.font.render(f"Final Score: {self.score}", True, Config.WHITE)
        score_rect = final_score_text.get_rect(center=(Config.WINDOW_WIDTH // 2, Config.WINDOW_HEIGHT // 2 + 20))
        self.screen.blit(final_score_text, score_rect)
        
        # Instructions
        restart_text = self.font.render("Press 'R' to Restart", True, Config.GREEN)
        restart_rect = restart_text.get_rect(center=(Config.WINDOW_WIDTH // 2, Config.WINDOW_HEIGHT // 2 + 70))
        self.screen.blit(restart_text, restart_rect)
        
        quit_text = self.font.render("Press 'Q' to Quit", True, Config.WHITE)
        quit_rect = quit_text.get_rect(center=(Config.WINDOW_WIDTH // 2, Config.WINDOW_HEIGHT // 2 + 110))
        self.screen.blit(quit_text, quit_rect)
    
    def draw_paused(self):
        """Draw paused screen."""
        # Semi-transparent overlay
        overlay = pygame.Surface((Config.WINDOW_WIDTH, Config.WINDOW_HEIGHT))
        overlay.fill(Config.BLACK)
        overlay.set_alpha(180)
        self.screen.blit(overlay, (0, 0))
        
        # Paused text
        paused_text = self.large_font.render("PAUSED", True, Config.YELLOW)
        text_rect = paused_text.get_rect(center=(Config.WINDOW_WIDTH // 2, Config.WINDOW_HEIGHT // 2))
        self.screen.blit(paused_text, text_rect)
        
        # Resume instruction
        resume_text = self.font.render("Press ESC to Resume", True, Config.WHITE)
        resume_rect = resume_text.get_rect(center=(Config.WINDOW_WIDTH // 2, Config.WINDOW_HEIGHT // 2 + 50))
        self.screen.blit(resume_text, resume_rect)
    
    def draw(self):
        """Draw everything."""
        self.screen.fill(Config.BLACK)
        
        # Draw grid
        self.draw_grid()
        
        # Draw game objects
        self.food.draw(self.screen)
        self.snake.draw(self.screen)
        
        # Draw UI
        self.draw_ui()
        
        # Draw state overlays
        if self.state == GameState.GAME_OVER:
            self.draw_game_over()
        elif self.state == GameState.PAUSED:
            self.draw_paused()
        
        pygame.display.flip()
    
    def run(self):
        """Main game loop."""
        running = True
        
        while running:
            running = self.handle_events()
            self.update()
            self.draw()
            self.clock.tick(self.speed)
        
        pygame.quit()
        sys.exit()


def main():
    """Entry point for the Snake game."""
    game = Game()
    game.run()


if __name__ == "__main__":
    main()
