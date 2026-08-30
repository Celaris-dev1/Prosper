"""Business logic for level progression."""
import random
from typing import List, Dict, Any, Optional
from .models import (
    LevelConfig,
    PlayerProgress,
    ProgressUpdate,
    PowerUpType,
    LevelDefinition,
)

# In-memory store for player progress (replace with DB in production)
_progress_store: Dict[str, PlayerProgress] = {}

# Base parameters for level generation
BASE_SPEED = 5.0          # tiles per second at level 1
SPEED_INCREMENT = 0.5     # speed increase per level
BASE_OBSTACLES = 0        # obstacles at level 1
OBSTACLE_INCREMENT = 2    # obstacles added per level
BASE_POWER_UPS = 1        # power-ups at level 1
POWER_UP_INCREMENT = 1    # power-ups added per level
BASE_FOOD = 3             # food items at level 1
FOOD_INCREMENT = 1        # food added per level
MAX_LEVEL = 50            # maximum level supported


def _generate_obstacles(level: int, width: int, height: int) -> List[tuple[int, int]]:
    """Generate random obstacle coordinates, avoiding edges and center."""
    count = min(BASE_OBSTACLES + (level - 1) * OBSTACLE_INCREMENT, width * height // 4)
    obstacles = set()
    attempts = 0
    while len(obstacles) < count and attempts < 1000:
        x = random.randint(1, width - 2)
        y = random.randint(1, height - 2)
        # Avoid center area (where snake starts)
        if (x, y) not in obstacles and not (width // 2 - 1 <= x <= width // 2 + 1 and height // 2 - 1 <= y <= height // 2 + 1):
            obstacles.add((x, y))
        attempts += 1
    return list(obstacles)


def _generate_power_ups(level: int, width: int, height: int, obstacles: List[tuple[int, int]]) -> List[Dict[str, Any]]:
    """Generate random power-up placements."""
    count = min(BASE_POWER_UPS + (level - 1) * POWER_UP_INCREMENT, 10)
    power_ups = []
    occupied = set(obstacles)
    attempts = 0
    while len(power_ups) < count and attempts < 1000:
        x = random.randint(1, width - 2)
        y = random.randint(1, height - 2)
        if (x, y) not in occupied:
            # Randomly choose type: SLOW and SHIELD are common, GROW is rarer
            type_choice = random.choices(
                [PowerUpType.SLOW, PowerUpType.SHIELD, PowerUpType.GROW],
                weights=[0.4, 0.4, 0.2],
                k=1
            )[0]
            power_ups.append({"position": (x, y), "type": type_choice})
            occupied.add((x, y))
        attempts += 1
    return power_ups


def generate_level_config(level: int) -> LevelConfig:
    """Generate a LevelConfig for the given level number."""
    if level < 1 or level > MAX_LEVEL:
        raise ValueError(f"Level must be between 1 and {MAX_LEVEL}")

    # Grid size grows slightly with level, capped
    width = min(20 + (level // 5) * 2, 50)
    height = min(20 + (level // 5) * 2, 50)

    speed = BASE_SPEED + (level - 1) * SPEED_INCREMENT
    obstacles = _generate_obstacles(level, width, height)
    power_ups = _generate_power_ups(level, width, height, obstacles)
    food_count = min(BASE_FOOD + (level - 1) * FOOD_INCREMENT, 10)

    return LevelConfig(
        level=level,
        speed=speed,
        grid_width=width,
        grid_height=height,
        obstacles=obstacles,
        power_ups=power_ups,
        food_count=food_count,
    )


def get_level_config(level: int) -> LevelConfig:
    """Return the config for a specific level."""
    return generate_level_config(level)


def list_levels() -> List[LevelDefinition]:
    """Return metadata for all available levels."""
    levels = []
    for lvl in range(1, MAX_LEVEL + 1):
        levels.append(
            LevelDefinition(
                level=lvl,
                name=f"Level {lvl}",
                description=f"Speed {BASE_SPEED + (lvl-1)*SPEED_INCREMENT:.1f} t/s, "
                            f"{BASE_OBSTACLES + (lvl-1)*OBSTACLE_INCREMENT} obstacles, "
                            f"{BASE_POWER_UPS + (lvl-1)*POWER_UP_INCREMENT} power-ups",
            )
        )
    return levels


def update_progress(update: ProgressUpdate) -> PlayerProgress:
    """Update player progress after completing a level."""
    player_id = update.player_id
    if player_id not in _progress_store:
        _progress_store[player_id] = PlayerProgress(player_id=player_id)

    progress = _progress_store[player_id]

    # Update completed levels
    if update.level_completed not in progress.completed_levels:
        progress.completed_levels.append(update.level_completed)
        progress.completed_levels.sort()

    # Update score
    progress.score += update.score_earned

    # Determine next level
    next_level = update.new_level
    if next_level is None:
        next_level = update.level_completed + 1
        if next_level > MAX_LEVEL:
            next_level = MAX_LEVEL  # cap at max

    # Update current and highest level
    progress.current_level = next_level
    if next_level > progress.highest_level:
        progress.highest_level = next_level

    # Set last updated timestamp (ISO format)
    from datetime import datetime, timezone
    progress.last_updated = datetime.now(timezone.utc).isoformat()

    return progress


def get_progress(player_id: str) -> Optional[PlayerProgress]:
    """Retrieve progress for a player."""
    return _progress_store.get(player_id)