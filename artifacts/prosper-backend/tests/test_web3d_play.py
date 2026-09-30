import shutil
from pathlib import Path

import pytest

from conductor import web3d_play

SEED = Path(__file__).resolve().parent.parent / "conductor" / "skill_seeds" / "threejs__arena_3d__small" / "units"


def test_check_rejects_a_directory_without_index(tmp_path):
    assert web3d_play.check(tmp_path)["verdict"] == "no-canvas"


@pytest.mark.skipif(not shutil.which("node") or not (SEED / "main.js").is_file(), reason="needs node + built seed")
def test_three_arena_seed_is_playable(tmp_path):
    v = web3d_play.check(SEED, keep=tmp_path)
    if v["verdict"] == "not-run":
        pytest.skip(v["detail"])
    assert v["verdict"] == "playable", v
    assert v["probe"]["scene0"] == "menu" and v["probe"]["scene1"] == "arena"
