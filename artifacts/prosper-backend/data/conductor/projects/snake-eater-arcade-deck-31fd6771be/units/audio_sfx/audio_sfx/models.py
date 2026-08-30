from enum import Enum
from pydantic import BaseModel, Field

class SoundType(str, Enum):
    EAT = "eat"
    GAME_OVER = "game_over"
    POWERUP = "powerup"
    TONE = "tone"

class SoundRequest(BaseModel):
    sound_type: SoundType
    duration: float = Field(default=0.2, gt=0, le=5.0)
    frequency: float = Field(default=440.0, gt=0, le=20000.0)
    volume: float = Field(default=0.5, ge=0.0, le=1.0)

class SoundResponse(BaseModel):
    sound_type: SoundType
    duration: float
    frequency: float
    volume: float
    wav_base64: str