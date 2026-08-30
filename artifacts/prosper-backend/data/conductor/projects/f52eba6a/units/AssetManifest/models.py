from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field, validator

ALLOWED_ASSET_TYPES = {"texture", "model", "audio", "animation", "shader", "other"}

class Asset(BaseModel):
    id: str
    name: str
    asset_type: str
    path: str
    size: int = Field(ge=0)
    sha256: str
    created_at: datetime
    updated_at: datetime

    @validator("asset_type")
    def validate_asset_type(cls, v):
        if v not in ALLOWED_ASSET_TYPES:
            raise ValueError(f"asset_type must be one of {ALLOWED_ASSET_TYPES}")
        return v

class CreateAssetRequest(BaseModel):
    name: str = Field(min_length=1, max_length=128)
    asset_type: str
    path: str = Field(min_length=1, max_length=512)
    size: int = Field(ge=0)
    sha256: str = Field(min_length=64, max_length=64)

    @validator("asset_type")
    def validate_asset_type(cls, v):
        if v not in ALLOWED_ASSET_TYPES:
            raise ValueError(f"asset_type must be one of {ALLOWED_ASSET_TYPES}")
        return v

class UpdateAssetRequest(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=128)
    asset_type: Optional[str] = None
    path: Optional[str] = Field(None, min_length=1, max_length=512)
    size: Optional[int] = Field(None, ge=0)
    sha256: Optional[str] = Field(None, min_length=64, max_length=64)

    @validator("asset_type")
    def validate_asset_type(cls, v):
        if v is not None and v not in ALLOWED_ASSET_TYPES:
            raise ValueError(f"asset_type must be one of {ALLOWED_ASSET_TYPES}")
        return v

class AssetManifest(BaseModel):
    version: str = "1.0"
    generated_at: datetime
    assets: List[Asset]

class ManifestValidationResult(BaseModel):
    valid: bool
    missing: List[str] = []
    mismatched: List[str] = []
    extra: List[str] = []