import numpy as np
from PIL import Image

from conductor import visual_quality as vq


def _save(tmp_path, name, arr):
    p = tmp_path / f"{name}.png"
    Image.fromarray(arr.astype(np.uint8)).save(p)
    return p


def _rich():
    rng = np.random.default_rng(1)
    im = np.zeros((540, 960, 3), np.float32)
    y = np.linspace(0, 1, 540)[:, None]
    im[:270] = (60 + y[:270] * 150)[..., None] * np.array([.6, .8, 1.0])
    im[270:] = np.array([60, 110, 50]) + rng.normal(0, 18, (270, 960, 3))
    for _ in range(12):
        x, z = int(rng.integers(0, 860)), int(rng.integers(250, 480))
        im[z:z + 60, x:x + 80] = rng.integers(40, 250, 3)
    return np.clip(im, 0, 255)


def test_black_frame_fails_with_light_advice(tmp_path):
    _save(tmp_path, "play1", np.zeros((540, 960, 3)))
    r = vq.score_dir(tmp_path)
    assert not r["ok"] and any("almost black" in n for n in r["notes"])


def test_flat_colour_frame_fails(tmp_path):
    _save(tmp_path, "play1", np.full((540, 960, 3), (120, 180, 90)))
    r = vq.score_dir(tmp_path)
    assert not r["ok"] and any("one colour covers" in n for n in r["notes"])


def test_rich_scene_passes(tmp_path):
    _save(tmp_path, "play1", _rich())
    assert vq.score_dir(tmp_path)["ok"]


def test_menu_shot_does_not_count_when_play_shots_exist(tmp_path):
    _save(tmp_path, "menu", np.zeros((540, 960, 3)))
    _save(tmp_path, "play1", _rich())
    assert vq.score_dir(tmp_path)["ok"]


def test_empty_dir_is_not_ok(tmp_path):
    assert not vq.score_dir(tmp_path)["ok"]
