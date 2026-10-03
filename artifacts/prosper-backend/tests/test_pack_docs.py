"""Generated template docs: knobs, controls, add-ons, credits (no bare folder names), verification; and the index."""
import json
from pathlib import Path

import pytest

from conductor.packs import docs, registry


@pytest.fixture(scope="module")
def entries():
    return registry.discover()


def render(entries, pid):
    packs = registry.primary(entries)
    e = next((x for x in entries[pid] if x.origin == "seed"), entries[pid][0])
    return docs.render(e, packs, entries)


def test_city_builder_doc_has_everything(entries):
    t = render(entries, "threejs.city_builder.large")
    assert "## How to play" in t and "**WASD / ARROWS**: pan the camera" in t and "**X**: demolish mode" in t
    assert "| `goal` | int | `80` | 10 to 200 |" in t and "| `difficulty` | choice | `normal` | easy / normal / hard |" in t
    assert "`threejs.strategy_3d.trade_ships` (included)" in t
    assert "Kenney Hexagon Kit — Kenney (www.kenney.nl)" in t and "- assets3d" not in t and "- audio" not in t
    assert "Uncovered files: 0" in t and "Level `gated`, gate `play`" in t and "do not edit by hand" in t


def test_a_small_template_lists_the_add_ons_that_can_extend_it(entries):
    t = render(entries, "threejs.strategy_3d.small")
    assert "`threejs.strategy_3d.extra_waves` (can be added" in t and "`threejs.strategy_3d.airstrike` (can be added" in t
    assert "day_night" not in t, "add-ons written for the city builder must not be offered to the tower defense"
    big = render(entries, "threejs.strategy_3d.large")
    assert "`threejs.strategy_3d.airstrike` (included)" in big and "(can be added" not in big
    t2 = render(entries, "phaser.shooter.small")
    assert "| `lives` | int | `3` | 1 to 9 |" in t2


def test_packs_without_knobs_say_so_and_failing_ones_are_marked(entries):
    t = render(entries, "godot.arena_3d.small")
    assert "declares no knobs yet" in t and "currently failing" in t


def test_write_all_makes_a_doc_per_template_and_an_index(tmp_path):
    files = docs.write_all(out=tmp_path)
    ids = {p.stem for p in files}
    assert {"phaser.management.small", "threejs.city_builder.small", "phaser.narrative_ui.small"} <= ids
    idx = (tmp_path / "README.md").read_text()
    assert "[threejs.city_builder.large](threejs.city_builder.large.md)" in idx and "**failing**" in idx
    assert not any(p.stem.startswith("?") for p in files)
