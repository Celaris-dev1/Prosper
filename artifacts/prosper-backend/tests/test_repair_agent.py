"""Repair agent guardrails: what it may edit, what it records, no keys on disk."""
import json

from conductor import repair_agent as R


def test_generated_files_are_protected():
    for rel in ("integration_pass/integration_pass/systems.ts",
                "integration_pass/integration_pass/main.ts",
                "integration_pass/integration_pass/scenes/GameScene.ts",
                "integration_pass/integration_pass/addons/boss/index.ts",
                "integration_pass/integration_pass/addons/host.ts"):
        assert R._GENERATED.search(rel), rel
    for rel in ("integration_pass/integration_pass/glue.ts",
                "combat_system/systems/combat/EnemyFactory.ts"):
        assert not R._GENERATED.search(rel), rel


def test_snapshot_and_diff_cover_sources_only(tmp_path):
    (tmp_path / "integration_pass/integration_pass").mkdir(parents=True)
    glue = tmp_path / "integration_pass/integration_pass/glue.ts"
    glue.write_text("a\n")
    (tmp_path / "main.js").write_text("bundle")
    (tmp_path / "asset_manifest/assets/downloaded/x").mkdir(parents=True)
    (tmp_path / "asset_manifest/assets/downloaded/x/data.json").write_text("{}")
    before = R._snapshot(tmp_path)
    assert list(before) == ["integration_pass/integration_pass/glue.ts"]
    glue.write_text("b\n")
    changed, diff = R._diff(before, R._snapshot(tmp_path))
    assert changed == ["integration_pass/integration_pass/glue.ts"] and "-a" in diff and "+b" in diff


def test_signature_is_stable_and_skips_404s():
    v = {"verdict": "game-error", "console_errors_detail": [
        "Failed to load resource: the server responded with a status of 404",
        "[game] glue.setup failed TypeError: Cannot read properties of undefined (reading 'add')\n at http://127.0.0.1:33715/main.js:711:31"]}
    assert R._signature(v) == "game-error: [game] glue.setup failed TypeError: Cannot read properties of undefined (reading 'add')"


def test_config_references_key_by_env_only(monkeypatch):
    monkeypatch.setenv("XKIRO_API_KEY", "sk-xt-secret-value")
    monkeypatch.setattr(R, "_xkiro_has_quota", lambda key: True)            # no network in tests
    keys = R._keys()
    assert keys and "sk-xt" not in ",".join(keys)
    cfg = json.dumps(R._opencode_config(R._model(keys)))
    assert "sk-xt" not in cfg and "{env:PROSPER_REPAIR_KEY}" in cfg
    assert '"external_directory": "deny"' in cfg


def test_model_falls_back_to_keyless_free_model(monkeypatch):
    for k in R._DEFAULT_KEY_VARS.split(","):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.delenv("PROSPER_REPAIR_MODEL", raising=False)
    assert R._model(R._keys()) == "opencode/big-pickle"


def test_watchdog_kills_agent_that_hangs_on_quota(tmp_path):
    import time
    t = time.time()
    out, why = R._run_agent(["sh", "-c", "echo 'free-model token quota exceeded'; sleep 300"],
                            tmp_path, dict(__import__("os").environ), 120)
    assert "quota" in why and "free-model token quota" in out and time.time() - t < 30


def test_watchdog_kills_stalled_agent(tmp_path, monkeypatch):
    monkeypatch.setenv("PROSPER_REPAIR_STALL_MINUTES", "0")
    out, why = R._run_agent(["sleep", "300"], tmp_path, dict(__import__("os").environ), 120)
    assert "no progress" in why


def test_watchdog_returns_normally(tmp_path):
    out, why = R._run_agent(["sh", "-c", "echo hi"], tmp_path, dict(__import__("os").environ), 60)
    assert why == "" and "hi" in out


def test_vyce_provider_config_uses_env_key(monkeypatch):
    monkeypatch.delenv("PROSPER_REPAIR_BASE_URL", raising=False)
    cfg = R._opencode_config("vyce/deepseek-v4.1")
    o = cfg["provider"]["vyce"]["options"]
    assert o["baseURL"] == "https://vyceai.com/v1" and o["apiKey"] == "{env:PROSPER_REPAIR_KEY}"


