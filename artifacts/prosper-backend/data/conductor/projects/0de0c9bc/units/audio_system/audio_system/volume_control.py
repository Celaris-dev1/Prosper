"""Volume control for the audio system.

Provides a simple, thread‑safe volume manager with mute support.
"""

import threading


class VolumeControl:
    """Manages volume level (0.0 to 1.0) and mute state."""

    def __init__(self, initial_volume: float = 1.0):
        if not 0.0 <= initial_volume <= 1.0:
            raise ValueError("Volume must be between 0.0 and 1.0")
        self._volume = initial_volume
        self._muted = False
        self._lock = threading.Lock()

    def set_volume(self, volume: float) -> None:
        """Set the volume level (0.0 to 1.0)."""
        if not 0.0 <= volume <= 1.0:
            raise ValueError("Volume must be between 0.0 and 1.0")
        with self._lock:
            self._volume = volume

    def get_volume(self) -> float:
        """Return the current volume level."""
        with self._lock:
            return self._volume

    def mute(self) -> None:
        """Mute all audio."""
        with self._lock:
            self._muted = True

    def unmute(self) -> None:
        """Unmute audio."""
        with self._lock:
            self._muted = False

    def is_muted(self) -> bool:
        """Return True if audio is muted."""
        with self._lock:
            return self._muted

    def effective_volume(self) -> float:
        """Return the effective volume (0.0 if muted, otherwise volume)."""
        with self._lock:
            return 0.0 if self._muted else self._volume