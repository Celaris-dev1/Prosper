"""An explicit size in the request decides the frontend plan's scale."""
from conductor.decomposer import GameDecomposer


def _scale(genre, desc):
    d = GameDecomposer.__new__(GameDecomposer)
    return d._derive_frontend_plan(genre, "phaser", {"name": "small"}, desc)["scale"]


def test_explicit_size_beats_genre_default():
    assert _scale("tower_defense", "A large-sized tower defense game") == "large"
    assert _scale("card_game", "A medium-sized card battler") == "medium"


def test_genre_default_without_explicit_size():
    assert _scale("tower_defense", "A tower defense game") == "medium"
