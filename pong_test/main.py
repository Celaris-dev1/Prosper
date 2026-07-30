# main.py
"""
Complete Pong Clone in Pygame
=============================
Features:
- pygame.init() initialization
- 60 FPS game loop with clock.tick(60)
- Paddle class with movement and boundary checking
- Ball class with physics and collision detection
- Collision detection between ball and paddles
- Score rendering with font
- Win condition (first to 5 points)
"""

import pygame
import sys

# Initialize Pygame
pygame.init()

# Screen dimensions
SCREEN_WIDTH = 800
SCREEN_HEIGHT = 600
screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
pygame.display.set_caption("Pong Clone")

# Colors
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)

# Fonts
FONT = pygame.font.Font(None, 72)
SMALL_FONT = pygame.font.Font(None, 36)

# Paddle settings
PADDLE_WIDTH = 15
PADDLE_HEIGHT = 100
PADDLE_SPEED = 8

class Paddle(pygame.Rect):
    """Paddle class extending pygame.Rect for easy collision detection."""

    def __init__(self, x, y):
        super().__init__(x, y, PADDLE_WIDTH, PADDLE_HEIGHT)
        self.speed = PADDLE_SPEED
        self.score = 0

    def move_up(self):
        self.y -= self.speed
        if self.y < 0:
            self.y = 0

    def move_down(self):
        self.y += self.speed
        if self.y > SCREEN_HEIGHT - PADDLE_HEIGHT:
            self.y = SCREEN_HEIGHT - PADDLE_HEIGHT

    def draw(self, surface):
        pygame.draw.rect(surface, WHITE, self)


# Ball settings
BALL_SIZE = 15
BALL_SPEED = 6

class Ball(pygame.Rect):
    """Ball class with physics and collision detection."""

    def __init__(self):
        super().__init__(
            SCREEN_WIDTH // 2 - BALL_SIZE // 2,
            SCREEN_HEIGHT // 2 - BALL_SIZE // 2,
            BALL_SIZE,
            BALL_SIZE
        )
        self.x_speed = BALL_SPEED
        self.y_speed = BALL_SPEED

    def move(self):
        """Move ball and handle top/bottom wall collisions."""
        self.x += self.x_speed
        self.y += self.y_speed

        # Top wall collision
        if self.y <= 0:
            self.y = 0
            self.y_speed *= -1
        # Bottom wall collision
        elif self.y >= SCREEN_HEIGHT - BALL_SIZE:
            self.y = SCREEN_HEIGHT - BALL_SIZE
            self.y_speed *= -1

    def reset(self, direction=1):
        """Reset ball to center with given direction."""
        self.x = SCREEN_WIDTH // 2 - BALL_SIZE // 2
        self.y = SCREEN_HEIGHT // 2 - BALL_SIZE // 2
        self.x_speed = BALL_SPEED * direction
        self.y_speed = BALL_SPEED

    def check_paddle_collision(self, paddle):
        """Check and handle paddle collision."""
        if self.colliderect(paddle):
            # Only bounce if ball is moving toward paddle
            if (self.x_speed < 0 and self.x < paddle.x + PADDLE_WIDTH) or \
               (self.x_speed > 0 and self.x > paddle.x - BALL_SIZE):
                self.x_speed *= -1
                # Add slight angle based on where ball hits paddle
                hit_pos = (self.centery - paddle.centery) / (PADDLE_HEIGHT / 2)
                self.y_speed = BALL_SPEED * hit_pos
                return True
        return False

    def draw(self, surface):
        pygame.draw.ellipse(surface, WHITE, self)


def draw_score(surface, score1, score2):
    """Render and draw scores."""
    score_text = FONT.render(f"{score1}  -  {score2}", True, WHITE)
    text_rect = score_text.get_rect(center=(SCREEN_WIDTH // 2, 50))
    surface.blit(score_text, text_rect)


def draw_center_line(surface):
    """Draw the center dashed line."""
    dash_length = 20
    gap = 10
    x = SCREEN_WIDTH // 2 - 2
    for y in range(0, SCREEN_HEIGHT, dash_length + gap):
        pygame.draw.rect(surface, WHITE, (x, y, 4, dash_length))


def draw_win_message(surface, winner):
    """Draw win message."""
    win_text = FONT.render(f"Player {winner} Wins!", True, WHITE)
    text_rect = win_text.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2))
    surface.blit(win_text, text_rect)

    restart_text = SMALL_FONT.render("Press SPACE to restart or ESC to quit", True, WHITE)
    restart_rect = restart_text.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 + 60))
    surface.blit(restart_text, restart_rect)


def main():
    """Main game function."""
    clock = pygame.time.Clock()

    # Create game objects
    paddle1 = Paddle(20, SCREEN_HEIGHT // 2 - PADDLE_HEIGHT // 2)
    paddle2 = Paddle(SCREEN_WIDTH - 35, SCREEN_HEIGHT // 2 - PADDLE_HEIGHT // 2)
    ball = Ball()

    # Game state
    game_over = False
    winner = None

    while True:
        # Event handling
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            elif event.type == pygame.KEYDOWN:
                if game_over:
                    if event.key == pygame.K_SPACE:
                        # Restart game
                        paddle1.y = SCREEN_HEIGHT // 2 - PADDLE_HEIGHT // 2
                        paddle2.y = SCREEN_HEIGHT // 2 - PADDLE_HEIGHT // 2
                        paddle1.score = 0
                        paddle2.score = 0
                        ball.reset()
                        game_over = False
                        winner = None
                    elif event.key == pygame.K_ESCAPE:
                        pygame.quit()
                        sys.exit()

        if not game_over:
            # Paddle movement
            keys = pygame.key.get_pressed()
            if keys[pygame.K_w]:
                paddle1.move_up()
            if keys[pygame.K_s]:
                paddle1.move_down()
            if keys[pygame.K_UP]:
                paddle2.move_up()
            if keys[pygame.K_DOWN]:
                paddle2.move_down()

            # Ball movement
            ball.move()

            # Ball-paddle collisions
            ball.check_paddle_collision(paddle1)
            ball.check_paddle_collision(paddle2)

            # Scoring
            if ball.x < 0:
                paddle2.score += 1
                ball.reset(1)
                if paddle2.score >= 5:
                    game_over = True
                    winner = 2
            elif ball.x > SCREEN_WIDTH - BALL_SIZE:
                paddle1.score += 1
                ball.reset(-1)
                if paddle1.score >= 5:
                    game_over = True
                    winner = 1

        # Rendering
        screen.fill(BLACK)
        draw_center_line(screen)
        paddle1.draw(screen)
        paddle2.draw(screen)
        ball.draw(screen)
        draw_score(screen, paddle1.score, paddle2.score)

        if game_over:
            draw_win_message(screen, winner)

        pygame.display.flip()
        clock.tick(60)  # 60 FPS


if __name__ == "__main__":
    main()