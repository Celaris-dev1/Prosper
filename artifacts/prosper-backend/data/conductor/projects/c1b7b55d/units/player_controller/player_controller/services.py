import pygame

class PlayerController:
    def __init__(self, game):
        self.game = game
        self.player_speed = 5
        self.jump_force = -15
        self.gravity = 1
        self.velocity_y = 0
        self.on_ground = False
        self.jump_cooldown = 0  # Rate limiting for jumps

    def update(self, keys):
        if keys[pygame.K_RIGHT]:
            self.game.player.rect.x += self.player_speed
        if keys[pygame.K_LEFT]:
            self.game.player.rect.x -= self.player_speed

        # Jump with rate limiting
        if keys[pygame.K_SPACE] and self.on_ground and self.jump_cooldown == 0:
            self.velocity_y = self.jump_force
            self.on_ground = False
            self.jump_cooldown = 30  # 30 frames cooldown
        elif self.jump_cooldown > 0:
            self.jump_cooldown -= 1

        # Apply gravity
        self.velocity_y += self.gravity
        self.game.player.rect.y += self.velocity_y

        # Check for ground collision (simplified for demo)
        if self.game.player.rect.bottom >= self.game.screen.get_height():
            self.game.player.rect.bottom = self.game.screen.get_height()
            self.on_ground = True
            self.velocity_y = 0
        else:
            self.on_ground = False

    def validate_input(self, keys):
        # Basic input validation (ensure keys are recognized)
        valid_keys = [pygame.K_RIGHT, pygame.K_LEFT, pygame.K_SPACE]
        for key in keys:
            if key not in valid_keys:
                raise ValueError("Invalid input key")