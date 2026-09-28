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


def _flow(genre, desc):
    d = GameDecomposer.__new__(GameDecomposer)
    fp = d._derive_frontend_plan(genre, "phaser", {"name": "small"}, desc)
    return {s["key"]: s.get("transitions_to") for s in fp["scenes"]}


def test_every_phaser_plan_has_a_play_scene_behind_the_menu():
    from conductor.phaser_integration import _role
    for genre, desc in (("puzzle", "A small-sized match-3 puzzle; victory screen"),
                        ("tower_defense", "A large-sized tower defense; game over / victory screen"),
                        ("card_game", "A medium-sized deckbuilder card battler with battles")):
        flow = _flow(genre, desc)
        first = flow["main_menu"][0]
        assert _role(first, "preloader") == "game", (genre, flow)
        assert "matchmaking" not in flow and "hero_select" not in flow and "end_screen" not in flow


def test_synthesize_adds_a_game_scene_instead_of_hijacking_the_menu(tmp_path):
    from conductor import phaser_integration as PI
    fp = {"boot": "preloader", "scenes": [{"key": k, "transitions_to": []}
                                          for k in ("preloader", "main_menu", "game_over", "victory")]}
    files, _, _ = PI.synthesize(tmp_path, fp, [], "T", "grid_puzzle", [])
    names = [f for f, _ in files]
    assert any(f.endswith("scenes/MainMenuScene.ts") for f in names), names
    assert any(f.endswith("scenes/GameScene.ts") for f in names)
