import pygame
from input_system import (
    add_keydown_listener,
    remove_keydown_listener,
    add_mouse_click_listener,
    remove_mouse_click_listener
)


class RestartHandler:
    def __init__(self, callback):
        self.callback = callback
        self.button_rect = None

    def attach(self):
        add_keydown_listener(self._on_keydown)
        add_mouse_click_listener(self._on_mouse_click)

    def detach(self):
        remove_keydown_listener(self._on_keydown)
        remove_mouse_click_listener(self._on_mouse_click)

    def set_button_rect(self, rect):
        self.button_rect = rect

    def _on_keydown(self, event):
        if event.key == pygame.K_RETURN:
            self.callback()

    def _on_mouse_click(self, event):
        if event.button == 1 and self.button_rect and self.button_rect.collidepoint(event.pos):
            self.callback()

    def handle_event(self, event):
        # For direct event handling if needed
        if event.type == pygame.KEYDOWN and event.key == pygame.K_RETURN:
            self.callback()
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.button_rect and self.button_rect.collidepoint(event.pos):
                self.callback()