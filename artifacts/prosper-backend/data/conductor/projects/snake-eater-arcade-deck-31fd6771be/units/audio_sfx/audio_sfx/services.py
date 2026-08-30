import io
import wave
import numpy as np
from .models import SoundRequest, SoundType

SAMPLE_RATE = 44100

def _generate_tone(frequency: float, duration: float, volume: float = 0.5) -> bytes:
    """Generate a simple sine wave tone as WAV bytes."""
    n_samples = int(SAMPLE_RATE * duration)
    t = np.linspace(0, duration, n_samples, endpoint=False)
    # Apply a simple envelope to avoid clicks
    envelope = np.ones(n_samples)
    attack = int(0.01 * SAMPLE_RATE)
    release = int(0.05 * SAMPLE_RATE)
    if attack > 0:
        envelope[:attack] = np.linspace(0, 1, attack)
    if release > 0:
        envelope[-release:] = np.linspace(1, 0, release)
    wave = np.sin(2 * np.pi * frequency * t) * envelope * volume
    # Convert to 16-bit PCM
    pcm = (wave * 32767).astype(np.int16)
    # Write to WAV
    buf = io.BytesIO()
    with wave.open(buf, 'wb') as wav_file:
        wav_file.setnchannels(1)
        wav_file.setsampwidth(2)
        wav_file.setframerate(SAMPLE_RATE)
        wav_file.writeframes(pcm.tobytes())
    return buf.getvalue()

def generate_eat_sound() -> bytes:
    """Short high-pitched blip."""
    return _generate_tone(880.0, 0.1, 0.5)

def generate_game_over_sound() -> bytes:
    """Descending tone."""
    # Generate a descending sweep
    n_samples = int(SAMPLE_RATE * 0.5)
    t = np.linspace(0, 0.5, n_samples, endpoint=False)
    freq = np.linspace(440, 110, n_samples)
    phase = 2 * np.pi * np.cumsum(freq) / SAMPLE_RATE
    wave = np.sin(phase) * 0.5
    # Envelope
    envelope = np.ones(n_samples)
    attack = int(0.01 * SAMPLE_RATE)
    release = int(0.1 * SAMPLE_RATE)
    envelope[:attack] = np.linspace(0, 1, attack)
    envelope[-release:] = np.linspace(1, 0, release)
    wave *= envelope
    pcm = (wave * 32767).astype(np.int16)
    buf = io.BytesIO()
    with wave.open(buf, 'wb') as wav_file:
        wav_file.setnchannels(1)
        wav_file.setsampwidth(2)
        wav_file.setframerate(SAMPLE_RATE)
        wav_file.writeframes(pcm.tobytes())
    return buf.getvalue()

def generate_powerup_sound() -> bytes:
    """Rising arpeggio."""
    # Generate a single wave with stepwise frequency
    n_samples = int(SAMPLE_RATE * 0.3)
    t = np.linspace(0, 0.3, n_samples, endpoint=False)
    # Stepwise frequency: C5, E5, G5
    freq = np.concatenate([
        np.full(int(0.1 * SAMPLE_RATE), 523.25),
        np.full(int(0.1 * SAMPLE_RATE), 659.25),
        np.full(int(0.1 * SAMPLE_RATE), 783.99)
    ])
    phase = 2 * np.pi * np.cumsum(freq) / SAMPLE_RATE
    wave = np.sin(phase) * 0.5
    envelope = np.ones(n_samples)
    attack = int(0.01 * SAMPLE_RATE)
    release = int(0.05 * SAMPLE_RATE)
    envelope[:attack] = np.linspace(0, 1, attack)
    envelope[-release:] = np.linspace(1, 0, release)
    wave *= envelope
    pcm = (wave * 32767).astype(np.int16)
    buf = io.BytesIO()
    with wave.open(buf, 'wb') as wav_file:
        wav_file.setnchannels(1)
        wav_file.setsampwidth(2)
        wav_file.setframerate(SAMPLE_RATE)
        wav_file.writeframes(pcm.tobytes())
    return buf.getvalue()

def generate_sound(request: SoundRequest) -> bytes:
    """Generate WAV bytes based on request."""
    if request.sound_type == SoundType.EAT:
        return generate_eat_sound()
    elif request.sound_type == SoundType.GAME_OVER:
        return generate_game_over_sound()
    elif request.sound_type == SoundType.POWERUP:
        return generate_powerup_sound()
    elif request.sound_type == SoundType.TONE:
        return _generate_tone(request.frequency, request.duration, request.volume)
    else:
        raise ValueError(f"Unsupported sound type: {request.sound_type}")