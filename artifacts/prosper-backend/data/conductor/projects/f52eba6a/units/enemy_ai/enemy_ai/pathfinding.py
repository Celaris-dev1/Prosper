"""
Pathfinding utilities for enemy AI.
Provides a simple grid-based A* implementation and a Vector3 class.
"""
from __future__ import annotations
import heapq
from typing import List, Tuple, Set, Optional

class Vector3:
    """Minimal 3D vector for positions and directions."""
    __slots__ = ('x', 'y', 'z')

    def __init__(self, x: float = 0.0, y: float = 0.0, z: float = 0.0):
        self.x = float(x)
        self.y = float(y)
        self.z = float(z)

    def __add__(self, other: 'Vector3') -> 'Vector3':
        return Vector3(self.x + other.x, self.y + other.y, self.z + other.z)

    def __sub__(self, other: 'Vector3') -> 'Vector3':
        return Vector3(self.x - other.x, self.y - other.y, self.z - other.z)

    def __mul__(self, scalar: float) -> 'Vector3':
        return Vector3(self.x * scalar, self.y * scalar, self.z * scalar)

    def __truediv__(self, scalar: float) -> 'Vector3':
        if scalar == 0:
            raise ValueError("Cannot divide by zero")
        return Vector3(self.x / scalar, self.y / scalar, self.z / scalar)

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Vector3):
            return NotImplemented
        return (self.x == other.x and self.y == other.y and self.z == other.z)

    def __hash__(self) -> int:
        return hash((self.x, self.y, self.z))

    def __repr__(self) -> str:
        return f"Vector3({self.x}, {self.y}, {self.z})"

    def distance_to(self, other: 'Vector3') -> float:
        dx = self.x - other.x
        dy = self.y - other.y
        dz = self.z - other.z
        return (dx*dx + dy*dy + dz*dz) ** 0.5

    def normalize(self) -> 'Vector3':
        mag = self.magnitude()
        if mag == 0:
            return Vector3()
        return self / mag

    def magnitude(self) -> float:
        return (self.x*self.x + self.y*self.y + self.z*self.z) ** 0.5

    def to_tuple(self) -> Tuple[float, float, float]:
        return (self.x, self.y, self.z)

    @staticmethod
    def from_tuple(t: Tuple[float, float, float]) -> 'Vector3':
        return Vector3(t[0], t[1], t[2])


class Grid:
    """
    A 2D grid (x,z) used for pathfinding.
    Obstacles are stored as a set of (x,z) integer coordinates.
    """
    def __init__(self, width: int, height: int, obstacles: Optional[Set[Tuple[int, int]]] = None):
        if width <= 0 or height <= 0:
            raise ValueError("Grid dimensions must be positive")
        self.width = int(width)
        self.height = int(height)
        self.obstacles = obstacles if obstacles is not None else set()

    def is_walkable(self, x: int, z: int) -> bool:
        """Check if a grid cell is inside bounds and not blocked."""
        if x < 0 or x >= self.width or z < 0 or z >= self.height:
            return False
        return (x, z) not in self.obstacles

    def neighbors(self, x: int, z: int) -> List[Tuple[int, int]]:
        """Return walkable adjacent cells (4-directional)."""
        candidates = [(x+1, z), (x-1, z), (x, z+1), (x, z-1)]
        return [(nx, nz) for nx, nz in candidates if self.is_walkable(nx, nz)]

    def world_to_grid(self, pos: Vector3) -> Tuple[int, int]:
        """Convert world coordinates to grid cell (floor)."""
        return (int(pos.x), int(pos.z))

    def grid_to_world(self, x: int, z: int) -> Vector3:
        """Convert grid cell to world center (y=0)."""
        return Vector3(x + 0.5, 0.0, z + 0.5)


class Pathfinder:
    """A* pathfinding on a Grid."""
    def __init__(self, grid: Grid):
        self.grid = grid

    def find_path(self, start: Vector3, goal: Vector3) -> Optional[List[Vector3]]:
        """
        Returns a list of world-space waypoints from start to goal.
        Returns None if no path exists.
        """
        start_cell = self.grid.world_to_grid(start)
        goal_cell = self.grid.world_to_grid(goal)

        if not self.grid.is_walkable(*start_cell) or not self.grid.is_walkable(*goal_cell):
            return None

        open_set = []
        heapq.heappush(open_set, (0, start_cell))
        came_from = {}
        g_score = {start_cell: 0}
        f_score = {start_cell: self._heuristic(start_cell, goal_cell)}

        while open_set:
            _, current = heapq.heappop(open_set)
            if current == goal_cell:
                # Reconstruct path
                path_cells = []
                while current in came_from:
                    path_cells.append(current)
                    current = came_from[current]
                path_cells.append(start_cell)
                path_cells.reverse()
                # Convert to world positions
                return [self.grid.grid_to_world(x, z) for x, z in path_cells]

            for neighbor in self.grid.neighbors(*current):
                tentative_g = g_score[current] + 1  # uniform cost
                if neighbor not in g_score or tentative_g < g_score[neighbor]:
                    came_from[neighbor] = current
                    g_score[neighbor] = tentative_g
                    f_score[neighbor] = tentative_g + self._heuristic(neighbor, goal_cell)
                    heapq.heappush(open_set, (f_score[neighbor], neighbor))

        return None

    def _heuristic(self, a: Tuple[int, int], b: Tuple[int, int]) -> float:
        # Manhattan distance
        return abs(a[0] - b[0]) + abs(a[1] - b[1])