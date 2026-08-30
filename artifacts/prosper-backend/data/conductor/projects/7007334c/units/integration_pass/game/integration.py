"""Integration helpers to wire subsystems together."""

from typing import List, Tuple
import logging

from player_controller import PlayerController
from level_system import Level, Checkpoint
from enemy_ai import EnemySpawner, Enemy

logger = logging.getLogger(__name__)

def create_player_and_level(config) -> Tuple[PlayerController, Level]:
    """Create a player controller and load the initial level."""
    # Level loading (simplified – actual implementation uses level_system)
    level = Level.from_directory(config.level_dir)
    spawn_point = level.player_spawn
    player = PlayerController(spawn_x=spawn_point[0], spawn_y=spawn_point[1])
    logger.info("Player and level initialized")
    return player, level

def attach_enemy_spawner(level: Level, player: PlayerController) -> EnemySpawner:
    """Attach enemy spawner to the level and player."""
    spawner = EnemySpawner(level, player)
    logger.info("Enemy spawner attached")
    return spawner

def validate_system_imports() -> None:
    """Ensure all required modules are importable."""
    # This function is called at startup to fail fast on missing dependencies.
    import player_controller
    import level_system
    import enemy_ai
    import design_subagent
    logger.debug("All subsystem imports verified")