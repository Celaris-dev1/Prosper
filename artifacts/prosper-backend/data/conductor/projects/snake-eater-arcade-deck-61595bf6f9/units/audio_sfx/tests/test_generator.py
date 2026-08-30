import io
import unittest
import wave

from audio_sfx.generator import (
    generate_tone,
    generate_sequence,
    eat_sfx,
    death_sfx,
    powerup_sfx,
    shield_sfx,
    get_sfx,
    SFX_REGISTRY,
)

class TestSfxGenerator(unittest.TestCase):

    def _check_wav(self, data: bytes, expected_duration: float = 0.1):
        """Verify WAV header and basic properties."""
        buf = io.BytesIO(data)
        with wave.open(buf, 'rb') as wav:
            self.assertEqual(wav.getnchannels(), 1)
            self.assertEqual(wav.getsampwidth(), 2)
            self.assertEqual(wav.getframerate(), 44100)
            frames = wav.getnframes()
            self.assertGreater(frames, 0)
            # Duration should be close to expected (allow small tolerance)
            actual_duration = frames / 44100
            self.assertAlmostEqual(actual_duration, expected_duration, delta=0.05)

    def test_generate_tone(self):
        data = generate_tone(440, 0.2)
        self._check_wav(data, 0.2)
        self.assertGreater(len(data), 100)

    def test_generate_sequence(self):
        data = generate_sequence([440, 880], [0.1, 0.1])
        self._check_wav(data, 0.2)
        self.assertGreater(len(data), 100)

    def test_generate_sequence_mismatched_lengths(self):
        with self.assertRaises(ValueError):
            generate_sequence([440], [0.1, 0.2])

    def test_eat_sfx(self):
        data = eat_sfx()
        self._check_wav(data, 0.2)
        self.assertGreater(len(data), 100)

    def test_death_sfx(self):
        data = death_sfx()
        self._check_wav(data, 0.6)
        self.assertGreater(len(data), 100)

    def test_powerup_sfx(self):
        data = powerup_sfx()
        self._check_wav(data, 0.5)
        self.assertGreater(len(data), 100)

    def test_shield_sfx(self):
        data = shield_sfx()
        self._check_wav(data, 0.3)
        self.assertGreater(len(data), 100)

    def test_get_sfx_valid(self):
        for name in SFX_REGISTRY:
            data = get_sfx(name)
            self.assertGreater(len(data), 0)

    def test_get_sfx_invalid(self):
        with self.assertRaises(ValueError):
            get_sfx('nonexistent')

if __name__ == '__main__':
    unittest.main()