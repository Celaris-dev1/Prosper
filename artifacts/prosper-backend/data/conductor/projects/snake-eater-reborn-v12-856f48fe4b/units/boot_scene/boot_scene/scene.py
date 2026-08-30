"""Boot scene implementation.

Manages the boot sequence: preloading assets, handling failures, and
transitioning to the main menu. Guards against duplicate starts via a
ready flag.
"""

import logging
from typing import Optional, Sequence

from .asset_manifest import Asset, get_asset_manifest
from .preloader import LoadResult, Preloader

logger = logging.getLogger(__name__)


class BootScene:
    """Boot scene controller.

    Args:
        preloader: Optional Preloader instance. If not provided, a default
            one is created using the canonical manifest.
        missing_assets: Optional list of asset names to simulate as missing.
            Only used if preloader is not provided.
    """

    def __init__(
        self,
        preloader: Optional[Preloader] = None,
        missing_assets: Optional[Sequence[str]] = None,
    ):
        self.preloader = preloader or Preloader(missing_assets=missing_assets)
        self._ready = False
        self._started = False
        self.state = "idle"  # idle, loading, ready, retry, error

    @property
    def ready(self) -> bool:
        """True if the scene has successfully completed preloading."""
        return self._ready

    def start(self) -> None:
        """Start the boot scene.

        Raises:
            RuntimeError: If start() is called more than once.
        """
        if self._started:
            raise RuntimeError("BootScene.start() called more than once")
        self._started = True
        logger.info("Boot scene started")
        self.state = "loading"
        self._preload()

    def _preload(self) -> None:
        """Run the preloader and handle the result."""
        result = self.preloader.load_all()
        if result.success:
            self._on_load_success(result)
        else:
            self._on_load_failure(result)

    def _on_load_success(self, result: LoadResult) -> None:
        """Handle successful asset loading."""
        logger.info("Boot scene preload successful")
        self._ready = True
        self.state = "ready"
        self._transition_to_main_menu()

    def _on_load_failure(self, result: LoadResult) -> None:
        """Handle asset loading failure by showing retry overlay."""
        logger.error("Boot scene preload failed: %s", result)
        self.state = "retry"
        # In a real client this would display a retry overlay.
        # Here we just log and wait for retry() to be called.
        logger.info("Retry overlay displayed. Call retry() to try again.")

    def retry(self, missing_assets: Optional[Sequence[str]] = None) -> None:
        """Retry the preload after a failure.

        Args:
            missing_assets: Optional new list of missing asset names.
        """
        if self.state != "retry":
            logger.warning("retry() called but scene is not in retry state")
            return
        logger.info("Retrying boot scene preload")
        self.state = "loading"
        result = self.preloader.retry(missing_assets=missing_assets)
        if result.success:
            self._on_load_success(result)
        else:
            self._on_load_failure(result)

    def _transition_to_main_menu(self) -> None:
        """Transition to the main_menu scene.

        In a real client this would call scene.start('main_menu').
        Here we just log the transition.
        """
        logger.info("Transitioning to main_menu scene")
        # Placeholder for actual scene transition
        self.state = "ready"

    def create(self) -> None:
        """Create the scene (called after preload in Phaser)."""
        if not self._ready:
            raise RuntimeError("Cannot create scene before preload is complete")
        logger.info("Boot scene create() called")

    def update(self) -> None:
        """Update loop (called every frame in Phaser)."""
        if self.state == "retry":
            # In a real client this would handle retry button clicks.
            pass
        elif self.state == "ready":
            # No-op; scene is about to transition.
            pass
        else:
            logger.debug("Boot scene update in state %s", self.state)