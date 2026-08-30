"""Tilemap loader and validator for the Neon Platformer level system.

Loads a JSON tilemap, validates structure, and provides an interface for
collision layers and object placement. All external input is sanitized.
"""
import json
import os
from typing import Dict, List, Optional, Tuple, Any


class TilemapError(Exception):
    """Raised when tilemap data is malformed or missing required fields."""


class Tilemap:
    """Represents a parsed and validated tilemap."""

    def __init__(self, data: Dict[str, Any]) -> None:
        self._validate(data)
        self.width = data["width"]
        self.height = data["height"]
        self.tilewidth = data["tilewidth"]
        self.tileheight = data["tileheight"]
        self.layers = data["layers"]
        self.tilesets = data.get("tilesets", [])
        self.properties = data.get("properties", {})
        self._collision_layer_names = self._extract_collision_layers()

    def _validate(self, data: Dict[str, Any]) -> None:
        required = ("width", "height", "tilewidth", "tileheight", "layers")
        if not all(k in data for k in required):
            raise TilemapError("Missing required tilemap fields")
        if not isinstance(data["width"], int) or data["width"] <= 0:
            raise TilemapError("width must be a positive integer")
        if not isinstance(data["height"], int) or data["height"] <= 0:
            raise TilemapError("height must be a positive integer")
        if not isinstance(data["tilewidth"], int) or data["tilewidth"] <= 0:
            raise TilemapError("tilewidth must be a positive integer")
        if not isinstance(data["tileheight"], int) or data["tileheight"] <= 0:
            raise TilemapError("tileheight must be a positive integer")
        if not isinstance(data["layers"], list) or len(data["layers"]) == 0:
            raise TilemapError("layers must be a non‑empty list")

    def _extract_collision_layers(self) -> List[str]:
        """Identify layers marked as collision layers via properties."""
        collision_layers = []
        for layer in self.layers:
            props = layer.get("properties", {})
            if props.get("collision") is True:
                collision_layers.append(layer["name"])
        return collision_layers

    def get_collision_layers(self) -> List[str]:
        """Return names of layers that block movement."""
        return list(self._collision_layer_names)

    def is_collision_tile(self, layer_name: str, x: int, y: int) -> bool:
        """Check if the tile at (x, y) in the given layer is solid.

        Coordinates are in tile units, 0‑based. Returns False if out of bounds.
        """
        if layer_name not in self._collision_layer_names:
            return False
        layer = self._find_layer(layer_name)
        if layer is None:
            return False
        if x < 0 or y < 0 or x >= self.width or y >= self.height:
            return False
        idx = y * self.width + x
        if idx >= len(layer["data"]):
            return False
        # Tile ID 0 is empty; any non‑zero tile is solid if the layer is collision
        return layer["data"][idx] != 0

    def _find_layer(self, name: str) -> Optional[Dict[str, Any]]:
        for layer in self.layers:
            if layer["name"] == name:
                return layer
        return None

    @classmethod
    def from_file(cls, path: str) -> "Tilemap":
        """Load a tilemap from a JSON file. Path is validated to prevent traversal."""
        if not path or not isinstance(path, str):
            raise TilemapError("Invalid path")
        # Basic path traversal protection
        if ".." in path or path.startswith("/"):
            raise TilemapError("Unsafe path")
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
        except (json.JSONDecodeError, OSError) as e:
            raise TilemapError(f"Failed to load tilemap: {e}") from e
        return cls(data)


# Example usage (commented out)
# tilemap = Tilemap.from_file("assets/levels/level1.json")
# collision_layer = tilemap.get_collision_layers()[0]
# solid = tilemap.is_collision_tile(collision_layer, 5, 3)
=== FILE: systems/level_system/checkpoint.py ===
"""Checkpoint system for the Neon Platformer.

Manages the player's respawn position and activated checkpoints.
"""
from typing import Tuple, Optional


class Checkpoint:
    """A single checkpoint with a position and activation state."""

    def __init__(self, x: float, y: float, checkpoint_id: str) -> None:
        self.x = x
        self.y = y
        self.id = checkpoint_id
        self.activated = False

    def activate(self) -> None:
        """Mark this checkpoint as the active respawn point."""
        self.activated = True

    def get_position(self) -> Tuple[float, float]:
        """Return the checkpoint's world coordinates."""
        return (self.x, self.y)


class CheckpointManager:
    """Tracks active checkpoint and provides respawn logic."""

    def __init__(self) -> None:
        self._checkpoints: dict[str, Checkpoint] = {}
        self._active: Optional[Checkpoint] = None

    def add_checkpoint(self, checkpoint: Checkpoint) -> None:
        """Register a checkpoint. Validates that the ID is unique."""
        if checkpoint.id in self._checkpoints:
            raise ValueError(f"Checkpoint ID '{checkpoint.id}' already exists")
        self._checkpoints[checkpoint.id] = checkpoint

    def activate(self, checkpoint_id: str) -> None:
        """Activate a checkpoint by ID. Raises ValueError if not found."""
        checkpoint = self._checkpoints.get(checkpoint_id)
        if checkpoint is None:
            raise ValueError(f"Checkpoint '{checkpoint_id}' not found")
        checkpoint.activate()
        self._active = checkpoint

    def get_respawn_position(self) -> Tuple[float, float]:
        """Return the position of the active checkpoint, or (0, 0) if none."""
        if self._active is None:
            return (0.0, 0.0)
        return self._active.get_position()

    def has_active(self) -> bool:
        """Return True if a checkpoint has been activated."""
        return self._active is not None

    def reset(self) -> None:
        """Deactivate all checkpoints (used on level restart)."""
        self._active = None
        for cp in self._checkpoints.values():
            cp.activated = False
