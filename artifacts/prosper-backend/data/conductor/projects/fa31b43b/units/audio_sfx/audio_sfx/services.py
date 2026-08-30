import io
import math
import struct
import wave
from .models import SoundType

class AudioSfxService:
    SAMPLE_RATE = 44100
    AMPLITUDE = 0.5  # 50% volume

    # Define sound parameters: (frequency, duration_seconds)
    SOUND_PARAMS = {
        SoundType.EAT: (880, 0.1),
        SoundType.DEATH: (220, 0.5),
        SoundType.POWERUP: (660, 0.3),
        SoundType.LEVEL_UP: (440, 0.4),
        SoundType.GAME_OVER: (110, 1.0),
    }

    def generate_sound(self, sound_type: SoundType) -> bytes:
        if sound_type not in self.SOUND_PARAMS:
            raise ValueError(f"Unsupported sound type: {sound_type}")

        freq, duration = self.SOUND_PARAMS[sound_type]
        num_samples = int(self.SAMPLE_RATE * duration)
        samples = []

        for i in range(num_samples):
            t = i / self.SAMPLE_RATE
            # Simple sine wave
            value = self.AMPLITUDE * math.sin(2 * math.pi * freq * t)
            # Convert to 16-bit PCM
            pcm = int(value * 32767)
            samples.append(pcm)

        # Write to WAV
        buffer = io.BytesIO()
        with wave.open(buffer, 'wb') as wav_file:
            wav_file.setnchannels(1)  # mono
            wav_file.setsampwidth(2)  # 2 bytes per sample (16-bit)
            wav_file.setframerate(self.SAMPLE_RATE)
            # Pack samples as little-endian shorts
            wav_file.writeframes(b''.join(struct.pack('<h', s) for s in samples))

        return buffer.getvalue()