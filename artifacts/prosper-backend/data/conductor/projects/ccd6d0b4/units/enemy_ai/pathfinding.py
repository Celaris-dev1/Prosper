"""
A* pathfinding on a grid for obstacle avoidance.
"""
from __future__ import annotations

import heapq
from typing import Dict, List, Set, Tuple


class Pathfinding:
    """
    Provides A* pathfinding on a 2D grid.

    The grid is infinite in theory, but we only consider cells that are
    reachable. Obstacles are passed as a set of blocked cells.
    """

    def __init__(self) -> None:
        pass

    def find_path(
        self,
        start: Tuple[int, int],
        goal: Tuple[int, int],
        obstacles: Set[Tuple[int, int]],
    ) -> List[Tuple[int, int]]:
        """
        Find a path from start to goal avoiding obstacles.

        Args:
            start: (x, y) grid coordinates.
            goal: (x, y) grid coordinates.
            obstacles: Set of blocked grid cells.

        Returns:
            List of grid cells from start to goal (inclusive), or empty list if no path.
        """
        if start == goal:
            return [start]

        # Validate inputs
        if not isinstance(start, tuple) or len(start) != 2:
            raise ValueError("start must be a tuple of (x, y)")
        if not isinstance(goal, tuple) or len(goal) != 2:
            raise ValueError("goal must be a tuple of (x, y)")
        if not isinstance(obstacles, set):
            raise ValueError("obstacles must be a set of tuples")

        # A* algorithm
        open_set = []
        heapq.heappush(open_set, (0, start))
        came_from: Dict[Tuple[int, int], Tuple[int, int]] = {}
        g_score: Dict[Tuple[int, int], float] = {start: 0}
        f_score: Dict[Tuple[int, int], float] = {start: self._heuristic(start, goal)}

        while open_set:
            current = heapq.heappop(open_set)[1]

            if current == goal:
                return self._reconstruct_path(came_from, current)

            for neighbor in self._neighbors(current):
                if neighbor in obstacles:
                    continue
                tentative_g = g_score[current] + 1  # uniform cost
                if tentative_g < g_score.get(neighbor, float("inf")):
                    came_from[neighbor] = current
                    g_score[neighbor] = tentative_g
                    f_score[neighbor] = tentative_g + self._heuristic(neighbor, goal)
                    heapq.heappush(open_set, (f_score[neighbor], neighbor))

        return []  # no path found

    @staticmethod
    def _heuristic(a: Tuple[int, int], b: Tuple[int, int]) -> float:
        """Manhattan distance heuristic."""
        return abs(a[0] - b[0]) + abs(a[1] - b[1])

    @staticmethod
    def _neighbors(cell: Tuple[int, int]) -> List[Tuple[int, int]]:
        """Return 4-directional neighbors (no diagonals for simplicity)."""
        x, y = cell
        return [(x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)]

    @staticmethod
    def _reconstruct_path(
        came_from: Dict[Tuple[int, int], Tuple[int, int]],
        current: Tuple[int, int],
    ) -> List[Tuple[int, int]]:
        """Reconstruct path from came_from map."""
        total_path = [current]
        while current in came_from:
            current = came_from[current]
            total_path.append(current)
        total_path.reverse()
        return total_path