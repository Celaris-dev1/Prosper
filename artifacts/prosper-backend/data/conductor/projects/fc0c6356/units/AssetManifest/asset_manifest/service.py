"""Business logic for the Asset Manifest service."""

from typing import Dict, List, Optional
from uuid import uuid4

from .models import Asset


class AssetService:
    """In-memory CRUD service for assets."""

    def __init__(self) -> None:
        self._assets: Dict[str, Asset] = {}

    def create_asset(self, data: dict) -> Asset:
        """Create a new asset and return it."""
        asset = Asset.from_dict(data)
        asset.id = uuid4().hex
        asset.created_at = asset.updated_at  # ensure timestamps are set
        self._assets[asset.id] = asset
        return asset

    def get_asset(self, asset_id: str) -> Optional[Asset]:
        """Retrieve an asset by ID."""
        return self._assets.get(asset_id)

    def list_assets(self) -> List[Asset]:
        """Return all assets."""
        return list(self._assets.values())

    def update_asset(self, asset_id: str, data: dict) -> Optional[Asset]:
        """Update an existing asset. Returns None if not found."""
        existing = self._assets.get(asset_id)
        if not existing:
            return None

        # Build a new asset from existing + updates, then validate
        merged = existing.to_dict()
        merged.update(data)
        # Preserve original id and created_at
        merged["id"] = existing.id
        merged["created_at"] = existing.created_at
        merged["updated_at"] = Asset._utc_now()  # refresh updated_at

        try:
            updated = Asset.from_dict(merged)
        except ValueError:
            raise

        self._assets[asset_id] = updated
        return updated

    def delete_asset(self, asset_id: str) -> bool:
        """Delete an asset. Returns True if deleted, False if not found."""
        if asset_id in self._assets:
            del self._assets[asset_id]
            return True
        return False