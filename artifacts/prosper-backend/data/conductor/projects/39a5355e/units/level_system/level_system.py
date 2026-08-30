"""
Level System for Neon Platformer v3.

Handles tilemap loading, collision layers, camera bounds, checkpoints,
and level transitions. Designed to work with the player_controller module.

Security: validates file paths and map data structure; no external input is
trusted without checks.
"""

import json
import os
from typing import Dict, List, Optional, Tuple, Union

# Assume pygame is available; if not, raise a clear error.
try:
    import pygame
except ImportError as e:
    raise ImportError("pygame is required for level_system") from e

# Constants for tilemap interpretation
TILE_SIZE = 32
SOLID_TILE_IDS = {1, 2, 3}  # Example: these tile IDs are solid
SPAWN_TILE_ID = 4           # Tile marking player spawn
CHECKPOINT_TILE_ID = 5      # Tile marking a checkpoint
EXIT_TILE_ID = 6            # Tile marking level exit


class Level:
    """Represents a single level with collision, spawn, checkpoints, and exit."""

    def __init__(
        self,
        map_data: Dict,
        tile_size: int = TILE_SIZE,
        name: str = "default",
    ) -> None:
        """
        Initialize a level from parsed JSON map data.

        Args:
            map_data: Dictionary with 'width', 'height', 'layers' (list of
                      dicts with 'name' and 'data' (2D list of tile IDs)),
                      and optionally 'tilesets' (not used here).
            tile_size: Pixel size of each tile.
            name: Level identifier for transitions.
        """
        self.name = name
        self.tile_size = tile_size
        self.width = int(map_data.get("width", 0))
        self.height = int(map_data.get("height", 0))
        if self.width <= 0 or self.height <= 0:
            raise ValueError("Map dimensions must be positive")

        self.layers: Dict[str, List[List[int]]] = {}
        self.collision_rects: List[pygame.Rect] = []
        self.spawn_point: Optional[pygame.Vector2] = None
        self.checkpoints: List[pygame.Vector2] = []
        self.exit_point: Optional[pygame.Vector2] = None

        self._parse_layers(map_data.get("layers", []))

        # Precompute collision rects from solid tiles
        self._build_collision_rects()

    def _parse_layers(self, layers: List[Dict]) -> None:
        """Extract layer data from JSON structure."""
        for layer in layers:
            name = layer.get("name")
            data = layer.get("data")
            if not name or not data:
                continue
            # Validate data shape
            if len(data) != self.height or any(len(row) != self.width for row in data):
                raise ValueError(f"Layer '{name}' dimensions do not match map size")
            self.layers[name] = data

        # If no explicit collision layer, use a default one
        if "collision" not in self.layers:
            # Try to find a layer named 'collision' or 'solid'
            collision_layer = None
            for layer_name in ("collision", "solid"):
                if layer_name in self.layers:
                    collision_layer = self.layers[layer_name]
                    break
            if collision_layer is None:
                # Create empty layer
                collision_layer = [[0] * self.width for _ in range(self.height)]
                self.layers["collision"] = collision_layer

    def _build_collision_rects(self) -> None:
        """Create pygame.Rect objects for every solid tile."""
        collision_data = self.layers.get("collision", [])
        for y in range(self.height):
            for x in range(self.width):
                tile_id = collision_data[y][x]
                if tile_id in SOLID_TILE_IDS:
                    rect = pygame.Rect(
                        x * self.tile_size,
                        y * self.tile_size,
                        self.tile_size,
                        self.tile_size,
                    )
                    self.collision_rects.append(rect)
                elif tile_id == SPAWN_TILE_ID:
                    self.spawn_point = pygame.Vector2(
                        x * self.tile_size + self.tile_size // 2,
                        y * self.tile_size + self.tile_size // 2,
                    )
                elif tile_id == CHECKPOINT_TILE_ID:
                    self.checkpoints.append(
                        pygame.Vector2(
                            x * self.tile_size + self.tile_size // 2,
                            y * self.tile_size + self.tile_size // 2,
                        )
                    )
                elif tile_id == EXIT_TILE_ID:
                    self.exit_point = pygame.Vector2(
                        x * self.tile_size + self.tile_size // 2,
                        y * self.tile_size + self.tile_size // 2,
                    )

        if self.spawn_point is None:
            raise ValueError("Level has no spawn point (tile ID %d)" % SPAWN_TILE_ID)

    def get_collision_rects(self) -> List[pygame.Rect]:
        """Return list of solid rectangles for collision detection."""
        return self.collision_rects

    def get_spawn(self) -> pygame.Vector2:
        """Return the spawn point as a vector (center of tile)."""
        return self.spawn_point.copy()

    def get_checkpoints(self) -> List[pygame.Vector2]:
        """Return list of checkpoint positions."""
        return [cp.copy() for cp in self.checkpoints]

    def get_exit(self) -> Optional[pygame.Vector2]:
        """Return exit point if present."""
        return self.exit_point.copy() if self.exit_point else None


