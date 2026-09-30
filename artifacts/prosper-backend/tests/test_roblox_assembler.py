import json
import shutil
from pathlib import Path

import pytest

from conductor import roblox_verify as rv
from core import roblox_assembler as ra

SEED = Path(__file__).resolve().parent.parent / "conductor" / "skill_seeds" / "roblox__arena_3d__small" / "units"


def _split_units(tmp_path):
    """Spread the seed over three units, the way a build would: rules, server glue, client."""
    units = tmp_path / "units"
    for name, parts in {"arena_rules": [("src/shared", "src/shared"), ("tests", "tests")],
                        "match_server": [("src/server", "src/server")], "hud_client": [("src/client", "src/client")]}.items():
        for src, dst in parts:
            shutil.copytree(SEED / src, units / name / dst)
    return units


def test_assemble_merges_units_and_keeps_provenance(tmp_path):
    units = _split_units(tmp_path)
    rep = ra.assemble(units, tmp_path / "build")
    assert rep["conflicts"] == [] and rep["project_file"] == "template"
    assert ra.owner_of("src/shared/Logic/Damage.luau", rep["provenance"]) == "arena_rules"
    assert ra.owner_of("src/server/Drones.luau", rep["provenance"]) == "match_server"
    assert ra.owner_of("src/client/Hud.luau", rep["provenance"]) == "hud_client"
    assert json.loads((tmp_path / "build" / "default.project.json").read_text())["name"] == "IonArena"


def test_two_units_writing_the_same_file_is_a_conflict(tmp_path):
    units = _split_units(tmp_path)
    shutil.copytree(SEED / "src/shared", units / "zz_dup" / "src/shared")
    rep = ra.assemble(units, tmp_path / "build")
    assert any("Config.luau" in c for c in rep["conflicts"])


@pytest.mark.skipif(not rv.tool("lune"), reason="lune is not installed")
def test_merged_units_pass_the_checks_and_failures_are_attributed(tmp_path):
    units = _split_units(tmp_path)
    ok = ra.assemble(units, tmp_path / "b1")
    assert rv.run_unit_tests(tmp_path / "b1")["failed"] == 0
    # break a rule in the unit that owns it: the spec failure points back at that unit's spec
    f = units / "arena_rules" / "src/shared/Logic/Damage.luau"
    f.write_text(f.read_text().replace("local left = hp - (amount or Config.BOLT_DAMAGE)", "local left = hp + (amount or Config.BOLT_DAMAGE)"))
    bad = ra.assemble(units, tmp_path / "b2")
    t = rv.run_unit_tests(tmp_path / "b2")
    verdict = rv.judge({"diagnostics": []}, t)
    verdict["failed_tests"] = [x for x in t["tests"] if not x["ok"]]
    verdict["diagnostics"] = []
    assert verdict["verdict"] == "rbx-test-fail"
    assert ra.owners_of_failures(verdict, bad["provenance"]) == ["arena_rules"]


def test_type_errors_are_attributed_to_the_file_author():
    prov = {"src/server/Drones.luau": "match_server"}
    res = {"diagnostics": [{"file": "src/server/Drones.luau", "line": 3, "kind": "TypeError", "message": "x"},
                           {"file": "src/server/Drones.luau", "line": 9, "kind": "LocalUnused", "message": "y"}]}
    assert ra.owners_of_failures(res, prov) == ["match_server"]