=== FILE: systems/level_system/camera.py ===
"""Camera controller with bounds clamping and smooth follow."""

from typing import Tuple


class Camera:
    """Manages viewport position and follows a target within world bounds."""

    def __init__(
        self,
        view_width: int,
        view_height: int,
        world_width: int,
        world_height: int,
        follow_speed: float = 0.1,
    ) -> None:
        if view_width <= 0 or view_height <= 0:
            raise ValueError("View dimensions must be positive")
        if world_width < view_width or world_height < view_height:
            raise ValueError("World must be at least as large as the view")
        self.view_width = view_width
        self.view_height = view_height
        self.world_width = world_width
        self.world_height = world_height
        self.follow_speed = follow_speed
        self.x = 0.0
        self.y = 0.0

    def follow(self, target_x: float, target_y: float) -> None:
        """Smoothly move the camera toward the target, clamped to world bounds."""
        # Interpolate
        self.x += (target_x - self.x) * self.follow_speed
        self.y += (target_y - self.y) * self.follow_speed
        # Clamp
        self._clamp()

    def snap_to(self, target_x: float, target_y: float) -> None:
        """Instantly move camera to target (e.g., on level start)."""
        self.x = target_x
        self.y = target_y
        self._clamp()

    def _clamp(self) -> None:
        """Keep camera within world bounds."""
        max_x = self.world_width - self.view_width
        max_y = self.world_height - self.view_height
        self.x = max(0, min(self.x, max_x))
        self.y = max(0, min(self.y, max_y))

    def get_position(self) -> Tuple[float, float]:
        """Return the camera's top‑left corner."""
        return (self.x, self.y)
=== FILE: systems/level_system/level_manager.py ===
"""Level manager orchestrating tilemap loading, camera, checkpoints, and transitions."""

from typing import Optional, Tuple
from .tilemap import Tilemap
from .checkpoint import Checkpoint, CheckpointManager
from .camera import Camera


class LevelManager:
    """Handles level lifecycle, transitions, and global state."""

    def __init__(self, view_width: int, view_height: int) -> None:
        self.view_width = view_width
        self.view_height = view_height
        self.current_level: Optional[str] = None
        self.tilemap: Optional[Tilemap] = None
        self.camera: Optional[Camera] = None
        self.checkpoints = CheckpointManager()
        self._level_data: dict[str, dict] = {}  # level_id -> metadata

    def register_level(self, level_id: str, tilemap_path: str, spawn: Tuple[float, float]) -> None:
        """Register a level with its tilemap file and spawn point."""
        if not level_id or not tilemap_path:
            raise ValueError("level_id and tilemap_path must be non‑empty")
        if level_id in self._level_data:
            raise ValueError(f"Level '{level_id}' already registered")
        self._level_data[level_id] = {
            "tilemap_path": tilemap_path,
            "spawn": spawn,
        }

    def load_level(self, level_id: str) -> None:
        """Load a registered level, set up tilemap, camera, and checkpoints."""
        if level_id not in self._level_data:
            raise ValueError(f"Level '{level_id}' not registered")
        data = self._level_data[level_id]
        self.tilemap = Tilemap.from_file(data["tilemap_path"])
        self.current_level = level_id

        # Camera bounds from tilemap pixel dimensions
        world_width = self.tilemap.width * self.tilemap.tilewidth
        world_height = self.tilemap.height * self.tilemap.tileheight
        self.camera = Camera(self.view_width, self.view_height, world_width, world_height)

        # Spawn checkpoint
        spawn_x, spawn_y = data["spawn"]
        self.checkpoints.reset()
        self.checkpoints.add_checkpoint(Checkpoint(spawn_x, spawn_y, "spawn"))
        self.checkpoints.activate("spawn")

    def transition_to(self, level_id: str) -> None:
        """Transition to another level, preserving active checkpoint if desired."""
        # In a full implementation, this would handle cross‑level persistence.
        self.load_level(level_id)

    def get_spawn_position(self) -> Tuple[float, float]:
        """Return the current respawn position."""
        return self.checkpoints.get_respawn_position()

    def is_solid(self, pixel_x: float, pixel_y: float) -> bool:
        """Check collision at a pixel position using the active tilemap."""
        if self.tilemap is None:
            return False
        tile_x = int(pixel_x // self.tilemap.tilewidth)
        tile_y = int(pixel_y // self.tilemap.tileheight)
        for layer_name in self.tilemap.get_collision_layers():
            if self.tilemap.is_collision_tile(layer_name, tile_x, tile_y):
                return True
        return False
=== FILE: systems/level_system/__init__.py ===
"""Exports for the level system package."""
from .level_manager import LevelManager
from .tilemap import Tilemap, TilemapError
from .checkpoint import Checkpoint, CheckpointManager
from .camera import Camera

__all__ = [
    "LevelManager",
    "Tilemap",
    "TilemapError",
    "Checkpoint",
    "CheckpointManager",
    "Camera",
]