class LevelSystem:
    """
    Central manager for loading, updating, and transitioning between levels.
    """

    def __init__(
        self,
        screen_width: int,
        screen_height: int,
        level_directory: str = "levels",
    ) -> None:
        """
        Initialize the level system.

        Args:
            screen_width: Width of the game viewport.
            screen_height: Height of the game viewport.
            level_directory: Directory containing level JSON files.
        """
        self.screen_width = screen_width
        self.screen_height = screen_height
        self.level_directory = level_directory
        self.current_level: Optional[Level] = None
        self.current_level_name: Optional[str] = None
        self.camera_position = pygame.Vector2(0, 0)
        self.camera_bounds = pygame.Rect(0, 0, 0, 0)
        self.last_checkpoint: Optional[pygame.Vector2] = None
        self.transition_requested: Optional[str] = None

    def load_level(self, level_name: str) -> Level:
        """
        Load a level from a JSON file in the level directory.

        Args:
            level_name: Name of the level (without extension).

        Returns:
            The loaded Level object.

        Raises:
            FileNotFoundError: If the level file does not exist.
            ValueError: If the JSON is malformed or invalid.
        """
        # Validate level name to prevent path traversal
        safe_name = os.path.basename(level_name)
        if safe_name != level_name:
            raise ValueError("Level name contains path separators")
        file_path = os.path.join(self.level_directory, f"{safe_name}.json")
        if not os.path.isfile(file_path):
            raise FileNotFoundError(f"Level file not found: {file_path}")

        try:
            with open(file_path, "r", encoding="utf-8") as f:
                map_data = json.load(f)
        except json.JSONDecodeError as exc:
            raise ValueError(f"Invalid JSON in level file: {exc}") from exc

        level = Level(map_data, name=safe_name)
        self.current_level = level
        self.current_level_name = safe_name
        self.last_checkpoint = level.get_spawn()
        self._compute_camera_bounds()
        return level

    def _compute_camera_bounds(self) -> None:
        """Set camera bounds based on level dimensions and screen size."""
        if self.current_level is None:
            return
        level = self.current_level
        level_width = level.width * level.tile_size
        level_height = level.height * level.tile_size
        # Clamp camera to level edges
        max_x = max(0, level_width - self.screen_width)
        max_y = max(0, level_height - self.screen_height)
        self.camera_bounds = pygame.Rect(0, 0, max_x, max_y)

    def update(self, dt: float) -> None:
        """
        Update the level system. Currently only handles pending transitions.

        Args:
            dt: Time delta in seconds (unused in this basic implementation).
        """
        if self.transition_requested:
            self.load_level(self.transition_requested)
            self.transition_requested = None

    def set_camera_position(self, x: float, y: float) -> None:
        """Clamp and set camera position within bounds."""
        clamped_x = max(self.camera_bounds.left,
                        min(x, self.camera_bounds.right))
        clamped_y = max(self.camera_bounds.top,
                        min(y, self.camera_bounds.bottom))
        self.camera_position.update(clamped_x, clamped_y)

    def get_camera_rect(self) -> pygame.Rect:
        """Return the visible camera rectangle in world coordinates."""
        return pygame.Rect(
            int(self.camera_position.x),
            int(self.camera_position.y),
            self.screen_width,
            self.screen_height,
        )

    def activate_checkpoint(self, player_position: pygame.Vector2) -> bool:
        """
        If the player is near a checkpoint, set it as the respawn point.

        Args:
            player_position: Current player position.

        Returns:
            True if a checkpoint was activated, False otherwise.
        """
        if self.current_level is None:
            return False
        for cp in self.current_level.get_checkpoints():
            if player_position.distance_to(cp) < self.tile_size:
                self.last_checkpoint = cp.copy()
                return True
        return False

    def respawn_position(self) -> pygame.Vector2:
        """Return the position where the player should respawn."""
        if self.last_checkpoint:
            return self.last_checkpoint.copy()
        if self.current_level:
            return self.current_level.get_spawn()
        return pygame.Vector2(0, 0)

    def request_transition(self, level_name: str) -> None:
        """
        Request a transition to another level.

        Args:
            level_name: Name of the target level (without extension).
        """
        # Validate level name to prevent path traversal
        safe_name = os.path.basename(level_name)
        if safe_name != level_name:
            raise ValueError("Level name contains path separators")
        self.transition_requested = safe_name

    def check_exit(self, player_position: pygame.Vector2) -> bool:
        """
        Check if the player has reached the level exit.

        Args:
            player_position: Current player position.

        Returns:
            True if the player is near the exit tile.
        """
        if self.current_level is None:
            return False
        exit_point = self.current_level.get_exit()
        if exit_point is None:
            return False
        return player_position.distance_to(exit_point) < self.tile_size


# ----------------------------------------------------------------------
# Usage example (commented out to avoid execution):
# ----------------------------------------------------------------------
# if __name__ == "__main__":
#     pygame.init()
#     screen = pygame.display.set_mode((800, 600))
#     system = LevelSystem(800, 600, "levels")
#     level = system.load_level("level1")
#     player_pos = level.get_spawn()
#     # ... game loop ...
#     system.update(1/60)
#     system.set_camera_position(player_pos.x - 400, player_pos.y - 300)
#     if system.check_exit(player_pos):
#         system.request_transition("level2")