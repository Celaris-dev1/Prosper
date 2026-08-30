from enum import Enum

class SoundType(str, Enum):
    EAT = "eat"
    DEATH = "death"
    POWERUP = "powerup"
    LEVEL_UP = "level_up"
    GAME_OVER = "game_over"