"""Sound manager for the game.

Coordinates sound effect loading, volume control, and playback. In this
backend implementation, it provides file paths for the client to play and
tracks volume/mute state. The actual audio playback happens client‑side
(Phaser), but this manager ensures the correct files are available.
"""

from pathlib import Path

from .load_audio import load_or_generate_sound
from .volume_control import VolumeControl


class SoundManager:
    """High‑level interface for game audio."""

    def __init__(self, audio_dir: Path = None):
        self._audio_dir = audio_dir or Path(__file__).parent / "generated"
        self._volume_control = VolumeControl()
        self._sound_paths = {}

    def unlock_audio(self) -> None:
        """Prepare audio for playback.

        In a browser environment this would resume the AudioContext. Here it
        is a no‑op, but it exists to mirror the client API.
        """
        # No‑op in backend; client handles actual unlocking.
        pass

    def get_sound_path(self, name: str) -> str:
        """Return the file path for a named sound, generating it if needed."""
        if name not in self._sound_paths:
            self._sound_paths[name] = load_or_generate_sound(name, self._audio_dir)
        return self._sound_paths[name]

    def play_eat(self) -> str:
        """Return the path to the eating sound file."""
        return self.get_sound_path("eat")

    def play_game_over(self) -> str:
        """Return the path to the game over sound file."""
        return self.get_sound_path("game_over")

    def set_volume(self, volume: float) -> None:
        """Set the volume level (0.0 to 1.0)."""
        self._volume_control.set_volume(volume)

    def get_volume(self) -> float:
        """Return the current volume level."""
        return self._volume_control.get_volume()

    def mute(self) -> None:
        """Mute all audio."""
        self._volume_control.mute()

    def unmute(self) -> None:
        """Unmute audio."""
        self._volume_control.unmute()

    def is_muted(self) -> bool:
        """Return True if audio is muted."""
        return self._volume_control.is_muted()