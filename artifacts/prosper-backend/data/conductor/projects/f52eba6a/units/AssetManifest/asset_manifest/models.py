from dataclasses import dataclass, field, asdict
from typing import List, Dict, Optional, Any

@dataclass
class Asset:
    id: str
    name: str
    type: str  # e.g., "texture", "model", "sound", "shader"
    path: str
    size: int
    checksum: str
    metadata: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        if not self.id:
            raise ValueError("Asset id cannot be empty")
        if not self.name:
            raise ValueError("Asset name cannot be empty")
        if not self.type:
            raise ValueError("Asset type cannot be empty")
        if not self.path:
            raise ValueError("Asset path cannot be empty")
        if self.size < 0:
            raise ValueError("Asset size cannot be negative")
        if not self.checksum:
            raise ValueError("Asset checksum cannot be empty")
        allowed_types = {"texture", "model", "sound", "shader", "animation", "material"}
        if self.type not in allowed_types:
            raise ValueError(f"Invalid asset type: {self.type}")

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Asset":
        required = ["id", "name", "type", "path", "size", "checksum"]
        for field_name in required:
            if field_name not in data:
                raise ValueError(f"Missing required field: {field_name}")
        return cls(
            id=data["id"],
            name=data["name"],
            type=data["type"],
            path=data["path"],
            size=data["size"],
            checksum=data["checksum"],
            metadata=data.get("metadata", {})
        )

class Manifest:
    def __init__(self, assets: Optional[List[Asset]] = None):
        self.assets: Dict[str, Asset] = {}
        if assets:
            for asset in assets:
                self.add_asset(asset)

    def add_asset(self, asset: Asset) -> None:
        if asset.id in self.assets:
            raise ValueError(f"Asset with id {asset.id} already exists")
        self.assets[asset.id] = asset

    def get_asset(self, asset_id: str) -> Optional[Asset]:
        return self.assets.get(asset_id)

    def update_asset(self, asset: Asset) -> None:
        if asset.id not in self.assets:
            raise KeyError(f"Asset with id {asset.id} not found")
        self.assets[asset.id] = asset

    def remove_asset(self, asset_id: str) -> None:
        if asset_id not in self.assets:
            raise KeyError(f"Asset with id {asset_id} not found")
        del self.assets[asset_id]

    def list_assets(self, asset_type: Optional[str] = None) -> List[Asset]:
        if asset_type:
            return [a for a in self.assets.values() if a.type == asset_type]
        return list(self.assets.values())

    def to_dict(self) -> Dict[str, Any]:
        return {"assets": [a.to_dict() for a in self.assets.values()]}

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Manifest":
        assets = [Asset.from_dict(a) for a in data.get("assets", [])]
        return cls(assets)