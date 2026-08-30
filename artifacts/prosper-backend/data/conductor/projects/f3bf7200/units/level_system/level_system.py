"""
Level System for Neon Platformer v2.
Handles tilemap loading, collision layers, camera bounds, checkpoints, and level transitions.
Assumes a JSON tilemap format compatible with Tiled (orthogonal).
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple, Any

from player_controller import Player  # type: ignore

# -----------------------------------------------------------------------------
# Data Classes
# -----------------------------------------------------------------------------

@dataclass
class Tile:
    """Represents a single tile in the tilemap."""
    gid: int
    x: int  # tile column
    y: int  # tile row

    @property
    def is_collidable(self) -> bool:
        """Tiles with gid > 0 are collidable (simple rule; override per game)."""
        return self.gid > 0


@dataclass
class CollisionLayer:
    """A layer that contains collidable tiles."""
    name: str
    tiles: List[Tile] = field(default_factory=list)

    def get_collision_tiles(self) -> List[Tile]:
        return [tile for tile in self.tiles if tile.is_collidable]


@dataclass
class Checkpoint:
    """A checkpoint that the player can activate."""
    id: str
    x: float
    y: float
    activated: bool = False


@dataclass
class LevelTransition:
    """Defines a transition to another level."""
    target_level_id: str
    x: float
    y: float
    width: float
    height: float


@dataclass
class CameraBounds:
    """Camera boundary rectangle."""
    x: float
    y: float
    width: float
    height: float


# -----------------------------------------------------------------------------
# Level Class
# -----------------------------------------------------------------------------

class Level:
    """
    Represents a single level in the game.
    Loads tilemap data from a JSON file (Tiled format) and exposes
    collision layers, camera bounds, checkpoints, and transitions.
    """

    def __init__(self, level_id: str, tilemap_path: str):
        self.level_id = level_id
        self.tilemap_path = tilemap_path
        self.tile_width: int = 0
        self.tile_height: int = 0
        self.map_width: int = 0
        self.map_height: int = 0
        self.layers: Dict[str, CollisionLayer] = {}
        self.collision_tiles: List[Tile] = []
        self.checkpoints: List[Checkpoint] = []
        self.transitions: List[LevelTransition] = []
        self.camera_bounds: Optional[CameraBounds] = None
        self._loaded = False

    def load(self) -> None:
        """
        Loads the tilemap from the JSON file and populates all level data.
        Raises FileNotFoundError if the file is missing, or ValueError if the
        JSON structure is invalid.
        """
        try:
            with open(self.tilemap_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
        except FileNotFoundError:
            raise FileNotFoundError(f"Tilemap file not found: {self.tilemap_path}")
        except json.JSONDecodeError as e:
            raise ValueError(f"Invalid JSON in tilemap file: {e}")

        # Basic validation
        required_keys = ['width', 'height', 'tilewidth', 'tileheight', 'layers']
        missing = [k for k in required_keys if k not in data]
        if missing:
            raise ValueError(f"Tilemap missing required keys: {missing}")

        self.map_width = int(data['width'])
        self.map_height = int(data['height'])
        self.tile_width = int(data['tilewidth'])
        self.tile_height = int(data['tileheight'])

        # Parse layers
        self.layers = {}
        self.collision_tiles = []
        for layer_data in data['layers']:
            layer_name = layer_data.get('name', '')
            layer_type = layer_data.get('type', 'tilelayer')
            if layer_type != 'tilelayer':
                continue  # ignore non-tile layers (object layers handled separately)

            # Parse tile data (array of gids, 0 = empty)
            raw_data = layer_data.get('data', [])
            if len(raw_data) != self.map_width * self.map_height:
                raise ValueError(f"Layer '{layer_name}' data length mismatch")

            tiles = []
            for idx, gid in enumerate(raw_data):
                if gid == 0:
                    continue
                x = idx % self.map_width
                y = idx // self.map_width
                tiles.append(Tile(gid=gid, x=x, y=y))

            layer = CollisionLayer(name=layer_name, tiles=tiles)
            self.layers[layer_name] = layer
            # Collect all collidable tiles (simple rule: any tile with gid > 0)
            self.collision_tiles.extend(layer.get_collision_tiles())

        # Parse object layers (checkpoints, transitions, camera bounds)
        for layer_data in data['layers']:
            if layer_data.get('type') != 'objectgroup':
                continue
            obj_layer_name = layer_data.get('name', '')
            for obj in layer_data.get('objects', []):
                obj_type = obj.get('type', '').lower()
                obj_name = obj.get('name', '')
                if obj_type == 'checkpoint':
                    self.checkpoints.append(
                        Checkpoint(
                            id=obj.get('properties', {}).get('id', obj_name),
                            x=float(obj.get('x', 0)),
                            y=float(obj.get('y', 0))
                        )
                    )
                elif obj_type == 'transition':
                    props = obj.get('properties', {})
                    self.transitions.append(
                        LevelTransition(
                            target_level_id=props.get('target_level', ''),
                            x=float(obj.get('x', 0)),
                            y=float(obj.get('y', 0)),
                            width=float(obj.get('width', 0)),
                            height=float(obj.get('height', 0))
                        )
                    )
                elif obj_type == 'camera_bounds':
                    self.camera_bounds = CameraBounds(
                        x=float(obj.get('x', 0)),
                        y=float(obj.get('y', 0)),
                        width=float(obj.get('width', 0)),
                        height=float(obj.get('height', 0))
                    )

        self._loaded = True

    def is_loaded(self) -> bool:
        return self._loaded

    # -------------------------------------------------------------------------
    # Collision Queries
    # -------------------------------------------------------------------------

    def get_collision_tiles_in_rect(self, x: float, y: float, width: float, height: float) -> List[Tile]:
        """
        Returns all collidable tiles that intersect the given rectangle.
        Coordinates are in world pixels.
        """
        if not self._loaded:
            raise RuntimeError("Level not loaded")

        # Convert rectangle to tile range
        start_col = int(x // self.tile_width)
        end_col = int((x + width) // self.tile_width)
        start_row = int(y // self.tile_height)
        end_row = int((y + height) // self.tile_height)

        # Clamp to map boundaries
        start_col = max(0, start_col)
        end_col = min(self.map_width - 1, end_col)
        start_row = max(0, start_row)
        end_row = min(self.map_height - 1, end_row)

        result = []
        for tile in self.collision_tiles:
            if start_col <= tile.x <= end_col and start_row <= tile.y <= end_row:
                result.append(tile)
        return result

    def is_wall_at(self, x: float, y: float) -> bool:
        """Checks if a specific world position is collidable."""
        if not self._loaded:
            raise RuntimeError("Level not loaded")
        col = int(x // self.tile_width)
        row = int(y // self.tile_height)
        # Check bounds
        if col < 0 or col >= self.map_width or row < 0 or row >= self.map_height:
            return True  # outside map = solid
        for tile in self.collision_tiles:
            if tile.x == col and tile.y == row:
                return True
        return False

    # -------------------------------------------------------------------------
    # Camera Bounds
    # -------------------------------------------------------------------------

    def get_camera_bounds(self) -> CameraBounds:
        """Returns camera bounds, defaulting to full map size if not defined."""
        if self.camera_bounds:
            return self.camera_bounds
        return CameraBounds(
            x=0,
            y=0,
            width=self.map_width * self.tile_width,
            height=self.map_height * self.tile_height
        )

    # -------------------------------------------------------------------------
    # Checkpoints
    # -------------------------------------------------------------------------

    def activate_checkpoint(self, checkpoint_id: str) -> bool:
        """Activates a checkpoint by ID. Returns True if found and activated."""
        for cp in self.checkpoints:
            if cp.id == checkpoint_id and not cp.activated:
                cp.activated = True
                return True
        return False

    def get_active_checkpoint(self) -> Optional[Checkpoint]:
        """Returns the most recently activated checkpoint, or None."""
        active = [cp for cp in self.checkpoints if cp.activated]
        if not active:
            return None
        # Assume last activated is the latest (or sort by activation order)
        return active[-1]

    # -------------------------------------------------------------------------
    # Transitions
    # -------------------------------------------------------------------------

    def get_transition_at(self, x: float, y: float) -> Optional[LevelTransition]:
        """Returns the transition whose rectangle contains (x, y)."""
        for trans in self.transitions:
            if (trans.x <= x <= trans.x + trans.width and
                trans.y <= y <= trans.y + trans.height):
                return trans
        return None

    # -------------------------------------------------------------------------
    # Level Management
    # -------------------------------------------------------------------------

    def spawn_player(self, player: Player) -> None:
        """Places the player at the active checkpoint or at a default spawn."""
        checkpoint = self.get_active_checkpoint()
        if checkpoint:
            player.position = (checkpoint.x, checkpoint.y)
        else:
            # Default spawn at left edge, ground level (simplified)
            player.position = (self.tile_width * 2, self.tile_height * (self.map_height - 2))

    def update(self, player: Player, dt: float) -> Optional[str]:
        """
        Updates level logic: checks transitions, returns target level ID if player
        enters a transition zone.
        """
        # Check transitions
        transition = self.get_transition_at(player.x, player.y)
        if transition:
            return transition.target_level_id
        return None


# -----------------------------------------------------------------------------
# Level Manager (optional, for multi-level support)
# -----------------------------------------------------------------------------

class LevelManager:
    """Manages loading and switching between levels."""

    def __init__(self):
        self.levels: Dict[str, Level] = {}
        self.current_level: Optional[Level] = None

    def add_level(self, level: Level) -> None:
        if not level.is_loaded():
            level.load()
        self.levels[level.level_id] = level

    def load_level(self, level_id: str) -> Level:
        if level_id not in self.levels:
            raise KeyError(f"Level '{level_id}' not found")
        self.current_level = self.levels[level_id]
        # Ensure loaded
        if not self.current_level.is_loaded():
            self.current_level.load()
        return self.current_level

    def switch_to(self, level_id: str, player: Player) -> None:
        """Loads a new level and positions the player."""
        new_level = self.load_level(level_id)
        new_level.spawn_player(player)


# -----------------------------------------------------------------------------
# Usage Example (commented out)
# -----------------------------------------------------------------------------
# if __name__ == "__main__":
#     level = Level("level1", "assets/levels/level1.json")
#     level.load()
#
#     player = Player(x=100, y=100)
#     level.spawn_player(player)
#
#     # Check collision at player position
#     if level.is_wall_at(player.x, player.y):
#         print("Player is inside a wall!")
#
#     # Get camera bounds
#     bounds = level.get_camera_bounds()
#
#     # Check for transition
#     target = level.update(player, 1/60)
#     if target:
#         print(f"Transition to {target}")
# ============ END OF FILE ============