"""Hero sprite module: brief-to-hero lookup and PNG frame rendering."""
import pytest
from PIL import Image

from conductor.asset_fetcher import hero_sprites as hs

FRAMES = ("player_idle", "player_walk_a", "player_walk_b", "player_jump", "player_hit")


@pytest.mark.parametrize(
    "text, expected",
    [
        ("Penguin Endless Runner", "penguin"),
        ("penguins on ice", "penguin"),
        ("A fox hops across rooftops", "fox"),
        ("foxes", "fox"),
        ("Knight quest", "knight"),
        ("robot factory", "robot"),
        ("Kitty Jump", "cat"),
        ("little kitten", "cat"),
        ("a cat", "cat"),
        ("Toad Hopper", "frog"),
        ("frogs and toads", "frog"),
        ("bears in the forest", "bear"),
        ("Samurai dash", "ninja"),
        ("ninjas", "ninja"),
        ("astronaut on mars", "astronaut"),
        ("slime king", "slime"),
        ("Penguin Fox", "penguin"),  # first match wins
        ("Penguin Endless Runner", "penguin"),
        ("", None),
        ("   ", None),
        ("Space shooter with asteroids", None),
        ("catching coins", None),  # whole words only
        ("foxglove garden", None),
        ("bearing gifts", None),
        (None, None),
    ],
)
def test_hero_for(text, expected):
    assert hs.hero_for(text) == expected


def test_every_hero_is_reachable_by_its_own_name():
    for hero in hs.HEROES:
        assert hs.hero_for(f"a {hero} game") == hero


@pytest.mark.parametrize("hero", hs.HEROES)
def test_render_writes_five_rgba_frames(tmp_path, hero):
    paths = hs.render(hero, tmp_path, 128)

    assert set(paths) == set(FRAMES)
    for key in FRAMES:
        path = paths[key]
        assert path == tmp_path / f"{key}.png"
        assert path.is_file()

        with Image.open(path) as im:
            assert im.format == "PNG"
            assert im.mode == "RGBA"
            assert im.size == (128, 128)
            rgba = im.convert("RGBA")
            alpha = rgba.getchannel("A")

            for x, y in ((0, 0), (127, 0), (0, 127), (127, 127)):
                assert alpha.getpixel((x, y)) == 0, f"{key} corner ({x},{y}) not transparent"

            bbox = alpha.getbbox()
            assert bbox is not None, f"{key} is empty"
            height = bbox[3] - bbox[1]
            assert 0.5 * 128 <= height <= 0.8 * 128, f"{key} height {height}px out of range"
            assert bbox[3] <= 128 * 0.95, f"{key} feet too low"


def test_render_rejects_unknown_hero(tmp_path):
    with pytest.raises(ValueError):
        hs.render("dragon", tmp_path, 128)


def test_frames_differ_between_poses(tmp_path):
    paths = hs.render("fox", tmp_path, 64)
    data = {k: Image.open(p).tobytes() for k, p in paths.items()}
    assert len(set(data.values())) == len(FRAMES)
