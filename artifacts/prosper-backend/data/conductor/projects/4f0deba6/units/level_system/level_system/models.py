from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field, validator

class CameraBounds(BaseModel):
    x: float
    y: float
    width: float
    height: float

class CollisionLayer(BaseModel):
    name: str
    tiles: List[List[int]] = Field(..., description="2D array of tile IDs")

class Tilemap(BaseModel):
    width: int
    height: int
    tilewidth: int
    tileheight: int
    layers: List[CollisionLayer]

class Checkpoint(BaseModel):
    id: str
    x: float
    y: float
    activated: bool = False

class Level(BaseModel):
    id: str
    name: str
    tilemap: Tilemap
    camera_bounds: CameraBounds
    checkpoints: List[Checkpoint] = []
    spawn_point: Dict[str, float] = Field(..., description="x,y coordinates")

    @validator('id')
    def id_must_be_valid(cls, v):
        if not v or not v.strip():
            raise ValueError('Level ID cannot be empty')
        return v

class LevelTransition(BaseModel):
    from_level: str
    to_level: str
    condition: Optional[str] = None

class ProgressUpdate(BaseModel):
    level_id: str
    checkpoint_id: Optional[str] = None
    completed: bool = False