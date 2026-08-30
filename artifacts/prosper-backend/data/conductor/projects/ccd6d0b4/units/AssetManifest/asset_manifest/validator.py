"""Validation logic for asset manifests."""

from typing import Any, Dict, List

from .manifest import SUPPORTED_ASSET_TYPES


class ManifestValidationError(Exception):
    """Raised when a manifest fails validation."""


def validate_manifest(manifest: Dict[str, Any]) -> List[str]:
    """
    Validate a manifest structure and return a list of error messages.
    Raises ManifestValidationError if the manifest is not a dict or lacks required fields.
    """
    errors: List[str] = []

    if not isinstance(manifest, dict):
        raise ManifestValidationError("Manifest must be a dictionary")

    if "manifest_version" not in manifest:
        errors.append("Missing 'manifest_version'")
    elif not isinstance(manifest["manifest_version"], str):
        errors.append("'manifest_version' must be a string")

    if "project_name" not in manifest:
        errors.append("Missing 'project_name'")
    elif not isinstance(manifest["project_name"], str) or not manifest["project_name"]:
        errors.append("'project_name' must be a non-empty string")

    if "assets" not in manifest:
        errors.append("Missing 'assets' list")
    elif not isinstance(manifest["assets"], list):
        errors.append("'assets' must be a list")
    else:
        seen_ids = set()
        for idx, asset in enumerate(manifest["assets"]):
            if not isinstance(asset, dict):
                errors.append(f"Asset at index {idx} is not a dictionary")
                continue

            if "id" not in asset or not isinstance(asset["id"], str) or not asset["id"]:
                errors.append(f"Asset at index {idx} has invalid 'id'")
            else:
                if asset["id"] in seen_ids:
                    errors.append(f"Duplicate asset id: {asset['id']}")
                seen_ids.add(asset["id"])

            if "type" not in asset or asset["type"] not in SUPPORTED_ASSET_TYPES:
                errors.append(f"Asset at index {idx} has invalid 'type'")

            if "path" not in asset or not isinstance(asset["path"], str) or not asset["path"]:
                errors.append(f"Asset at index {idx} has invalid 'path'")

            if "checksum" not in asset or not isinstance(asset["checksum"], str) or len(asset["checksum"]) != 64:
                errors.append(f"Asset at index {idx} has invalid 'checksum' (expected 64 hex chars)")

            if "metadata" in asset and not isinstance(asset["metadata"], dict):
                errors.append(f"Asset at index {idx} has invalid 'metadata' (must be dict)")

    return errors