def test_nvidia_provider_keeps_namespaced_model_id(monkeypatch):
    monkeypatch.delenv("PROSPER_REPAIR_BASE_URL", raising=False)
    cfg = R._opencode_config("nvidia/z-ai/glm-5.3")
    p = cfg["provider"]["nvidia"]
    assert p["options"]["baseURL"] == "https://integrate.api.nvidia.com/v1"
    assert list(p["models"]) == ["z-ai/glm-5.3"] and "nvapi" not in json.dumps(cfg)


def test_stack_frames_map_to_unit_sources(tmp_path):
    (tmp_path / "combat/src").mkdir(parents=True)
    (tmp_path / "combat/src/Enemy.ts").write_text("export class Enemy {\n  hit() {\n    this.hp.add(1);\n  }\n}\n")
    (tmp_path / "main.js").write_text("var a;\n// ../../tmp/tmpab12/combat/src/Enemy.ts\nvar Enemy = class {\n  hit() {\n    this.hp.add(1);\n  }\n};\n")
    out = R._map_stack(tmp_path, "TypeError at hit (http://127.0.0.1:1/main.js:5:13)")
    assert "units/combat/src/Enemy.ts:3" in out and "this.hp.add(1)" in out


def test_bash_cannot_read_the_pipeline():
    cfg = R._opencode_config("nvidia/z-ai/glm-5.3")
    bash = cfg["permission"]["bash"]
    assert bash["*"] == "allow" and bash["*prosper-backend/conductor*"] == "deny"
    assert bash["*prosper-backend/scripts*"] == "deny" and bash["*.env*"] == "deny"


def test_past_fixes_are_offered_for_similar_failures(tmp_path, monkeypatch):
    f = tmp_path / "fixes.jsonl"
    f.write_text(json.dumps({"family": "side_view", "signature": "game-error: glue.setup failed TypeError reading add",
                             "files": ["integration_pass/integration_pass/glue.ts"], "diff": "-a\n+b"}) + "\n"
                 + json.dumps({"family": "racing", "signature": "no-boot: unrelated", "files": ["x.ts"]}) + "\n")
    monkeypatch.setattr(R, "_FIXES", f)
    hint = R._past_fixes("side_view", "game-error: glue.setup failed TypeError reading sprite")
    assert "glue.ts" in hint and "x.ts" not in hint


def test_fallback_excludes_current_model(monkeypatch):
    monkeypatch.setenv("PROSPER_REPAIR_FALLBACK_MODELS", "opencode/big-pickle,nvidia/z-ai/glm-5.3")
    assert R._fallbacks("nvidia/z-ai/glm-5.3") == ["opencode/big-pickle"]


def test_repaired_glue_must_meet_the_glue_contract(tmp_path):
    g = tmp_path / "integration_pass/integration_pass/glue.ts"
    g.parent.mkdir(parents=True)
    g.write_text("export function tick(ctx, t, d) {}\n")
    assert "setup" in R._glue_contract_defect(tmp_path)
    g.write_text("export async function setup(ctx) {}\nexport function tick(ctx, t, d) {}\n")
    assert R._glue_contract_defect(tmp_path) == ""


def test_emit_never_raises_without_a_service():
    R._emit(None, "p", "repair.round", {"round": 1})


def test_check_script_uses_the_running_interpreter(tmp_path):
    import sys
    from conductor import repair_agent as ra
    ra._write_check(tmp_path, "phaser", "grid_puzzle")
    body = (tmp_path / "check").read_text()
    assert sys.executable in body and "/venv/bin/python" not in body


def test_a_spent_xkiro_quota_sends_jules_to_the_keyless_model(monkeypatch):
    import types
    from conductor import repair_agent as ra
    monkeypatch.delenv("PROSPER_REPAIR_MODEL", raising=False)
    monkeypatch.setenv("XKIRO_API_KEY", "k")
    monkeypatch.setattr(ra, "_QUOTA_PROBE", {"at": 0.0, "ok": True})
    import httpx
    monkeypatch.setattr(httpx, "post", lambda *a, **k: types.SimpleNamespace(status_code=429))
    assert ra._model(["XKIRO_API_KEY"]) == "opencode/big-pickle"
    monkeypatch.setattr(ra, "_QUOTA_PROBE", {"at": 0.0, "ok": True})
    monkeypatch.setattr(httpx, "post", lambda *a, **k: types.SimpleNamespace(status_code=200))
    assert ra._model(["XKIRO_API_KEY"]) == "xkiro/qwen/qwen3.8-max:free"
