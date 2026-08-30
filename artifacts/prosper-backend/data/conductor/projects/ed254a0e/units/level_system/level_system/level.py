"""Level definition and manager."""
from pathlib import Path
from typing import Dict, List, Optional

from .tilemap import Tilemap, TilemapError
from .collision import CollisionLayer
from .camera import CameraBounds
from .checkpoint import Checkpoint


class Level:
    """A complete level with tilemap, collision, camera, and checkpoints."""

    def __init__(
        self,
        level_id: str,
        tilemap: Tilemap,
        collision_layer: CollisionLayer,
        camera_bounds: CameraBounds,
        checkpoints: List[Checkpoint] = None,
        next_level_id: Optional[str] = None,
    ):
        self.level_id = level_id
        self.tilemap = tilemap
        self.collision_layer = collision_layer
        self.camera_bounds = camera_bounds
        self.checkpoints = checkpoints if checkpoints is not None else []
        self.next_level_id = next_level_id

    def get_checkpoint(self, checkpoint_id: str) -> Optional[Checkpoint]:
        for cp in self.checkpoints:
            if cp.id == checkpoint_id:
                return cp
        return None

    def activate_checkpoint(self, checkpoint_id: str) -> bool:
        cp = self.get_checkpoint(checkpoint_id)
        if cp:
            cp.activate()
            return True
        return False

    def deactivate_all_checkpoints(self) -> None:
        for cp in self.checkpoints:
            cp.deactivate()

    def get_active_checkpoint(self) -> Optional[Checkpoint]:
        for cp in self.checkpoints:
            if cp.is_active():
                return cp
        return None


class LevelManager:
    """Loads and manages levels."""

    def __init__(self, levels_dir: str | Path):
        self.levels_dir = Path(levels_dir)
        self.levels: Dict[str, Level] = {}
        self.current_level_id: Optional[str] = None

    def load_level(self, level_id: str) -> Level:
        """Load a level from a JSON file in levels_dir."""
        level_file = self.levels_dir / f"{level_id}.json"
        if not level_file.exists():
            raise TilemapError(f"Level file not found: {level_file}")

        import json
        try:
            with level_file.open("r", encoding="utf-8") as f:
                data = json.load(f)
        except json.JSONDecodeError as e:
            raise TilemapError(f"Invalid JSON in {level_file}: {e}") from e

        # Validate required fields
        required = ["tilemap", "collision", "camera"]
        for field in required:
            if field not in data:
                raise TilemapError(f"Missing required field '{field}' in level {level_id}")

        # Tilemap
        tilemap = Tilemap.from_dict(data["tilemap"])

        # Collision layer
        collision_data = data["collision"]
        solid = set(collision_data.get("solid_tiles", []))
        hazard = set(collision_data.get("hazard_tiles", []))
        collision = CollisionLayer(solid, hazard)

        # Camera bounds
        cam = data["camera"]
        camera = CameraBounds(
            min_x=cam.get("min_x", 0.0),
            max_x=cam.get("max_x", tilemap.width * tilemap.tile_size),
            min_y=cam.get("min_y", 0.0),
            max_y=cam.get("max_y", tilemap.height * tilemap.tile_size),
        )

        # Checkpoints
        checkpoints = []
        for cp_data in data.get("checkpoints", []):
            cp = Checkpoint(
                id=cp_data["id"],
                x=cp_data["x"],
                y=cp_data["y"],
                active=cp_data.get("active", False),
            )
            checkpoints.append(cp)

        # Next level
        next_level = data.get("next_level_id")

        level = Level(
            level_id=level_id,
            tilemap=tilemap,
            collision_layer=collision,
            camera_bounds=camera,
            checkpoints=checkpoints,
            next_level_id=next_level,
        )
        self.levels[level_id] = level
        return level

    def set_current_level(self, level_id: str) -> Level:
        """Set the current level, loading it if necessary."""
        if level_id not in self.levels:
            self.load_level(level_id)
        self.current_level_id = level_id
        return self.levels[level_id]

    def get_current_level(self) -> Optional[Level]:
        if self.current_level_id is None:
            return None
        return self.levels.get(self.current_level_id)

    def transition_to_next(self) -> Optional[Level]:
        """Transition to the next level if defined."""
        current = self.get_current_level()
        if current and current.next_level_id:
            return self.set_current_level(current.next_level_id)
        return None