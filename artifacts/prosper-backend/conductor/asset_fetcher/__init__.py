# Asset Router package initialization
# This module registers the asset router with the game asset pipeline

try:
    from core.game_asset_pipeline import register_asset_router
    from conductor.asset_fetcher.asset_router import route_asset

    # Register the asset router at import time
    register_asset_router(route_asset)
except ImportError as _e:
    # The asset router MUST reach build-time imports. A silent pass hides the
    # exact gap CCX Task 7 caught: bs4 uninstalled made this import fail while
    # service.py's `import conductor.asset_fetcher` swallowed it, so no asset
    # routing ever fired. Log loudly instead of failing silently.
    print(f"⚠️  conductor.asset_fetcher: asset router NOT registered: {_e}")

# Export main functions for direct use
from conductor.asset_fetcher.asset_router import route_asset, reset_manifest, get_current_manifest, generate_credits_file