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
