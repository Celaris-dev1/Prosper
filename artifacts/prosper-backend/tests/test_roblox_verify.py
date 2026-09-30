import json
import shutil
from pathlib import Path

import pytest

from conductor import roblox_verify as rv

SEED = Path(__file__).resolve().parent.parent / "conductor" / "skill_seeds" / "roblox__arena_3d__small" / "units"
needs_lune = pytest.mark.skipif(not rv.tool("lune"), reason="lune is not installed")


def test_sourcemap_mirrors_the_rojo_tree():
    sm = rv.make_sourcemap(SEED)
    assert sm["className"] == "DataModel"
    svc = {c["name"]: c for c in sm["children"]}
    shared = {c["name"]: c for c in svc["ReplicatedStorage"]["children"][0]["children"]}
    assert shared["Config"]["className"] == "ModuleScript" and shared["Config"]["filePaths"] == ["src/shared/Config.luau"]
    assert shared["Logic"]["className"] == "Folder"
    server = svc["ServerScriptService"]["children"][0]
    assert server["className"] == "Script" and {c["name"] for c in server["children"]} == {"Arena", "Drones"}
    client = svc["StarterPlayer"]["children"][0]["children"][0]
    assert client["className"] == "LocalScript"


def test_parse_diagnostics():
    text = ("src/server/Drones.luau(12:5-20): TypeError: Type 'number' could not be converted into 'string'\n"
            "src/shared/Config.luau(3): LocalUnused: Variable 'x' is never used\nnoise\n")
    d = rv.parse_diagnostics(text)
    assert d[0] == {"file": "src/server/Drones.luau", "line": 12, "kind": "TypeError",
                    "message": "Type 'number' could not be converted into 'string'"}
    assert d[1]["kind"] == "LocalUnused" and len(d) == 2


def test_judge_ladder():
    ok_tests = {"ran": True, "passed": 4, "failed": 0, "tests": [{"name": "a", "ok": True}]}
    assert rv.judge({"diagnostics": []}, ok_tests)["verdict"] == "rbx-logic-ok"
    err = {"diagnostics": [{"file": "src/a.luau", "line": 1, "kind": "TypeError", "message": "bad"}]}
    assert rv.judge(err, ok_tests)["verdict"] == "rbx-type-error"
    warn_only = {"diagnostics": [{"file": "src/a.luau", "line": 1, "kind": "LocalUnused", "message": "x"}]}
    assert rv.judge(warn_only, ok_tests)["verdict"] == "rbx-logic-ok"
    assert rv.judge({"diagnostics": []}, {"ran": False, "reason": "no lune"})["verdict"] == "rbx-not-run"
    assert rv.judge({"diagnostics": []}, {"ran": True, "no_tests": True})["verdict"] == "rbx-no-tests"
    bad = {"ran": True, "passed": 1, "failed": 1, "tests": [{"name": "x", "ok": False, "error": "boom"}]}
    v = rv.judge({"diagnostics": []}, bad)
    assert v["verdict"] == "rbx-test-fail" and "boom" in v["detail"]
    assert "not verified" in rv.judge({"diagnostics": []}, ok_tests)["detail"].lower()    # never claims playable


def test_attribute_finds_the_owning_unit():
    d = [{"file": "src/server/combat_system/Hit.luau", "line": 3, "kind": "TypeError", "message": "m"}]
    assert rv.attribute(d, ["combat_system", "hud"]) == "combat_system"
    assert rv.attribute(d, ["hud"]) is None


def test_parse_test_output():
    line = "ROBLOX_TESTS " + json.dumps({"passed": 2, "failed": 0, "tests": []})
    assert rv.parse_test_output("noise\n" + line + "\n")["passed"] == 2
    assert rv.parse_test_output("nothing here") is None


@needs_lune
def test_the_seed_passes_its_own_specs():
    t = rv.run_unit_tests(SEED)
    assert t["ran"] and t["failed"] == 0 and t["passed"] >= 15, t


@needs_lune
def test_a_broken_rule_is_caught(tmp_path):
    proj = tmp_path / "p"
    shutil.copytree(SEED, proj)
    f = proj / "src/shared/Logic/Damage.luau"
    f.write_text(f.read_text().replace("local left = hp - (amount or Config.BOLT_DAMAGE)", "local left = hp + (amount or Config.BOLT_DAMAGE)"))
    t = rv.run_unit_tests(proj)
    assert t["ran"] and t["failed"] >= 1
    assert rv.judge({"diagnostics": []}, t)["verdict"] == "rbx-test-fail"


@needs_lune
def test_engine_access_in_a_pure_module_is_reported_by_name(tmp_path):
    proj = tmp_path / "p"
    shutil.copytree(SEED, proj)
    f = proj / "src/shared/Logic/Damage.luau"
    f.write_text(f.read_text().replace("local Damage = {}", 'local Damage = {}\nlocal _ = game:GetService("Players")'))
    t = rv.run_unit_tests(proj)
    assert t["failed"] >= 1 and any("touched the engine" in (x.get("error") or "") for x in t["tests"]), t


def test_parse_the_real_luau_lsp_line_format():
    text = ("/abs/p/src/server/init.server.luau [game/ServerScriptService/Server](91,12): TypeError: Expected this to be "
            "'Player', but got 'Instance?'\ncaused by:\n  Not all union options are compatible.\n"
            "[INFO] Loading definitions file: @roblox\n")
    d = rv.parse_diagnostics(text)
    assert len(d) == 1 and d[0]["line"] == 91 and d[0]["kind"] == "TypeError"
    assert d[0]["file"].endswith("src/server/init.server.luau")
    assert "union options" in d[0]["message"]              # the explanation lines stay with the diagnostic


needs_lsp = pytest.mark.skipif(not rv.tool("luau-lsp") or not rv.roblox_types(), reason="luau-lsp or the Roblox types are missing")


@needs_lsp
def test_the_seed_type_checks_clean():
    r = rv.static_check(SEED)
    assert not r["missing"] and r["diagnostics"] == [], r


@needs_lsp
def test_a_type_error_is_caught_and_attributed(tmp_path):
    proj = tmp_path / "p"
    shutil.copytree(SEED, proj)
    f = proj / "src/shared/Logic/Damage.luau"
    f.write_text(f.read_text().replace("local left = hp - (amount or Config.BOLT_DAMAGE)", 'local left: number = "not a number"'))
    r = rv.static_check(proj)
    errs = [d for d in r["diagnostics"] if d["kind"] == "TypeError"]
    assert errs and errs[0]["file"] == "src/shared/Logic/Damage.luau", r["diagnostics"]
    assert rv.judge(r, {"ran": True, "passed": 1, "failed": 0, "tests": []})["verdict"] == "rbx-type-error"


@needs_lsp
@needs_lune
def test_the_whole_check_passes_on_the_seed():
    v = rv.check(SEED)
    assert v["verdict"] == "rbx-logic-ok", v
