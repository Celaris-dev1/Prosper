"""Entry point for the boot scene service.

Provides a function to run the boot scene and a simple CLI for testing.
"""

import logging
import sys
from typing import Optional, Sequence

from .preloader import Preloader
from .scene import BootScene

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)


def run_boot_scene(
    missing_assets: Optional[Sequence[str]] = None,
    preloader: Optional[Preloader] = None,
) -> BootScene:
    """Create and start a BootScene.

    Args:
        missing_assets: Optional list of asset names to simulate as missing.
        preloader: Optional Preloader instance to use.

    Returns:
        The started BootScene instance.
    """
    scene = BootScene(preloader=preloader, missing_assets=missing_assets)
    scene.start()
    return scene


def main() -> int:
    """CLI entry point for manual testing."""
    # Simulate a missing asset to demonstrate failure/retry
    missing = ["snake_head"] if "--fail" in sys.argv else None
    scene = run_boot_scene(missing_assets=missing)

    if scene.state == "retry":
        logger.info("Simulating retry with all assets present")
        scene.retry(missing_assets=[])

    if scene.ready:
        logger.info("Boot scene ready. Exiting.")
        return 0
    else:
        logger.error("Boot scene not ready after retry.")
        return 1


if __name__ == "__main__":
    sys.exit(main())