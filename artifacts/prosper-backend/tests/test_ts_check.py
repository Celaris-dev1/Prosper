import shutil
import pytest
from conductor import ts_check as T

pytestmark = pytest.mark.skipif(not shutil.which("tsc"), reason="tsc not installed")


def _units(tmp_path, files):
    for rel, text in files.items():
        p = tmp_path / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)
    return tmp_path


def test_flags_missing_method_and_names_the_owner(tmp_path):
    u = _units(tmp_path, {
        "player/input.ts": "export class InputManager { sampleMove(y: number) { return { x: 0 }; } }\n",
        "player/mech.ts": "import { InputManager } from './input';\nexport class Mech {\n"
                          "  constructor(private input: InputManager) {}\n"
                          "  tick() { return this.input.intent(); }\n}\n",
    })
    out = T.check(u)
    assert len(out) == 1
    assert out[0]["unit"] == "player" and "intent" in out[0]["message"]
    assert T.owner(out, {"player"}) == "player"


def test_ignores_undeclared_this_fields_and_clean_code(tmp_path):
    u = _units(tmp_path, {"hud/hud.ts": "export class Hud {\n  constructor() { this.score = 0; this.el = 1; }\n"
                                       "  add() { this.score += 1; }\n}\n"})
    assert T.check(u) == []


def test_flags_type_only_import_used_as_value(tmp_path):
    u = _units(tmp_path, {"a/fx.ts": "export class DeathFx {}\n",
                          "b/use.ts": "import type { DeathFx } from '../a/fx';\nexport const x = new DeathFx();\n"})
    out = T.check(u)
    assert any(i["code"] == "TS1361" and i["unit"] == "b" for i in out)


def test_cross_unit_imports_flag_missing_sibling_files_with_real_names(tmp_path):
    from conductor import ts_check
    (tmp_path / "enemy_waves/src/enemy_waves").mkdir(parents=True)
    (tmp_path / "enemy_waves/src/enemy_waves/wave_manager.ts").write_text("export class WaveManager {}\nexport function spawn() {}\n")
    (tmp_path / "integration_pass/src/integration").mkdir(parents=True)
    (tmp_path / "integration_pass/src/integration/bootstrap.ts").write_text(
        "import { WaveManager } from '../enemy_waves/wave_manager.js';\n"      # fine: overlay resolves it
        "import { EnemyWaves } from '../enemy_waves/EnemyWaves.js';\n"          # missing file
        "import { x } from './local.js';\n")                                     # missing, own unit
    out = ts_check.cross_unit_imports(tmp_path)
    msgs = out["integration_pass"]
    assert any("EnemyWaves.js" in m and "wave_manager.ts exports WaveManager, spawn" in m for m in msgs)
    assert not any("wave_manager.js" in m for m in msgs)


def test_integration_unit_that_imports_no_gameplay_unit_is_reported(tmp_path):
    from conductor import ts_check
    (tmp_path / "player_controller/src/player_controller").mkdir(parents=True)
    (tmp_path / "player_controller/src/player_controller/physics.ts").write_text("export function stepPhysics() {}\n")
    (tmp_path / "enemy_waves/src/enemy_waves").mkdir(parents=True)
    (tmp_path / "enemy_waves/src/enemy_waves/wave_manager.ts").write_text("export class WaveManager {}\n")
    (tmp_path / "integration_pass/src/integration").mkdir(parents=True)
    (tmp_path / "integration_pass/src/integration/event_bus.ts").write_text("export const bus = {};\n")
    (tmp_path / "integration_pass/src/integration/main.ts").write_text(
        "import { stepPhysics } from '../player_controller/physics.js';\nstepPhysics();\n")
    out = ts_check.unwired_units(tmp_path)
    assert set(out) == {"enemy_waves"} and "WaveManager" in out["enemy_waves"]
