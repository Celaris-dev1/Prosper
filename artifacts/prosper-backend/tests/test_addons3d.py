"""three.js add-ons: the host contract, the three city-builder add-ons played against the real City, and the static lint/select/compose plumbing."""
import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest

from conductor import addons
from conductor.addons import compose as compose_mod

ROOT = Path(__file__).resolve().parents[1]
three_cache = Path(os.environ.get("PROSPER_THREE_CACHE") or Path(os.environ.get("TMPDIR", "/tmp")) / "prosper_three_0.170.0")


@pytest.fixture(scope="module")
def sim(tmp_path_factory):
    if not (shutil.which("node") and shutil.which("npx")):
        pytest.skip("needs node")
    if not (three_cache / "node_modules" / "three").is_dir():
        pytest.skip("three.js cache missing (run conductor.skill_seeds.build_seed once)")
    out = tmp_path_factory.mktemp("addon3d") / "sim.mjs"
    env = dict(os.environ, NODE_PATH=str(three_cache / "node_modules"))
    subprocess.run(["npx", "--yes", "esbuild@0.24.0", str(ROOT / "tests/js/addon3d_sim.mjs"), "--bundle", "--format=esm", "--platform=node",
                    f"--outfile={out}", "--log-level=error"], check=True, env=env, cwd=ROOT)
    r = subprocess.run(["node", str(out)], capture_output=True, text=True, timeout=300)
    assert r.returncode == 0, r.stderr[-800:]
    return json.loads(r.stdout.strip().splitlines()[-1])


def test_host_contract(sim):
    assert all(sim["host"].values()), sim["host"]


def test_missing_capabilities_are_reported_not_fatal(sim):
    assert sim["missingReported"], sim["missing"]


def test_day_night_moves_the_sun(sim):
    d = sim["dayNight"]
    assert d["varied"] and d["positive"] and d["sample"][0] > 2 * d["sample"][1], d


def test_random_events_are_deterministic_and_safe(sim):
    e = sim["events"]
    assert e["fired"] >= 5 and e["deterministic"] and e["nonNegative"] and e["fireBurnsAHouse"] and e["noFiresOption"], e


def test_trade_ships_pay_by_markets_and_leave(sim):
    s = sim["ships"]
    assert s["docked"] == 1 and s["paidAtLeastBase"] and s["payouts"][1] > s["payouts"][0] and s["shipRemoved"], s


def test_self_tests_pass_and_everything_installs(sim):
    assert sim["allInstalled"] and all(t["ok"] for t in sim["selfTests"]), sim["selfTests"]
    assert sim["reportKeys"] == ["day_night", "random_events", "trade_ships"]


def test_extra_waves_extend_the_real_wave_table_once(sim):
    e = sim["extraWaves"]
    assert e["added"] == 5 and e["total"] == 15 and e["harder"] and e["bossEveryThird"] and e["validKinds"], e
    assert e["systemPlaysAll"] and e["noDoubleAdd"] and e["toast"] == "15 WAVES TO SURVIVE", e


def test_airstrike_hits_everything_obeys_cooldown_and_pause(sim):
    a = sim["airstrike"]
    assert a["installed"] and a["first"] and a["secondBlockedByCooldown"] and a["toastCooldown"] and a["notWhilePaused"], a
    assert a["ringsSpawned"] and a["ringsCleaned"] and a["killedOne"] and a["cooling"] and a["ready"] and a["third"], a
    assert sim["strikeCounts"] == {"hit": 2, "killed": 1}, sim["strikeCounts"]


def test_weather_cycles_thickens_fog_and_respects_reduced_motion(sim):
    w = sim["weather"]
    assert w["planDeterministic"] and w["planOrdered"] and w["spells"] >= 20
    assert w["normal"]["installed"] and w["normal"]["falls"] >= 2 and w["normal"]["sawParticles"] and w["normal"]["inBox"] and w["normal"]["follows"] and w["fogThickens"]
    assert w["calmKeepsFog"] and w["calmNoParticles"] and w["calm"]["report"]["reduced"] is True and w["normal"]["report"]["reduced"] is False
    assert w["noFogOk"], "a scene without fog must not break the add-on"


