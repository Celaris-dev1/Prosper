import shutil
from pathlib import Path

import pytest

from conductor import mp_play

SEED = Path(__file__).resolve().parent.parent / "conductor" / "skill_seeds" / "threejs__arena_3d__small" / "units"


def _ok(**k):
    p = {"a": {"connected": True, "seesPeer": True, "moved": True}, "b": {"connected": True, "seesPeer": True, "followed": True},
         "gap": 0.4, "travel": 9.0, "errors": []}
    p.update(k)
    return p


def test_judge_mp_ok():
    assert mp_play.judge_mp(_ok())["verdict"] == "mp-ok"


def test_judge_mp_failure_ladder():
    assert mp_play.judge_mp({"fatal": "x"})["verdict"] == "not-run"
    assert mp_play.judge_mp(_ok(a={"connected": False}))["verdict"] == "mp-no-connect"
    assert mp_play.judge_mp(_ok(b={"connected": True, "seesPeer": False}))["verdict"] == "mp-no-peer"
    assert mp_play.judge_mp(_ok(a={"connected": True, "seesPeer": True, "moved": False}))["verdict"] == "mp-no-move"
    assert mp_play.judge_mp(_ok(b={"connected": True, "seesPeer": True, "followed": False}))["verdict"] == "mp-desync"
    assert mp_play.judge_mp(_ok(gap=9.5))["verdict"] == "mp-desync"


def test_check_rejects_directory_without_index(tmp_path):
    assert mp_play.check(tmp_path)["verdict"] == "no-canvas"


@pytest.mark.skipif(not shutil.which("node") or not (SEED / "main.js").is_file()
                    or not (mp_play.SERVER_DIR / "node_modules").is_dir(), reason="needs node, the built seed and backend deps")
def test_three_arena_passes_the_two_client_gate(tmp_path):
    v = mp_play.check(SEED, keep=tmp_path)
    if v["verdict"] == "not-run":
        pytest.skip(v["detail"])
    assert v["verdict"] == "mp-ok", v
