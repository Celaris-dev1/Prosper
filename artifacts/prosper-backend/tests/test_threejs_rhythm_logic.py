"""Rhythm: generated songs charted per difficulty, bots playing them through the judge, plus windows, holds, health and grade."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def sim(tmp_path_factory):
    if not (shutil.which("node") and shutil.which("npx")):
        pytest.skip("needs node")
    out = tmp_path_factory.mktemp("rh") / "sim.mjs"
    subprocess.run(["npx", "--yes", "esbuild@0.24.0", str(ROOT / "tests/js/rhythm_sim.mjs"), "--bundle", "--format=esm", "--platform=node",
                    f"--outfile={out}", "--log-level=error"], check=True, cwd=ROOT)
    r = subprocess.run(["node", str(out)], capture_output=True, text=True, timeout=600)
    assert r.returncode == 0, r.stderr[-800:]
    return json.loads(r.stdout.strip().splitlines()[-1])


def test_charts_follow_the_music(sim):
    charts = sim["charts"]
    assert len(charts) == 9 and all(c["onMusic"] for c in charts)
    for song in {c["song"] for c in charts}:
        e, n, h = (next(c for c in charts if c["song"] == song and c["diff"] == d) for d in ("easy", "normal", "hard"))
        assert e["n"] < n["n"] < h["n"] and e["holds"] == 0 < n["holds"], (e, n, h)
        assert all(min(c["lanes"]) >= 8 for c in (e, n, h)), (e, n, h)
        assert all(c["minGap"] >= 0.2 for c in (e, n, h)) and 0.7 < e["nps"] < 1.5 and h["nps"] < 3.6


def test_bots_rank_by_skill(sim):
    plays = sim["plays"]
    assert all(p["grade"] == "S" for p in plays if p["bot"] == "pro")
    assert all(p["grade"] in ("S", "A") for p in plays if p["bot"] == "good")
    assert all(p["grade"] in ("B", "C", "D") for p in plays if p["bot"] == "weak")
    for p in plays:
        good = next(q for q in plays if q["song"] == p["song"] and q["diff"] == p["diff"] and q["bot"] == "good")
        if p["bot"] == "weak":
            assert good["acc"] > p["acc"] + 0.08 and good["score"] > p["score"]


def test_judge_rules(sim):
    r = sim["rules"]
    assert r["windows"] == ["perfect", "great", "good", None]
    assert r["breakHold"] == [1, 0] and r["fullHold"] is True
    assert r["allMiss"][0] == 4 and r["allMiss"][1] == 0 and r["allMiss"][2] < 0.6
    assert r["multiplier"] == [4, 60, "S"] and r["fail"] == [True, "F"] and r["noFail"] is False
    assert r["deterministic"] and r["sections"] == ["intro", "verse", "chorus", "bridge", "outro"]


def test_rhythm_brief_routes_to_the_template():
    from conductor import game_families as gf
    assert gf.family_of_3d("", "a 3d rhythm game with neon notes") == "rhythm_3d"
    assert gf.family_of_3d("", "hit the notes to the beat like guitar hero") == "rhythm_3d"
