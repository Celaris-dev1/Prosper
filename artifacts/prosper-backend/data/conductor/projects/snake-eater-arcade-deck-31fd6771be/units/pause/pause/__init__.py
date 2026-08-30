"""Pause service package for Snake Eater Arcade Deck."""

from .api import router
from .services import PauseService

__all__ = ["router", "PauseService"]