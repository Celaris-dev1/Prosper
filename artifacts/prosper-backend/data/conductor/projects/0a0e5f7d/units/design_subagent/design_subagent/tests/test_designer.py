"""Tests for the DesignSubagent service."""

import unittest

from design_subagent import DesignSubagent, DesignSpec


class TestDesignSubagent(unittest.TestCase):
    """Test suite for DesignSubagent."""

    def setUp(self) -> None:
        self.subagent = DesignSubagent()

    def test_supported_genres(self) -> None:
        """Test that supported genres are returned."""
        genres = self.subagent.supported_genres
        self.assertIn("fantasy", genres)
        self.assertIn("sci-fi", genres)
        self.assertIn("horror", genres)
        self.assertIn("cyberpunk", genres)
        self.assertIn("steampunk", self.subagent.supported_genres)
        self.assertIn("post-apocalyptic", self.subagent.supported_genres)

    def test_generate_valid_genre(self) -> None:
        """Test generation for each supported genre."""
        for genre in self.subagent.supported_genres:
            with self.subTest(genre=genre):
                spec = self.subagent.generate(genre)
                self.assertIsInstance(spec, DesignSpec)
                self.assertEqual(spec.genre, genre)
                self.assertIsNotNone(spec.palette)
                self.assertIsNotNone(spec.typography)
                self.assertIsNotNone(spec.hud_layout)
                self.assertGreater(len(spec.asset_prompts), 0)

    def test_generate_case_insensitive(self) -> None:
        """Test that genre matching is case-insensitive."""
        spec = self.subagent.generate("FANTASY")
        self.assertEqual(spec.genre, "fantasy")

    def test_generate_invalid_genre(self) -> None:
        """Test that invalid genre raises ValueError."""
        with self.assertRaises(ValueError):
            self.subagent.generate("unknown")

    def test_generate_non_string(self) -> None:
        """Test that non-string genre raises ValueError."""
        with self.assertRaises(ValueError):
            self.subagent.generate(123)

    def test_spec_to_dict(self) -> None:
        """Test that DesignSpec can be converted to a dictionary."""
        spec = self.subagent.generate("fantasy")
        d = spec.to_dict()
        self.assertEqual(d["genre"], "fantasy")
        self.assertIn("palette", d)
        self.assertIn("typography", d)
        self.assertIn("hud_layout", d)
        self.assertIn("asset_prompts", d)


if __name__ == "__main__":
    unittest.main()