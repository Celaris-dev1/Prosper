"""Scene Manager package for Snake Eater Reborn v11.

This package provides the scene management layer for the game,
including boot, gameplay, and game-over scenes, plus a manager
to orchestrate transitions and lifecycle.
"""

from .scene import Scene
from .boot_scene import BootScene
from .game_scene import GameScene
from .gameover_scene import GameOverScene
from .manager import SceneManager

__all__ = [
    "Scene",
    "BootScene",
    "GameScene",
    "GameOverScene",
    "SceneManager",
]