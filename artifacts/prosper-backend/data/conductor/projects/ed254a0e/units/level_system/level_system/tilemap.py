"""Tilemap loading and representation."""
import json
from pathlib import Path
from typing import List, Optional, Tuple


class TilemapError(Exception):
    """Raised when tilemap data is invalid."""


class Tilemap:
    """A 2D grid of tile IDs loaded from a JSON file.

    Expected JSON format:
    {
        "width": int,
        "height": int,
        "tile_size": int,
        "tiles": [[int, ...], ...]  # rows of tile IDs
    }
    """

    def __init__(self, width: int, height: int, tile_size: int, tiles: List[List[int]]):
        self.width = width
        self.height = height
        self.tile_size = tile_size
        self.tiles = tiles
        self._validate()

    @classmethod
    def from_file(cls, path: str | Path) -> "Tilemap":
        """Load a tilemap from a JSON file."""
        path = Path(path)
        if not path.exists():
            raise TilemapError(f"Tilemap file not found: {path}")
        try:
            with path.open("r", encoding="utf-8") as f:
                data = json.load(f)
        except json.JSONDecodeError as e:
            raise TilemapError(f"Invalid JSON in {path}: {e}") from e
        return cls.from_dict(data)

    @classmethod
    def from_dict(cls, data: dict) -> "Tilemap":
        """Create a Tilemap from a dictionary."""
        try:
            width = int(data["width"])
            height = int(data["height"])
            tile_size = int(data["tile_size"])
            tiles = data["tiles"]
        except (KeyError, TypeError, ValueError) as e:
            raise TilemapError(f"Missing or invalid tilemap fields: {e}") from e

        if not isinstance(tiles, list) or len(tiles) != height:
            raise TilemapError("Tile rows must be a list of length 'height'")
        for row in tiles:
            if not isinstance(row, list) or len(row) != width:
                raise TilemapError("Each tile row must be a list of length 'width'")
            for tile in row:
                if not isinstance(tile, int):
                    raise TilemapError("Tile IDs must be integers")

        return cls(width, height, tile_size, tiles)

    def _validate(self) -> None:
        if self.width <= 0 or self.height <= 0 or self.tile_size <= 0:
            raise TilemapError("Width, height, and tile_size must be positive")
        if len(self.tiles) != self.height:
            raise TilemapError("Number of rows does not match height")
        for row in self.tiles:
            if len(row) != self.width:
                raise TilemapError("Row length does not match width")

    def get_tile(self, x: int, y: int) -> Optional[int]:
        """Return tile ID at (x, y) in tile coordinates, or None if out of bounds."""
        if 0 <= x < self.width and 0 <= y < self.height:
            return self.tiles[y][x]
        return None

    def get_tile_at_pixel(self, px: float, py: float) -> Optional[int]:
        """Return tile ID at pixel coordinates (px, py)."""
        tx = int(px // self.tile_size)
        ty = int(py // self.tile_size)
        return self.get_tile(tx, ty)

    def is_solid(self, x: int, y: int, solid_tiles: set[int]) -> bool:
        """Check if tile at (x, y) is in the solid_tiles set."""
        tile = self.get_tile(x, y)
        return tile is not None and tile in solid_tiles

    def pixel_to_tile(self, px: float, py: float) -> Tuple[int, int]:
        """Convert pixel coordinates to tile coordinates."""
        return int(px // self.tile_size), int(py // self.tile_size)

    def tile_to_pixel(self, tx: int, ty: int) -> Tuple[float, float]:
        """Convert tile coordinates to pixel coordinates (top-left of tile)."""
        return tx * self.tile_size, ty * self.tile_size