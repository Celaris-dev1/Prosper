from enum import Enum, auto
from pathlib import Path
from typing import Optional, Dict, Any

class AssetType(Enum):
    SPRITE = auto()
    SOUND = auto()
    FONT = auto()
    THEME = auto()

class AssetValidationError(Exception):
    def __init__(self, message: str, asset_path: Optional[str] = None):
        self.message = message
        self.asset_path = asset_path
        super().__init__(message)

class Asset:
    def __init__(
        self,
        path: str,
        asset_type: AssetType,
        metadata: Optional[Dict[str, Any]] = None,
    ):
        self.path = Path(path)
        self.asset_type = asset_type
        self.metadata = metadata or {}
        self._validate_path()

    def _validate_path(self) -> None:
        if not self.path.is_relative_to(Path("res://assets")):
            raise AssetValidationError(
                f"Asset path '{self.path}' must be under res://assets",
                str(self.path),
            )
        if ".." in self.path.parts or self.path.is_absolute():
            raise AssetValidationError(
                f"Path traversal detected in '{self.path}'",
                str(self.path),
            )

    def __repr__(self) -> str:
        return f"Asset(path={self.path!r}, type={self.asset_type.name})"