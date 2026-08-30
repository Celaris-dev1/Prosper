"""Preloader for the boot scene.

Simulates the loading of graphical assets, handles missing files, and
provides retry logic. In a real client this would interact with Phaser's
loader, but here we model the behaviour as a service.
"""

import logging
import time
from typing import List, Optional, Sequence

from .asset_manifest import Asset, get_asset_manifest

logger = logging.getLogger(__name__)


class LoadResult:
    """Result of a preload attempt.

    Attributes:
        success: True if all required assets loaded successfully.
        failed_assets: List of Asset objects that failed to load.
        elapsed_time: Time taken for the load attempt in seconds.
    """

    def __init__(
        self,
        success: bool,
        failed_assets: Optional[List[Asset]] = None,
        elapsed_time: float = 0.0,
    ):
        self.success = success
        self.failed_assets = failed_assets or []
        self.elapsed_time = elapsed_time

    def __repr__(self) -> str:
        return (
            f"LoadResult(success={self.success}, "
            f"failed_assets={[a.name for a in self.failed_assets]}, "
            f"elapsed_time={self.elapsed_time:.2f}s)"
        )


class Preloader:
    """Handles asset loading with failure detection and retry.

    Args:
        manifest: Optional list of Asset objects. Defaults to the canonical
            manifest from asset_manifest.
        missing_assets: Optional list of asset names that should be treated
            as missing (simulates file not found). Used for testing and
            simulation.
        network_latency: Simulated delay per asset in seconds. Defaults to 0.1.
    """

    def __init__(
        self,
        manifest: Optional[Sequence[Asset]] = None,
        missing_assets: Optional[Sequence[str]] = None,
        network_latency: float = 0.1,
    ):
        self.manifest = list(manifest) if manifest is not None else get_asset_manifest()
        self.missing_assets = set(missing_assets or [])
        self.network_latency = network_latency
        self._loaded_assets: List[str] = []

    def load_all(self) -> LoadResult:
        """Attempt to load all assets.

        Simulates network latency for each asset and checks for missing files.
        Logs errors for any failed assets.

        Returns:
            LoadResult indicating success/failure and failed assets.
        """
        start_time = time.monotonic()
        failed: List[Asset] = []
        self._loaded_assets = []

        for asset in self.manifest:
            # Simulate network latency
            time.sleep(self.network_latency)

            if asset.name in self.missing_assets:
                logger.error("Asset '%s' not found at path '%s'", asset.name, asset.path)
                failed.append(asset)
            else:
                logger.debug("Loaded asset '%s'", asset.name)
                self._loaded_assets.append(asset.name)

        elapsed = time.monotonic() - start_time
        success = not failed
        result = LoadResult(success=success, failed_assets=failed, elapsed_time=elapsed)

        if success:
            logger.info("All assets loaded successfully in %.2fs", elapsed)
        else:
            logger.warning(
                "Failed to load %d asset(s): %s",
                len(failed),
                ", ".join(a.name for a in failed),
            )

        return result

    def retry(self, missing_assets: Optional[Sequence[str]] = None) -> LoadResult:
        """Retry loading, optionally updating the set of missing assets.

        Args:
            missing_assets: New list of missing asset names. If None, the
                existing set is used.

        Returns:
            LoadResult from the retry attempt.
        """
        if missing_assets is not None:
            self.missing_assets = set(missing_assets)
        logger.info("Retrying asset load...")
        return self.load_all()

    @property
    def loaded_assets(self) -> List[str]:
        """Names of assets that were successfully loaded in the last attempt."""
        return list(self._loaded_assets)