"""
Level System for Neon Platformer.

Handles tilemap loading, collision layers, camera bounds, checkpoint system,
and level transitions. Designed to be framework-agnostic (pure Python logic)
so it can be integrated into a Phaser or other game engine via adapters.

Dependencies:
    - player_controller: provides PlayerController (imported for type hints only)
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Union

import json
import logging

logger = logging.getLogger(__name__)


class LevelLoadError(Exception):
    """Raised when a tilemap cannot be loaded or parsed."""


@dataclass
class Tile:
    """A single tile in the tilemap."""
    id: int
    solid: bool = False
    metadata: Dict[str, Union[str, int, bool]] = field(default_factory=dict)


@dataclass
class CollisionLayer:
    """A 2D grid of tiles that affect physics."""
    name: str
    width: int
    height: int
    grid: List[List[Optional[Tile]]] = field(init=False)

    def __post_init__(self) -> None:
        self.grid = [[None for _ in range(self.width)] for _ in range(self.height)]

    def set_tile(self, x: int, y: int, tile: Optional[Tile]) -> None:
        """Set a tile at grid position (x, y). Validates bounds."""
        if not (0 <= x < self.width and 0 <= y < self.height):
            raise IndexError(f"Tile position ({x}, {y}) out of bounds for layer '{self.name}'")
        self.grid[y][x] = tile

    def is_solid_at(self, x: int, y: int) -> bool:
        """Return True if the tile at (x, y) is solid."""
        if not (0 <= x < self.width and 0 <= y < self.height):
            return False  # Outside map is non-solid (or handled by bounds)
        tile = self.grid[y][x]
        return tile is not None and tile.solid


@dataclass
class CameraBounds:
    """Rectangular bounds within which the camera is confined."""
    min_x: float
    min_y: float
    max_x: float
    max_y: float

    def clamp(self, x: float, y: float) -> Tuple[float, float]:
        """Return (x, y) clamped to the bounds."""
        return max(self.min_x, min(x, self.max_x)), max(self.min_y, min(y, self.max_y))


@dataclass
class Checkpoint:
    """A respawn point that can be activated."""
    id: str
    x: float
    y: float
    activated: bool = False

    def activate(self) -> None:
        self.activated = True
        logger.debug("Checkpoint '%s' activated at (%f, %f)", self.id, self.x, self.y)


class CheckpointSystem:
    """Manages a collection of checkpoints and tracks the last activated one."""
    def __init__(self) -> None:
        self._checkpoints: Dict[str, Checkpoint] = {}
        self._last_activated: Optional[Checkpoint] = None

    def add_checkpoint(self, checkpoint: Checkpoint) -> None:
        if checkpoint.id in self._checkpoints:
            raise ValueError(f"Checkpoint with id '{checkpoint.id}' already exists")
        self._checkpoints[checkpoint.id] = checkpoint

    def activate(self, checkpoint_id: str) -> None:
        cp = self._checkpoints.get(checkpoint_id)
        if cp is None:
            raise KeyError(f"Checkpoint '{checkpoint_id}' not found")
        cp.activate()
        self._last_activated = cp

    def get_respawn_point(self) -> Tuple[float, float]:
        """Return the coordinates of the last activated checkpoint, or (0,0) if none."""
        if self._last_activated is None:
            return (0.0, 0.0)
        return (self._last_activated.x, self._last_activated.y)

    def reset_all(self) -> None:
        """Deactivate all checkpoints (used on new game)."""
        for cp in self._checkpoints.values():
            cp.activated = False
        self._last_activated = None


@dataclass
class LevelTransition:
    """Defines a trigger zone that transitions to another level."""
    trigger_rect: Tuple[float, float, float, float]  # (x, y, w, h)
    target_level: str
    spawn_point: Tuple[float, float] = (0.0, 0.0)

    def contains(self, x: float, y: float) -> bool:
        rx, ry, rw, rh = self.trigger_rect
        return rx <= x <= rx + rw and ry <= y <= ry + rh


class LevelSystem:
    """Core level management: loads tilemaps, builds collision layers, manages camera bounds and transitions."""

    def __init__(self, player_controller) -> None:
        """
        Args:
            player_controller: The player controller instance (for respawn/transition hooks).
        """
        self._player = player_controller
        self._collision_layers: Dict[str, CollisionLayer] = {}
        self._camera_bounds: Optional[CameraBounds] = None
        self._checkpoints = CheckpointSystem()
        self._transitions: List[LevelTransition] = []
        self._current_level: Optional[str] = None

    def load_level(self, level_file: Union[str, Path]) -> None:
        """
        Load a level from a JSON file.

        Expected JSON structure:
        {
            "name": "level_1",
            "width": 100,
            "height": 30,
            "tile_size": 32,
            "layers": [
                {
                    "name": "ground",
                    "solid": true,
                    "tiles": [[1,1,0, ...], ...]  // 2D array of tile IDs (0 = empty)
                }
            ],
            "camera_bounds": {"min_x":0, "min_y":0, "max_x":3200, "max_y":960},
            "checkpoints": [{"id":"cp1","x":100,"y":200}],
            "transitions": [
                {"trigger_rect":[0,0,50,50], "target_level":"level_2", "spawn_point":[10,10]}
            ]
        }

        Raises:
            LevelLoadError: if the file is missing, malformed, or invalid.
        """
        try:
            with open(level_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
        except (IOError, OSError) as e:
            raise LevelLoadError(f"Could not read level file '{level_file}': {e}") from e
        except json.JSONDecodeError as e:
            raise LevelLoadError(f"Invalid JSON in '{level_file}': {e}") from e

        # Validate required fields
        required = {"name", "width", "height", "tile_size", "layers"}
        missing = required - data.keys()
        if missing:
            raise LevelLoadError(f"Level file missing required fields: {', '.join(missing)}")

        self._current_level = data["name"]
        width = int(data["width"])
        height = int(data["height"])

        # Build collision layers
        self._collision_layers.clear()
        for layer_data in data.get("layers", []):
            layer_name = layer_data.get("name")
            if not layer_name:
                logger.warning("Layer without name in level '%s' ignored", self._current_level)
                continue
            solid = bool(layer_data.get("solid", False))
            layer = CollisionLayer(layer_name, width, height)

            raw_tiles = layer_data.get("tiles", [])
            if len(raw_tiles) != height:
                raise LevelLoadError(f"Layer '{layer_name}' row count mismatch")
            for y, row in enumerate(raw_tiles):
                if len(row) != width:
                    raise LevelLoadError(f"Layer '{layer_name}' column count mismatch at row {y}")
                for x, tile_id in enumerate(row):
                    if tile_id != 0:
                        # Create a tile (could look up tile metadata from a tileset later)
                        layer.set_tile(x, y, Tile(id=tile_id, solid=solid))

            self._collision_layers[layer_name] = layer

        # Camera bounds
        cb = data.get("camera_bounds")
        if cb:
            self._camera_bounds = CameraBounds(
                min_x=float(cb["min_x"]),
                min_y=float(cb["min_y"]),
                max_x=float(cb["max_x"]),
                max_y=float(cb["max_y"])
            )
        else:
            self._camera_bounds = None

        # Checkpoints
        self._checkpoints.reset_all()
        for cp in data.get("checkpoints", []):
            self._checkpoints.add_checkpoint(
                Checkpoint(
                    id=str(cp["id"]),
                    x=float(cp["x"]),
                    y=float(cp["y"])
                )
            )

        # Transitions
        self._transitions.clear()
        for tr in data.get("transitions", []):
            rect = tuple(float(v) for v in tr["trigger_rect"])
            self._transitions.append(
                LevelTransition(
                    trigger_rect=rect,
                    target_level=str(tr["target_level"]),
                    spawn_point=tuple(float(v) for v in tr.get("spawn_point", [0, 0]))
                )
            )

        logger.info("Level '%s' loaded successfully", self._current_level)

    def get_collision_layer(self, name: str) -> Optional[CollisionLayer]:
        """Return a named collision layer, or None if it doesn't exist."""
        return self._collision_layers.get(name)

    def is_solid(self, x: int, y: int, layer_name: str = "ground") -> bool:
        """Check if a tile is solid at world coordinates (converted to tile grid)."""
        layer = self._collision_layers.get(layer_name)
        if layer is None:
            logger.warning("Collision layer '%s' not found", layer_name)
            return False
        # Convert world coords to tile coords (assuming tile size from level, but we don't store it here)
        # This is a simplification; in real usage the tile size would be passed or stored.
        # For now we assume tile size is 32 (common default).
        tile_x = int(x // 32)
        tile_y = int(y // 32)
        return layer.is_solid_at(tile_x, tile_y)

    def clamp_camera(self, x: float, y: float) -> Tuple[float, float]:
        """Clamp camera position to the level's camera bounds."""
        if self._camera_bounds is None:
            return (x, y)
        return self._camera_bounds.clamp(x, y)

    def activate_checkpoint(self, checkpoint_id: str) -> None:
        """Activate a checkpoint and update the respawn point."""
        self._checkpoints.activate(checkpoint_id)

    def get_respawn_point(self) -> Tuple[float, float]:
        """Get the current respawn point."""
        return self._checkpoints.get_respawn_point()

    def check_transitions(self, x: float, y: float) -> Optional[LevelTransition]:
        """Return the first transition whose trigger rect contains (x, y)."""
        for trans in self._transitions:
            if trans.contains(x, y):
                return trans
        return None

    def handle_player_death(self) -> None:
        """Respawn the player at the last activated checkpoint."""
        spawn = self.get_respawn_point()
        # Assuming PlayerController has a respawn(x, y) method
        if hasattr(self._player, 'respawn'):
            self._player.respawn(*spawn)
        else:
            logger.warning("PlayerController has no respawn method; cannot respawn")

    def handle_level_transition(self, transition: LevelTransition) -> None:
        """
        Perform a level transition. In a real game this would load the target level
        and place the player at the spawn point. Here we just log it.
        """
        logger.info("Transitioning to level '%s' at spawn %s", transition.target_level, transition.spawn_point)
        # Actual implementation would call a scene manager


# ========== Usage Example ==========
if __name__ == "__main__":
    import os
    import tempfile

    # Create a dummy player controller with a respawn method
    class DummyPlayer:
        def respawn(self, x, y):
            print(f"Player respawned at ({x}, {y})")

    # Create a sample level JSON
    sample_level = {
        "name": "test_level",
        "width": 10,
        "height": 5,
        "tile_size": 32,
        "layers": [
            {
                "name": "ground",
                "solid": True,
                "tiles": [
                    [1,1,1,1,1,1,1,1,1,1],
                    [1,0,0,0,0,0,0,0,0,1],
                    [1,0,0,0,0,0,0,0,0,1],
                    [1,0,0,0,0,0,0,0,0,1],
                    [1,1,1,1,1,1,1,1,1,1]
                ]
            }
        ],
        "camera_bounds": {"min_x": 0, "min_y": 0, "max_x": 320, "max_y": 160},
        "checkpoints": [{"id": "start", "x": 32, "y": 96}],
        "transitions": [
            {"trigger_rect": [0, 0, 32, 32], "target_level": "next", "spawn_point": [64, 64]}
        ]
    }

    with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
        json.dump(sample_level, f)
        temp_path = f.name

    try:
        player = DummyPlayer()
        level_sys = LevelSystem(player)
        level_sys.load_level(temp_path)

        print("Collision at (0,0):", level_sys.is_solid(0, 0))
        print("Collision at (32,32):", level_sys.is_solid(32, 32))

        cam = level_sys.clamp_camera(500, 500)
        print("Camera clamped to:", cam)

        level_sys.activate_checkpoint("start")
        print("Respawn point:", level_sys.get_respawn_point())

        trans = level_sys.check_transitions(10, 10)
        if trans:
            level_sys.handle_level_transition(trans)
    finally:
        os.unlink(temp_path)