import io
import math
import struct
import wave
from typing import Dict, List, Tuple, Callable

SAMPLE_RATE = 44100

def _generate_samples(freq_dur_pairs: List[Tuple[float, float]], volume: float = 0.5) -> bytes:
    """Generate a WAV file from a list of (frequency, duration) pairs."""
    samples = []
    for freq, dur in freq_dur_pairs:
        num_samples = int(SAMPLE_RATE * dur)
        for i in range(num_samples):
            t = i / SAMPLE_RATE
            value = int(volume * 32767 * math.sin(2 * math.pi * freq * t))
            samples.append(value)
    buf = io.BytesIO()
    with wave.open(buf, 'wb') as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(SAMPLE_RATE)
        wav.writeframes(b''.join(struct.pack('<h', s) for s in samples))
    return buf.getvalue()

def generate_tone(frequency: float, duration: float, volume: float = 0.5) -> bytes:
    """Generate a single sine wave tone as WAV bytes."""
    return _generate_samples([(frequency, duration)], volume)

def generate_sequence(frequencies: List[float], durations: List[float], volume: float = 0.5) -> bytes:
    """Generate a sequence of tones from parallel lists of frequencies and durations."""
    if len(frequencies) != len(durations):
        raise ValueError("frequencies and durations must have the same length")
    pairs = list(zip(frequencies, durations))
    return _generate_samples(pairs, volume)

def eat_sfx() -> bytes:
    """Short high-pitched 'eat' sound."""
    return _generate_samples([(880, 0.1), (1320, 0.1)], volume=0.7)

def death_sfx() -> bytes:
    """Descending 'death' sound."""
    return _generate_samples([(440, 0.2), (220, 0.4)], volume=0.8)

def powerup_sfx() -> bytes:
    """Ascending arpeggio for power-up."""
    return _generate_samples([(523, 0.1), (659, 0.1), (784, 0.1), (1047, 0.2)], volume=0.7)

def shield_sfx() -> bytes:
    """Sustained tone for shield activation."""
    return _generate_samples([(660, 0.3)], volume=0.6)

SFX_REGISTRY: Dict[str, Callable[[], bytes]] = {
    'eat': eat_sfx,
    'death': death_sfx,
    'powerup': powerup_sfx,
    'shield': shield_sfx,
}

def get_sfx(name: str) -> bytes:
    """Return WAV bytes for a named sound effect."""
    if name not in SFX_REGISTRY:
        raise ValueError(f"Unknown sound effect: {name}")
    return SFX_REGISTRY[name]()