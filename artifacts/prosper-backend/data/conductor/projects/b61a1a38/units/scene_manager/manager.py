"""Scene manager for handling game scenes."""

from collections import defaultdict


class Scene:
    """Base class for all scenes."""

    def __init__(self, manager):
        """Initialize the scene.

        Args:
            manager: The scene manager that owns this scene.
        """
        self.manager = manager

    def handle_event(self, event):
        """Handle input events.

        Args:
            event: The event to process.
        """
        raise NotImplementedError

    def update(self, dt):
        """Update the scene state.

        Args:
            dt: Delta time since last update.
        """
        raise NotImplementedError

    def draw(self, surface):
        """Render the scene.

        Args:
            surface: The surface to draw on.
        """
        raise NotImplementedError


class SceneManager:
    """Manages scene transitions and updates."""

    def __init__(self):
        """Initialize the scene manager."""
        self._scenes = {}
        self._current = None
        self._next = None

    def register(self, name, scene):
        """Register a scene with a name.

        Args:
            name: The unique name for the scene.
            scene: The scene instance.
        """
        self._scenes[name] = scene

    def switch_to(self, name):
        """Queue a scene switch.

        Args:
            name: The name of the scene to switch to.
        """
        if name not in self._scenes:
            raise ValueError(f"Scene '{name}' not registered")
        self._next = name

    def update(self, dt):
        """Update the current scene.

        Args:
            dt: Delta time since last update.
        """
        if self._next is not None:
            self._current = self._scenes[self._next]
            self._next = None
        if self._current:
            self._current.update(dt)

    def handle_event(self, event):
        """Pass an event to the current scene.

        Args:
            event: The event to process.
        """
        if self._current:
            self._current.handle_event(event)

    def draw(self, surface):
        """Draw the current scene.

        Args:
            surface: The surface to draw on.
        """
        if self._current:
            self._current.draw(surface)