"""Screenshot baselines: recording, comparing, and telling a changed look from run-to-run noise."""
import json
from pathlib import Path

import pytest

from conductor.packs import baselines as b

ROOT = Path(__file__).resolve().parents[1]


def frames(grid, name="g1_after_input"):
    return [{"name": "f1_boot", "colors": 100, "sig": [0] * 144}, {"name": name, "colors": 200, "sig": grid}]


@pytest.fixture
def tmp_baselines(tmp_path, monkeypatch):
    monkeypatch.setattr(b, "DIR", tmp_path)
    return tmp_path


def test_first_run_has_no_baseline_then_records_and_matches(tmp_baselines):
    g = [100 + (i % 7) * 10 for i in range(144)]
    assert b.compare("p", frames(g))["status"] == "none"
    assert b.record("p", frames(g)) and (tmp_baselines / "p.json").is_file()
    assert b.compare("p", frames(g))["status"] == "ok"
    saved = json.loads((tmp_baselines / "p.json").read_text())
    assert list(saved["frames"]) == ["g1_after_input"], "the orbiting menu frame must not be a baseline"


def test_noise_passes_and_a_different_picture_fails(tmp_baselines):
    g = [100 + (i % 7) * 10 for i in range(144)]
    b.record("p", frames(g))
    noisy = [v + (6 if i % 2 else -6) for i, v in enumerate(g)]
    assert b.compare("p", frames(noisy))["status"] == "ok"
    for bad in ([0] * 144, [255] * 144, [255 - v for v in g], [v + 40 for v in g]):
        assert b.compare("p", frames(bad))["status"] == "changed", bad
    assert b.compare("p", frames([0] * 144))["status"] == "changed" and "baseline" in b.compare("p", frames([0] * 144))["detail"]


def test_a_probe_without_signatures_is_not_recorded(tmp_baselines):
    assert not b.record("p", [{"name": "g1_after_input", "colors": 10}]) and not (tmp_baselines / "p.json").exists()
    assert b.compare("p", None)["status"] == "none"


def test_every_3d_template_has_a_baseline_and_they_are_distinguishable():
    from conductor.packs import registry
    packs = registry.primary(registry.discover())
    ids = [i for i, m in packs.items() if m["kind"] == "template" and m["engine"] == "threejs"]
    assert ids
    missing = [i for i in ids if not (ROOT / "conductor" / "packs" / "baselines" / f"{i}.json").is_file()]
    assert not missing, f"record baselines with: python -m conductor.packs baseline {' '.join(missing)}"
    smalls = {i: json.loads((ROOT / "conductor/packs/baselines" / f"{i}.json").read_text())["frames"]["g1_after_input"] for i in ids if i.endswith(".small")}
    names = sorted(smalls)
    close = [(x, y) for k, x in enumerate(names) for y in names[k + 1:] if b.distance(smalls[x], smalls[y]) <= b.THRESHOLD]
    assert not close, f"these games look alike to the baseline check, so it cannot tell them apart: {close}"
