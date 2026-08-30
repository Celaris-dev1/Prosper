import pygame
from config_system import get_config


class GameOverDisplay:
    def __init__(self, score, config):
        self.score = score
        self.config = config
        self.alpha = 0
        self.fade_speed = config.get('fade_speed', 0.05)
        self.font = pygame.font.Font(None, config.get('font_size', 36))
        self.small_font = pygame.font.Font(None, config.get('small_font_size', 24))
        self.button_rect = pygame.Rect(0, 0, 200, 50)
        self.button_rect.center = (
            config.get('screen_width', 800) // 2,
            config.get('screen_height', 600) // 2 + 100
        )
        self.is_fading = False

    def start_fade_in(self):
        self.is_fading = True
        self.alpha = 0

    def update(self, dt):
        if self.is_fading:
            self.alpha += self.fade_speed * dt * 60
            if self.alpha >= 1:
                self.alpha = 1
                self.is_fading = False

    def render(self, screen):
        # Semi-transparent overlay
        overlay = pygame.Surface(screen.get_size(), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, int(255 * self.alpha)))
        screen.blit(overlay, (0, 0))

        # Title
        title = self.font.render("Game Over", True, (255, 255, 255))
        screen.blit(title, (
            screen.get_width() // 2 - title.get_width() // 2,
            screen.get_height() // 2 - 100
        ))

        # Score
        score_text = self.small_font.render(f"Score: {self.score}", True, (255, 255, 255))
        screen.blit(score_text, (
            screen.get_width() // 2 - score_text.get_width() // 2,
            screen.get_height() // 2 - 50
        ))

        # Restart button
        pygame.draw.rect(screen, (0, 128, 0), self.button_rect)
        button_text = self.small_font.render("Restart", True, (255, 255, 255))
        screen.blit(button_text, (
            self.button_rect.centerx - button_text.get_width() // 2,
            self.button_rect.centery - button_text.get_height() // 2
        ))

    def cleanup(self):
        # No resources to free
        pass