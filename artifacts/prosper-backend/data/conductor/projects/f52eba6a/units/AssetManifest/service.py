from typing import Dict, List, Optional
from datetime import datetime, timezone
import uuid
from models import Asset, CreateAssetRequest, UpdateAssetRequest, AssetManifest, ManifestValidationResult

class AssetService:
    def __init__(self):
        self._assets: Dict[str, Asset] = {}

    def create_asset(self, request: CreateAssetRequest) -> Asset:
        asset_id = str(uuid.uuid4())
        now = datetime.now(timezone.utc)
        asset = Asset(
            id=asset_id,
            name=request.name,
            asset_type=request.asset_type,
            path=request.path,
            size=request.size,
            sha256=request.sha256,
            created_at=now,
            updated_at=now
        )
        self._assets[asset_id] = asset
        return asset

    def get_asset(self, asset_id: str) -> Optional[Asset]:
        return self._assets.get(asset_id)

    def list_assets(self) -> List[Asset]:
        return list(self._assets.values())

    def update_asset(self, asset_id: str, request: UpdateAssetRequest) -> Optional[Asset]:
        asset = self._assets.get(asset_id)
        if not asset:
            return None
        update_data = request.dict(exclude_unset=True)
        for field, value in update_data.items():
            setattr(asset, field, value)
        asset.updated_at = datetime.now(timezone.utc)
        self._assets[asset_id] = asset
        return asset

    def delete_asset(self, asset_id: str) -> bool:
        if asset_id in self._assets:
            del self._assets[asset_id]
            return True
        return False

    def generate_manifest(self) -> AssetManifest:
        return AssetManifest(
            generated_at=datetime.now(timezone.utc),
            assets=self.list_assets()
        )

    def validate_manifest(self, manifest: AssetManifest) -> ManifestValidationResult:
        current = {asset.id: asset for asset in self.list_assets()}
        result = ManifestValidationResult(valid=True)
        for asset in manifest.assets:
            if asset.id not in current:
                result.missing.append(asset.id)
            elif current[asset.id].sha256 != asset.sha256:
                result.mismatched.append(asset.id)
        for asset_id in current:
            if asset_id not in {a.id for a in manifest.assets}:
                result.extra.append(asset_id)
        result.valid = not (result.missing or result.mismatched or result.extra)
        return result