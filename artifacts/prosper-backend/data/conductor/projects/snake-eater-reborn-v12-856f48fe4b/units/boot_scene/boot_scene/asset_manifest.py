"""Asset manifest for the boot scene.

Defines the list of graphical assets required by the game and provides
a function to retrieve the canonical manifest. This module is intentionally
side-effect free and can be imported by any other module.
"""

from dataclasses import dataclass, field
from typing import List, Optional


@dataclass(frozen=True)
class Asset:
    """Represents a single asset to be loaded.

    Attributes:
        name: Unique identifier for the asset.
        path: Relative or absolute path to the asset file.
        asset_type: Type of asset (e.g., 'image', 'audio', 'spritesheet').
        required: Whether the asset is mandatory for the game to start.
    """

    name: str
    path: str
    asset_type: str = "image"
    required: bool = True


# Canonical list of assets needed by the boot scene.
# In a real client this would be loaded from a JSON manifest, but for this
# service we hardcode it as the source of truth.
ASSET_MANIFEST: List[Asset] = [
    Asset(name="snake_head", path="assets/snake_head.png", asset_type="image"),
    Asset(name="snake_body", path="assets/snake_body.png", asset_type="image"),
    Asset(name="food_pellet", path="assets/food_pellet.png", asset_type="image"),
    Asset(name="desert_bg", path="assets/desert_bg.png", asset_type="image"),
    Asset(name="ui_button", path="assets/ui_button.png", asset_type="image"),
]


def get_asset_manifest() -> List[Asset]:
    """Return the canonical asset manifest.

    Returns:
        A list of Asset objects. The list is immutable to prevent accidental
        modification.
    """
    return list(ASSET_MANIFEST)


def get_required_asset_names() -> List[str]:
    """Return the names of all required assets.

    Returns:
        List of asset names where required is True.
    """
    return [asset.name for asset in ASSET_MANIFEST if asset.required]