"""Sound effect generators.

Produces short WAV audio data for game events: a pleasant chime for eating
food and a descending tone for game over. Uses only the Python standard
library to avoid external dependencies.
"""

import io
import math
import struct
import wave

SAMPLE_RATE = 22050  # Hz
AMPLITUDE = 0.5      # 0.0 to 1.0

def _generate_tone(frequencies, durations, sample_rate=SAMPLE_RATE):
    """Generate a WAV byte string from a list of (frequency, duration) pairs.

    Frequencies are in Hz, durations in seconds. A simple sine wave is used.
    """
    frames = []
    for freq, dur in zip(frequencies, durations):
        num_samples = int(sample_rate * dur)
        for i in range(num_samples):
            t = i / sample_rate
            value = AMPLITUDE * math.sin(2 * math.pi * freq * t)
            frames.append(int(value * 32767))

    # Pack as 16-bit little-endian PCM
    pcm_data = b"".join(struct.pack("<h", sample) for sample in frames)

    # Build WAV in memory
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(sample_rate)
        wav.writeframes(pcm_data)
    return buf.getvalue()


def generate_eat_sound():
    """Return WAV bytes for a short, bright chime (two quick notes)."""
    # Two ascending notes: C5 (523.25 Hz) then E5 (659.25 Hz)
    frequencies = [523.25, 659.25]
    durations = [0.08, 0.12]
    return _generate_tone(frequencies, durations)


def generate_game_over_sound():
    """Return WAV bytes for a descending, somber tone (three notes)."""
    # Descending: A4 (440), F4 (349.23), D4 (293.66)
    frequencies = [440.0, 349.23, 293.66]
    durations = [0.15, 0.15, 0.3]
    return _generate_tone(frequencies, durations)