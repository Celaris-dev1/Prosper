from dataclasses import dataclass
from pathlib import Path
from typing import List


@dataclass
class AssetResult:
    """
    Represents a successfully fetched asset from one of the tiered sources.

    Attributes:
        entity_id: The entity ID this asset is for
        file_path: Absolute path to the downloaded/cached file on disk
        license: License identifier ("CC0", "CC-BY 3.0", "CC-BY 4.0")
        attribution: Empty string for CC0; artist credit string for CC-BY
        source_url: Canonical URL of the asset page
        pack_name: Name of the asset pack (e.g., "Space Shooter Redux")
        tier_used: Which tier sourced this (1=Kenney, 2=OGA, 3=itch)
    """
    entity_id: str
    file_path: Path
    license: str
    attribution: str
    source_url: str
    pack_name: str
    tier_used: int


@dataclass
class AssetManifest:
    """
    Build-wide manifest of all asset sourcing decisions.

    Attributes:
        results: List of successfully sourced assets
        generation_fallbacks: Entity IDs that went to generation API
        placeholder_fallbacks: Entity IDs that got colored placeholders
        credits_path: Path to the generated ASSET_CREDITS.md file
    """
    results: List[AssetResult]
    generation_fallbacks: List[str]
    placeholder_fallbacks: List[str]
    credits_path: Path