"""The Prosper-2B exporter: secret scrubbing, error-line pick, and an end-to-end run on a tiny fake workspace."""
import json
import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import export_training_set as ex  # noqa: E402


def test_scrubber_removes_known_values_and_token_shapes():
    s = ex.Scrubber(["supersecretvalue123"])
    out = s("key=supersecretvalue123 nvapi-" + "a" * 30 + " mstrl_" + "b" * 30 + " ok")
    assert "supersecret" not in out and "nvapi-" not in out and "mstrl_" not in out and out.endswith("ok")
    assert s.count == 3


def test_first_error_skips_stack_frames_and_unwraps_json_lists():
    assert ex.first_error('["TypeError: x is not a function\\n    at foo (http://127.0.0.1:1/main.js:1:1)"]') == "TypeError: x is not a function"
    assert ex.first_error("    at foo (http://127.0.0.1:1/main.js:1:1)\nPAGEERROR boom") == "PAGEERROR boom"


def _workspace(tmp: Path) -> Path:
    (tmp / "conductor").mkdir(parents=True)
    c = sqlite3.connect(tmp / "conductor" / "state.db")
    c.executescript("""
      create table projects(id, title, spec_json, genre, platform, multiplayer, design_spec_json, balance_report_json,
                            economy_report_json, frontend_plan_json, created_at);
      create table units(project_id, unit_id, body_json, state, patch_rounds, verify_result_json, vision_score, updated_at);
      create table events(id integer primary key, project_id, unit_id, kind, payload, created_at);
    """)
    c.execute("insert into projects values('p1','Demo','{\"one_liner\":\"a demo\"}','runner','phaser',0,'','','','','2026-01-01')")
    c.execute("insert into units values('p1','player','{\"id\":\"player\",\"summary\":\"moves\"}','approved',1,'',0.5,'')")
    c.execute("insert into events(project_id,kind,payload,created_at) values('p1','browser.play','{\"verdict\":\"game-error\",\"detail\":\"PAGEERROR boom\"}','t')")
    c.execute("insert into events(project_id,kind,payload,created_at) values('p1','browser.play','{\"verdict\":\"playable\",\"detail\":\"ok\"}','t')")
    c.commit()
    c.close()
    u = tmp / "projects" / "p1" / "units" / "player"
    u.mkdir(parents=True)
    (u / "Player.ts").write_text("export class Player { token = 'nvapi-" + "z" * 30 + "' }\n")
    (tmp / "projects" / "p1" / "repairs.jsonl").write_text(json.dumps(
        {"round": 1, "model": "m", "failure_before": "PAGEERROR boom", "verdict_after": "playable", "files_changed": ["Player.ts"],
         "diff": "--- a/Player.ts\n+++ b/Player.ts\n"}) + "\n")
    return tmp


def test_end_to_end_on_a_tiny_workspace(tmp_path):
    ws = _workspace(tmp_path / "ws")
    out = tmp_path / "out"
    backend = tmp_path / "backend"
    backend.mkdir()
    assert ex.main(["--workspace", str(ws), "--out", str(out), "--backend", str(backend), "--json"]) == 0
    recs = [json.loads(line) for line in (out / "prosper-2b.jsonl").read_text().splitlines()]
    assert {r["meta"]["type"] for r in recs} == {"unit_build", "gate_failure", "repair", "build_outcome"}
    assert "nvapi-" not in (out / "prosper-2b.jsonl").read_text()
    assert json.loads((out / "manifest.json").read_text())["redactions"] >= 1
    assert len(json.loads((out / "prosper-2b.json").read_text())) == len(recs)
    repair = next(r for r in recs if r["meta"]["type"] == "repair")
    assert repair["meta"]["outcome"] == "fixed"


def test_seed_pack_and_git_sources(tmp_path):
    backend = tmp_path / "backend"
    pack = backend / "data" / "skills" / "templates" / "demo__pack"
    (pack / "game_system").mkdir(parents=True)
    (pack / "pack.json").write_text(json.dumps({"id": "demo.pack", "name": "Demo", "engine": "phaser", "summary": "s"}))
    (pack / "game_system" / "Game.ts").write_text("export const x = 1;\n")
    recs = list(ex.seed_pack_records(backend))
    assert len(recs) == 1 and recs[0]["meta"]["source"] == "seed_pack" and "Game.ts" in recs[0]["messages"][2]["content"]
    assert list(ex.git_fix_records(tmp_path / "not-a-repo")) == []
