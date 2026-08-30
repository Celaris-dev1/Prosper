import base64
import io
import math
import struct
import wave
from typing import Optional
from .models import SoundEffectRequest, SoundEffectResponse

class AudioSfxService:
    def __init__(self):
        self._effects = {}

    def generate(self, request: SoundEffectRequest) -> SoundEffectResponse:
        audio_data = generate_sound_effect(
            frequency=request.frequency,
            duration_ms=request.duration_ms,
            waveform=request.waveform,
            amplitude=request.amplitude,
            sample_rate=request.sample_rate,
        )
        effect_id = f"{request.name}_{len(self._effects)}"
        response = SoundEffectResponse(
            id=effect_id,
            name=request.name,
            audio_data=audio_data,
            duration_ms=request.duration_ms,
            sample_rate=request.sample_rate,
        )
        self._effects[effect_id] = response
        return response

    def get(self, effect_id: str) -> Optional[SoundEffectResponse]:
        return self._effects.get(effect_id)

    def list(self) -> list[SoundEffectResponse]:
        return list(self._effects.values())

def generate_tone(
    frequency: float,
    duration_ms: int,
    waveform: str = "sine",
    amplitude: float = 0.5,
    sample_rate: int = 44100,
) -> bytes:
    """Generate a WAV file bytes for a tone."""
    num_samples = int(sample_rate * duration_ms / 1000)
    samples = []
    for i in range(num_samples):
        t = i / sample_rate
        if waveform == "sine":
            value = amplitude * math.sin(2 * math.pi * frequency * t)
        elif waveform == "square":
            value = amplitude if math.sin(2 * math.pi * frequency * t) >= 0 else -amplitude
        elif waveform == "sawtooth":
            value = 2 * amplitude * (frequency * t - math.floor(0.5 + frequency * t))
        elif waveform == "triangle":
            value = 2 * amplitude * abs(2 * (frequency * t - math.floor(frequency * t + 0.5))) - amplitude
        else:
            raise ValueError(f"Unsupported waveform: {waveform}")
        # Convert to 16-bit PCM
        sample = int(value * 32767)
        sample = max(-32768, min(32767, sample))
        samples.append(sample)
    # Create WAV in memory
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(sample_rate)
        wav.writeframes(b"".join(struct.pack("<h", s) for s in samples))
    return buf.getvalue()

def generate_sound_effect(
    frequency: float,
    duration_ms: int,
    waveform: str = "sine",
    amplitude: float = 0.5,
    sample_rate: int = 44100,
) -> str:
    """Generate a base64-encoded WAV string."""
    wav_bytes = generate_tone(frequency, duration_ms, waveform, amplitude, sample_rate)
    return base64.b64encode(wav_bytes).decode("ascii")