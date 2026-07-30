# Asset Router package initialization
# This module registers the asset router with the game asset pipeline

try:
    from core.game_asset_pipeline import register_asset_router
    from conductor.asset_fetcher.asset_router import route_asset

    # Register the asset router at import time
    register_asset_router(route_asset)
except ImportError:
    # core.game_asset_pipeline not available yet (CC4 not implemented)
    # This is expected during development - registration will happen during integration
    pass

# Export main functions for direct use
from conductor.asset_fetcher.asset_router import route_asset, reset_manifest, get_current_manifest, generate_credits_file