"""Audio file loading and on‑demand generation.

Checks for a pre‑existing WAV file; if missing, generates it using the
effect generators and saves it to disk. Returns the file path.
"""

import os
from pathlib import Path

from .effects import generate_eat_sound, generate_game_over_sound

# Default directory for generated audio files
DEFAULT_AUDIO_DIR = Path(__file__).parent / "generated"

# Map logical sound names to generator functions
_SOUND_GENERATORS = {
    "eat": generate_eat_sound,
    "game_over": generate_game_over_sound,
}


def _safe_name(name: str) -> str:
    """Validate and sanitize a sound name to prevent path traversal."""
    if not name or not name.isalnum():
        raise ValueError("Sound name must be alphanumeric")
    return name


def load_or_generate_sound(name: str, audio_dir: Path = DEFAULT_AUDIO_DIR) -> str:
    """Return the path to a WAV file for the given sound name.

    If the file does not exist, it is generated and saved. The name must be
    one of the known sound names ('eat' or 'game_over').
    """
    safe_name = _safe_name(name)
    if safe_name not in _SOUND_GENERATORS:
        raise ValueError(f"Unknown sound name: {name}")

    # Ensure the directory exists
    audio_dir.mkdir(parents=True, exist_ok=True)

    file_path = audio_dir / f"{safe_name}.wav"
    if not file_path.exists():
        data = _SOUND_GENERATORS[safe_name]()
        file_path.write_bytes(data)

    return str(file_path)