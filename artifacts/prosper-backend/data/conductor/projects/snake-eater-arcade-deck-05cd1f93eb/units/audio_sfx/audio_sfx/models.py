from pydantic import BaseModel, Field, field_validator
from typing import Optional, Literal

class SoundEffect(BaseModel):
    id: str
    name: str
    description: Optional[str] = None
    audio_data: str  # base64 encoded WAV

class SoundEffectRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=50)
    frequency: float = Field(440.0, gt=0, lt=20000)
    duration_ms: int = Field(500, gt=0, le=10000)
    waveform: Literal["sine", "square", "sawtooth", "triangle"] = "sine"
    amplitude: float = Field(0.5, gt=0, le=1.0)
    sample_rate: int = Field(44100, ge=8000, le=192000)

    @field_validator("name")
    def name_must_be_alphanumeric(cls, v):
        if not v.replace("_", "").isalnum():
            raise ValueError("Name must be alphanumeric or underscores")
        return v

class SoundEffectResponse(BaseModel):
    id: str
    name: str
    audio_data: str  # base64 WAV
    duration_ms: int
    sample_rate: int