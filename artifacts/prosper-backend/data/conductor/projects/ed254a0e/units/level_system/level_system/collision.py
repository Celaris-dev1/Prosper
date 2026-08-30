"""Collision layer definitions for tilemaps."""
from typing import Set


class CollisionLayer:
    """Defines which tile IDs are solid and which are hazards."""

    def __init__(self, solid_tiles: Set[int], hazard_tiles: Set[int] = None):
        self.solid_tiles = solid_tiles
        self.hazard_tiles = hazard_tiles if hazard_tiles is not None else set()

    def is_solid(self, tile_id: int) -> bool:
        return tile_id in self.solid_tiles

    def is_hazard(self, tile_id: int) -> bool:
        return tile_id in self.hazard_tiles

    def add_solid(self, tile_id: int) -> None:
        self.solid_tiles.add(tile_id)

    def add_hazard(self, tile_id: int) -> None:
        self.hazard_tiles.add(tile_id)

    def remove_solid(self, tile_id: int) -> None:
        self.solid_tiles.discard(tile_id)

    def remove_hazard(self, tile_id: int) -> None:
        self.hazard_tiles.discard(tile_id)