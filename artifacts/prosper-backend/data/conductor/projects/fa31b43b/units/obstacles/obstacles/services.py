import random
from typing import List, Tuple, Optional
from .models import Obstacle, ObstacleType

def generate_obstacles(level: int, width: int, height: int, seed: Optional[int] = None) -> List[Obstacle]:
    """Generate obstacles for a given level and grid size."""
    rng = random.Random(seed)
    obstacles = []
    # Place border walls
    for x in range(width):
        obstacles.append(Obstacle(x, 0, ObstacleType.WALL))
        obstacles.append(Obstacle(x, height - 1, ObstacleType.WALL))
    for y in range(1, height - 1):
        obstacles.append(Obstacle(0, y, ObstacleType.WALL))
        obstacles.append(Obstacle(width - 1, y, ObstacleType.WALL))
    # Add random blocks inside, avoiding the border
    num_blocks = min(level * 2, (width - 2) * (height - 2) // 4)
    placed = set()
    attempts = 0
    while len(placed) < num_blocks and attempts < 1000:
        x = rng.randint(1, width - 2)
        y = rng.randint(1, height - 2)
        if (x, y) not in placed:
            placed.add((x, y))
            obstacles.append(Obstacle(x, y, ObstacleType.BLOCK))
        attempts += 1
    return obstacles

def check_collision(position: Tuple[int, int], obstacles: List[Obstacle]) -> bool:
    """Check if a position collides with any obstacle."""
    x, y = position
    for obs in obstacles:
        if obs.x <= x < obs.x + obs.width and obs.y <= y < obs.y + obs.height:
            return True
    return False

def is_valid_move(position: Tuple[int, int], obstacles: List[Obstacle], width: int, height: int) -> bool:
    """Check if a move is valid (within bounds and not colliding)."""
    x, y = position
    if x < 0 or x >= width or y < 0 or y >= height:
        return False
    return not check_collision(position, obstacles)