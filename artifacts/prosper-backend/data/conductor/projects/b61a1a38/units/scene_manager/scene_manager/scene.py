"""Base Scene class for the Snake Eater game.

All scenes inherit from this and implement the lifecycle hooks:
create, update, destroy, and handle_resize.
"""

from abc import ABC, abstractmethod
from typing import Any, Dict


class Scene(ABC):
    """Abstract base class for all game scenes."""

    def __init__(self, manager: "SceneManager") -> None:
        """Initialize the scene with a reference to its manager.

        Args:
            manager: The SceneManager that owns this scene.
        """
        self.manager = manager
        self.is_active = False
        self.objects: Dict[str, Any] = {}

    @abstractmethod
    def create(self, data: Dict[str, Any] | None = None) -> None:
        """Set up the scene when it becomes active.

        Args:
            data: Optional data passed from the previous scene.
        """
        raise NotImplementedError

    @abstractmethod
    def update(self, delta_time: float) -> None:
        """Update the scene logic each frame.

        Args:
            delta_time: Time elapsed since the last update in seconds.
        """
        raise NotImplementedError

    @abstractmethod
    def destroy(self) -> None:
        """Clean up all resources and listeners when the scene ends."""
        raise NotImplementedError

    def handle_resize(self, width: int, height: int) -> None:
        """Handle window resize events.

        Args:
            width: New window width in pixels.
            height: New window height in pixels.
        """
        # Default no-op; subclasses may override.
        pass

    def start(self, data: Dict[str, Any] | None = None) -> None:
        """Called by the manager to activate the scene."""
        self.is_active = True
        self.create(data)

    def stop(self) -> None:
        """Called by the manager to deactivate the scene."""
        self.is_active = False
        self.destroy()