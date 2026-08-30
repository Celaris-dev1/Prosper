"""Core manifest operations for Nebula Drift assets."""

import hashlib
import json
import os
from typing import Any, Dict, List, Optional

MANIFEST_VERSION = "1.0"
SUPPORTED_ASSET_TYPES = {"texture", "audio", "model", "shader", "config", "script"}


def compute_checksum(file_path: str, algorithm: str = "sha256") -> str:
    """Compute a checksum for a file using the specified algorithm."""
    if not os.path.isfile(file_path):
        raise FileNotFoundError(f"File not found: {file_path}")

    hash_func = hashlib.new(algorithm)
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            hash_func.update(chunk)
    return hash_func.hexdigest()


def create_manifest(
    project_name: str,
    version: str = MANIFEST_VERSION,
    metadata: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Create a new empty asset manifest."""
    if not project_name or not isinstance(project_name, str):
        raise ValueError("project_name must be a non-empty string")

    return {
        "manifest_version": version,
        "project_name": project_name,
        "metadata": metadata or {},
        "assets": [],
    }


def add_asset(
    manifest: Dict[str, Any],
    asset_id: str,
    asset_type: str,
    file_path: str,
    metadata: Optional[Dict[str, Any]] = None,
    checksum: Optional[str] = None,
) -> Dict[str, Any]:
    """Add an asset to the manifest. If checksum is not provided, compute it."""
    if not isinstance(manifest, dict) or "assets" not in manifest:
        raise ValueError("Invalid manifest structure")

    if not asset_id or not isinstance(asset_id, str):
        raise ValueError("asset_id must be a non-empty string")

    if asset_type not in SUPPORTED_ASSET_TYPES:
        raise ValueError(f"Unsupported asset type: {asset_type}")

    if not os.path.isfile(file_path):
        raise FileNotFoundError(f"File not found: {file_path}")

    if checksum is None:
        checksum = compute_checksum(file_path)

    asset = {
        "id": asset_id,
        "type": asset_type,
        "path": file_path,
        "checksum": checksum,
        "metadata": metadata or {},
    }

    # Replace if ID already exists
    for i, existing in enumerate(manifest["assets"]):
        if existing["id"] == asset_id:
            manifest["assets"][i] = asset
            return manifest

    manifest["assets"].append(asset)
    return manifest


def remove_asset(manifest: Dict[str, Any], asset_id: str) -> bool:
    """Remove an asset by ID. Returns True if removed, False if not found."""
    if not isinstance(manifest, dict) or "assets" not in manifest:
        raise ValueError("Invalid manifest structure")

    for i, asset in enumerate(manifest["assets"]):
        if asset["id"] == asset_id:
            del manifest["assets"][i]
            return True
    return False


def get_asset(manifest: Dict[str, Any], asset_id: str) -> Optional[Dict[str, Any]]:
    """Retrieve an asset by ID."""
    if not isinstance(manifest, dict) or "assets" not in manifest:
        raise ValueError("Invalid manifest structure")

    for asset in manifest["assets"]:
        if asset["id"] == asset_id:
            return asset
    return None


def list_assets(manifest: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Return a copy of the asset list."""
    if not isinstance(manifest, dict) or "assets" not in manifest:
        raise ValueError("Invalid manifest structure")
    return list(manifest["assets"])


def load_manifest(file_path: str) -> Dict[str, Any]:
    """Load a manifest from a JSON file."""
    with open(file_path, "r", encoding="utf-8") as f:
        manifest = json.load(f)
    return manifest


def save_manifest(manifest: Dict[str, Any], file_path: str) -> None:
    """Save a manifest to a JSON file."""
    with open(file_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2, sort_keys=True)