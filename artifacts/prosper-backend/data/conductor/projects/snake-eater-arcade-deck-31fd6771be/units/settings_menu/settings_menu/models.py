from pydantic import BaseModel, Field
from enum import Enum


class Difficulty(str, Enum):
    EASY = "easy"
    MEDIUM = "medium"
    HARD = "hard"


class Settings(BaseModel):
    difficulty: Difficulty = Difficulty.MEDIUM
    sound_enabled: bool = True
    music_enabled: bool = True
    player_name: str = Field(default="Player", min_length=1, max_length=20)
    high_score: int = Field(default=0, ge=0)


class SettingsUpdate(BaseModel):
    difficulty: Difficulty | None = None
    sound_enabled: bool | None = None
    music_enabled: bool | None = None
    player_name: str | None = Field(default=None, min_length=1, max_length=20)
    high_score: int | None = Field(default=None, ge=0)