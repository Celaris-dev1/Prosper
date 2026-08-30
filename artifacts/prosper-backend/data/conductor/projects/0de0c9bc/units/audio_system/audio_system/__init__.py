"""Audio System package.

Provides sound effect generation, loading, and volume management for the
Snake Eater Reborn game. This backend service generates WAV files on demand
and exposes a manager for client-side playback integration.
"""

from .sound_manager import SoundManager
from .volume_control import VolumeControl
from .effects import generate_eat_sound, generate_game_over_sound
from .load_audio import load_or_generate_sound

__all__ = [
    "SoundManager",
    "VolumeControl",
    "generate_eat_sound",
    "generate_game_over_sound",
    "load_or_generate_sound",
]