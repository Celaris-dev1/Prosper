from enum import Enum
from pydantic import BaseModel, Field


class Genre(str, Enum):
    RETRO = "retro"
    NEON = "neon"
    MINIMAL = "minimal"
    VIBRANT = "vibrant"
    DARK = "dark"
    PASTEL = "pastel"


class PaletteRequest(BaseModel):
    genre: Genre


class PaletteResponse(BaseModel):
    genre: Genre
    primary: str
    secondary: str
    accent: str
    background: str
    text: str


class HudLayoutRequest(BaseModel):
    genre: Genre


class HudLayoutResponse(BaseModel):
    genre: Genre
    score_position: str
    lives_position: str
    level_position: str
    speed_position: str
    font_size: int


class TypographyRequest(BaseModel):
    genre: Genre


class TypographyResponse(BaseModel):
    genre: Genre
    font_family: str
    heading_size: int
    body_size: int
    weight: str


class AssetPromptRequest(BaseModel):
    genre: Genre
    asset_type: str = Field(..., description="snake_head, food, background, or wall")


class AssetPromptResponse(BaseModel):
    genre: Genre
    asset_type: str
    prompt: str