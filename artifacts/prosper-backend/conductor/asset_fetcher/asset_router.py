"""
Asset Router

Main orchestrator that tries all tiers in sequence.
Registers with game_asset_pipeline.py via the hook.
"""

from pathlib import Path
from typing import Optional, List, Dict, Any
from dataclasses import asdict
from .asset_result import AssetResult, AssetManifest
from .asset_cache import AssetCache
from .kenney_fetcher import fetch_kenney_asset
from .opengameart_fetcher import fetch_oga_asset
from .itch_fetcher import fetch_itch_asset
from .asset_credits import AssetCredits


def _convert_to_cc4_format(cc5_result: AssetResult) -> Dict[str, Any]:
    """
    Convert CC5 AssetResult to CC4's expected format.
    CC4 expects: {local_path, metadata with source and license}
    """
    return {
        "local_path": str(cc5_result.file_path),
        "metadata": {
            "source": f"tier_{cc5_result.tier_used}",
            "license": cc5_result.license,
            "attribution": cc5_result.attribution,
            "source_url": cc5_result.source_url,
            "pack_name": cc5_result.pack_name,
        }
    }


# Global manifest for tracking all asset sourcing decisions
_current_manifest = None


def route_asset(entity_id: str, keywords: List[str], asset_type: str) -> Optional[AssetResult]:
    """
    Main router function called by game_asset_pipeline.py.

    Args:
        entity_id: The entity ID this asset is for
        keywords: List of keywords describing the asset
        asset_type: Type of asset ("2D", "3D", etc.)

    Returns:
        AssetResult if found from any tier, None to fall back to generation
    """
    global _current_manifest

    # Initialize manifest if not exists
    if _current_manifest is None:
        _current_manifest = AssetManifest(
            results=[],
            generation_fallbacks=[],
            placeholder_fallbacks=[],
            credits_path=Path("ASSET_CREDITS.md")
        )

    # Tier 1: Check cache first
    cache = AssetCache()
    cached_result = cache.get(entity_id, "cache")
    if cached_result:
        _current_manifest.results.append(cached_result)
        return _convert_to_cc4_format(cached_result)

    # Tier 1a: Kenney fetcher
    result = fetch_kenney_asset(entity_id, keywords, asset_type)
    if result:
        _current_manifest.results.append(result)
        return _convert_to_cc4_format(result)

    # Tier 1b: OpenGameArt fetcher
    result = fetch_oga_asset(entity_id, keywords, asset_type)
    if result:
        _current_manifest.results.append(result)
        return _convert_to_cc4_format(result)

    # Tier 1c: itch.io fetcher
    result = fetch_itch_asset(entity_id, keywords, asset_type)
    if result:
        _current_manifest.results.append(result)
        return _convert_to_cc4_format(result)

    # No result from any tier - fall back to generation
    _current_manifest.generation_fallbacks.append(entity_id)
    return None


def get_current_manifest() -> AssetManifest:
    """Get the current build's asset manifest"""
    global _current_manifest
    if _current_manifest is None:
        _current_manifest = AssetManifest(
            results=[],
            generation_fallbacks=[],
            placeholder_fallbacks=[],
            credits_path=Path("ASSET_CREDITS.md")
        )
    return _current_manifest


def reset_manifest():
    """Reset the manifest for a new build"""
    global _current_manifest
    _current_manifest = None


def generate_credits_file():
    """Generate ASSET_CREDITS.md from the current manifest"""
    manifest = get_current_manifest()
    credits = AssetCredits(str(manifest.credits_path))

    for result in manifest.results:
        credits.add_result(result)

    credits.generate_credits_file()
    manifest.credits_path = credits.output_path

    return manifest.credits_path


def get_telemetry() -> dict:
    """Get telemetry about asset sourcing"""
    manifest = get_current_manifest()

    tier_counts = {
        "tier_1_kenney": 0,
        "tier_2_oga": 0,
        "tier_3_itch": 0
    }

    for result in manifest.results:
        if result.tier_used == 1:
            tier_counts["tier_1_kenney"] += 1
        elif result.tier_used == 2:
            tier_counts["tier_2_oga"] += 1
        elif result.tier_used == 3:
            tier_counts["tier_3_itch"] += 1

    return {
        "total_sourced": len(manifest.results),
        "generation_fallbacks": len(manifest.generation_fallbacks),
        "placeholder_fallbacks": len(manifest.placeholder_fallbacks),
        **tier_counts
    }