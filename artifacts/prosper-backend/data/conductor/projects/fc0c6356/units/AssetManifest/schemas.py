from pydantic import BaseModel, Field
from typing import Optional, Any, Dict
from datetime import datetime

class AssetBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    asset_type: str = Field(..., min_length=1, max_length=50)
    version: str = Field(..., min_length=1, max_length=20)
    path: str = Field(..., min_length=1, max_length=255)
    metadata: Optional[Dict[str, Any]] = {}

class AssetCreate(AssetBase):
    pass

class AssetUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    asset_type: Optional[str] = Field(None, min_length=1, max_length=50)
    version: Optional[str] = Field(None, min_length=1, max_length=20)
    path: Optional[str] = Field(None, min_length=1, max_length=255)
    metadata: Optional[Dict[str, Any]] = None

class AssetOut(AssetBase):
    id: int
    created_at: datetime
    updated_at: datetime

    class Config:
        orm_mode = True