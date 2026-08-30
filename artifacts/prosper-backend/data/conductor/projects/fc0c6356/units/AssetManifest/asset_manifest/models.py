"""Data models for the Asset Manifest service."""

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Optional
import re


def _utc_now() -> str:
    """Return current UTC time as ISO string."""
    return datetime.now(timezone.utc).isoformat()


@dataclass
class Asset:
    """Represents a game asset entry in the manifest."""

    name: str
    asset_type: str
    version: str
    path: str
    checksum: str
    id: Optional[str] = None
    created_at: str = field(default_factory=_utc_now)
    updated_at: str = field(default_factory=_utc_now)

    def __post_init__(self):
        """Validate fields after initialization."""
        self.validate()

    @staticmethod
    def validate_name(name: str) -> None:
        if not name or not isinstance(name, str):
            raise ValueError("name must be a non-empty string")
        if len(name) > 128:
            raise ValueError("name must be at most 128 characters")

    @staticmethod
    def validate_asset_type(asset_type: str) -> None:
        allowed = {"model", "texture", "sound", "script", "animation", "other"}
        if asset_type not in allowed:
            raise ValueError(f"asset_type must be one of {allowed}")

    @staticmethod
    def validate_version(version: str) -> None:
        if not version or not isinstance(version, str):
            raise ValueError("version must be a non-empty string")
        # Simple semantic version regex (major.minor.patch)
        if not re.match(r"^\d+\.\d+\.\d+$", version):
            raise ValueError("version must follow semantic versioning (e.g., 1.0.0)")

    @staticmethod
    def validate_path(path: str) -> None:
        if not path or not isinstance(path, str):
            raise ValueError("path must be a non-empty string")
        if len(path) > 512:
            raise ValueError("path must be at most 512 characters")

    @staticmethod
    def validate_checksum(checksum: str) -> None:
        if not checksum or not isinstance(checksum, str):
            raise ValueError("checksum must be a non-empty string")
        # Expect SHA-256 hex digest (64 chars)
        if not re.fullmatch(r"[a-fA-F0-9]{64}", checksum):
            raise ValueError("checksum must be a 64-character hex SHA-256 digest")

    def validate(self) -> None:
        """Run all field validators."""
        self.validate_name(self.name)
        self.validate_asset_type(self.asset_type)
        self.validate_version(self.version)
        self.validate_path(self.path)
        self.validate_checksum(self.checksum)

    def to_dict(self) -> dict:
        """Return a dictionary representation of the asset."""
        return {
            "id": self.id,
            "name": self.name,
            "asset_type": self.asset_type,
            "version": self.version,
            "path": self.path,
            "checksum": self.checksum,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Asset":
        """Create an Asset from a dictionary, ignoring unknown keys."""
        allowed = {"name", "asset_type", "version", "path", "checksum", "id", "created_at", "updated_at"}
        filtered = {k: v for k, v in data.items() if k in allowed}
        return cls(**filtered)