def test_perf_overlay_counts_whole_frames_and_flags_budget(sim):
    p = sim["perf"]
    assert p["installed"] and p["autoResetOff"] and p["resetEachUpdate"] and p["drawCalls"] == 120 and p["triangles"] == 50000
    assert p["overBudget"] and p["text"] and p["budget"] == [0, 3] and p["fps"] > 0


def test_perf_overlay_fps_counts_rendered_frames_not_update_steps(sim):
    assert 25 <= sim["perfFps"]["fps"] <= 35, sim["perfFps"]          # 15 animation frames in 0.5 s, while 30 fixed steps ran


def test_add_ons_install_before_the_city_exists(sim):
    assert sim["earlyInstall"] and sim["earlyThenPlays"], sim


def test_lint_is_clean():
    assert addons.lint() == []


def test_select_by_scale_and_template():
    t = "threejs.city_builder.small"
    ids = lambda scale: sorted(a["id"] for a in addons.select("strategy_3d", scale, "", template=t))
    assert ids("small") == [] and ids("medium") == ["day_night", "random_events", "weather"] and ids("large") == ["day_night", "perf_overlay", "random_events", "trade_ships", "weather"]
    racing = lambda scale: sorted(a["id"] for a in addons.select("racing_3d", scale, "", template="threejs.racing_3d.small"))
    assert racing("small") == [] and racing("medium") == ["ghost_lap", "weather"] and racing("large") == ["ghost_lap", "item_boxes", "perf_overlay", "weather"]
    assert [a["id"] for a in addons.select("top_down_action", "large", "", template="phaser.shooter.small") if a["id"] in ("weather", "perf_overlay")] == [], "common 3D add-ons must not reach Phaser templates"
    td = lambda scale: sorted(a["id"] for a in addons.select("strategy_3d", scale, "", template="threejs.strategy_3d.small"))
    assert td("small") == [] and td("medium") == ["extra_waves", "weather"] and td("large") == ["airstrike", "extra_waves", "perf_overlay", "weather"]
    other = [a["id"] for a in addons.select("strategy_3d", "large", "", template="threejs.some_other.small")]
    assert other == ["perf_overlay", "weather"], "template-specific add-ons are not offered to another template; the common ones are"
    assert [a["id"] for a in addons.select("strategy_3d", "small", "make it a harbour with trade ships", template=t)] == ["trade_ships"]


def test_files_for_a_three_build():
    chosen = addons.select("strategy_3d", "medium", "", template="threejs.city_builder.small")
    paths = [p for p, _ in addons.files(chosen)]
    assert "addons/host.js" in paths and "addons/index.js" in paths and "addons/day_night/index.js" in paths
    idx = dict(addons.files(chosen))["addons/index.js"]
    assert "from './day_night/index.js'" in idx and '"every": 9' in idx


def test_compose_makes_a_medium_seed(tmp_path):
    r = compose_mod.compose("threejs__city_builder__small", "medium", dest="_test_city_medium")
    try:
        d = Path(r["path"])
        meta = json.loads((d / "SKILL.json").read_text())
        assert meta["scale"] == "medium" and meta["addons"] == ["day_night", "random_events", "weather"] and "(medium)" in meta["name"]
        assert meta["addon_packs"] == ["threejs.strategy_3d.day_night", "threejs.strategy_3d.random_events", "threejs.common_3d.weather"] and meta["knobs_from"] == "threejs__city_builder__small"
        assert (d / "units/addons/random_events/index.js").is_file() and not (d / "pack.json").exists()
        assert (d / "units/integration_pass/main.js").read_text() == (compose_mod.SEEDS / "threejs__city_builder__small/units/integration_pass/main.js").read_text()
    finally:
        shutil.rmtree(compose_mod.SEEDS / "_test_city_medium", ignore_errors=True)


def test_perf_overlay_keeps_the_last_drawn_frame_when_updates_outnumber_frames(sim):
    assert sim["perfLowFps"] == {"drawCalls": 77, "triangles": 12345}, "at a low frame rate most updates see zeroed counters; the panel must not show 0"
