import random
from typing import List, Optional, Dict, Any
from .models import Position, Obstacle

class ObstacleManager:
    """Manages obstacles on a 2D grid."""

    def __init__(self, width: int, height: int):
        if width <= 0 or height <= 0:
            raise ValueError("Grid dimensions must be positive")
        self.width = width
        self.height = height
        self._obstacles: List[Obstacle] = []

    def clear(self) -> None:
        """Remove all obstacles."""
        self._obstacles = []

    def add_obstacle(self, position: Position, obstacle_type: str = "block") -> None:
        """Add a single obstacle at the given position."""
        self._validate_position(position)
        if self.is_obstacle(position.x, position.y):
            raise ValueError(f"Obstacle already exists at ({position.x}, {position.y})")
        self._obstacles.append(Obstacle(position=position, obstacle_type=obstacle_type))

    def generate_maze(self, seed: Optional[int] = None) -> List[Obstacle]:
        """Generate a maze-like obstacle layout using a simple recursive backtracker."""
        rng = random.Random(seed)
        # Ensure odd dimensions for maze generation
        if self.width % 2 == 0 or self.height % 2 == 0:
            raise ValueError("Maze generation requires odd grid dimensions")
        # Initialize grid with walls everywhere
        grid = [[True for _ in range(self.width)] for _ in range(self.height)]  # True = wall
        # Carve passages
        start_x, start_y = 1, 1
        grid[start_y][start_x] = False
        stack = [(start_x, start_y)]
        while stack:
            x, y = stack[-1]
            # Find unvisited neighbors (two cells away)
            neighbors = []
            for dx, dy in [(2,0), (-2,0), (0,2), (0,-2)]:
                nx, ny = x+dx, y+dy
                if 0 <= nx < self.width and 0 <= ny < self.height and grid[ny][nx]:
                    neighbors.append((nx, ny))
            if neighbors:
                nx, ny = rng.choice(neighbors)
                # Remove wall between
                wall_x, wall_y = (x+nx)//2, (y+ny)//2
                grid[wall_y][wall_x] = False
                grid[ny][nx] = False
                stack.append((nx, ny))
            else:
                stack.pop()
        # Convert grid to obstacles
        self.clear()
        for y in range(self.height):
            for x in range(self.width):
                if grid[y][x]:
                    self.add_obstacle(Position(x, y), obstacle_type="wall")
        return self._obstacles

    def generate_random(self, count: int, seed: Optional[int] = None) -> List[Obstacle]:
        """Generate random obstacles, avoiding overlap."""
        if count < 0:
            raise ValueError("Count must be non-negative")
        rng = random.Random(seed)
        self.clear()
        attempts = 0
        max_attempts = count * 10 + 100
        while len(self._obstacles) < count and attempts < max_attempts:
            x = rng.randrange(self.width)
            y = rng.randrange(self.height)
            pos = Position(x, y)
            if not self.is_obstacle(x, y):
                self.add_obstacle(pos, obstacle_type="block")
            attempts += 1
        return self._obstacles

    def is_obstacle(self, x: int, y: int) -> bool:
        """Check if a cell is occupied by an obstacle."""
        return any(obs.position.x == x and obs.position.y == y for obs in self._obstacles)

    def get_obstacles(self) -> List[Obstacle]:
        """Return a copy of the obstacle list."""
        return list(self._obstacles)

    def to_dict(self) -> Dict[str, Any]:
        """Serialize obstacles to a dictionary."""
        return {
            "width": self.width,
            "height": self.height,
            "obstacles": [obs.to_dict() for obs in self._obstacles]
        }

    def _validate_position(self, position: Position) -> None:
        if not (0 <= position.x < self.width and 0 <= position.y < self.height):
            raise ValueError(f"Position ({position.x}, {position.y}) out of bounds")