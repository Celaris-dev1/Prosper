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


def _unit(tmp, unit, folder, files):
    d = tmp / unit / "src" / folder
    d.mkdir(parents=True)
    for name, body in files.items():
        (d / name).write_text(body)


def test_wrong_relative_paths_are_repaired_and_missing_indexes_get_a_barrel(tmp_path):
    from conductor import ts_check
    _unit(tmp_path, "enemy_waves", "enemy_waves", {"wave_manager.ts": "export class WaveManager {}\n"})
    _unit(tmp_path, "player_controller", "player_controller", {"physics.ts": "export function stepPhysics() {}\n",
                                                            "input.ts": "export class InputManager {}\n"})
    _unit(tmp_path, "integration_pass", "integration", {"main.ts": (
        "import { WaveManager } from '../enemy_waves/wave_manager.js';\n"
        "import { stepPhysics, InputManager } from '../player_controller/index.js';\n")})
    log = ts_check.repair_relative_imports(tmp_path)
    assert any("generated barrel" in l for l in log) and any("wave_manager" in l for l in log)
    assert ts_check.cross_unit_imports(tmp_path) == {}
    main = (tmp_path / "integration_pass/src/integration/main.ts").read_text()
    assert "../../../enemy_waves/src/enemy_waves/wave_manager.js" in main


def test_imported_names_that_a_unit_does_not_export_are_reported_with_the_real_ones(tmp_path):
    from conductor import ts_check
    _unit(tmp_path, "player_controller", "player_controller", {"input.ts": "export class InputManager {}\nexport const DEFAULT = 1;\n"})
    _unit(tmp_path, "integration_pass", "integration", {"main.ts": (
        "import { PlayerController } from '../../../player_controller/src/player_controller/input.js';\n")})
    out = ts_check.cross_unit_imports(tmp_path)
    msg = out["integration_pass"][0]
    assert "imports PlayerController" in msg and "InputManager" in msg and "DEFAULT" in msg


def test_integration_unit_that_imports_no_gameplay_unit_is_reported(tmp_path):
    from conductor import ts_check
    _unit(tmp_path, "player_controller", "player_controller", {"physics.ts": "export function stepPhysics() {}\n"})
    _unit(tmp_path, "enemy_waves", "enemy_waves", {"wave_manager.ts": "export class WaveManager {}\n"})
    _unit(tmp_path, "integration_pass", "integration", {
        "event_bus.ts": "export const bus = {};\n",
        "main.ts": "import { stepPhysics } from '../../../player_controller/src/player_controller/physics.js';\nstepPhysics();\n"})
    out = ts_check.unwired_units(tmp_path)
    assert set(out) == {"enemy_waves"} and "WaveManager" in out["enemy_waves"]


def test_l1_accepts_the_integration_units_sibling_imports(tmp_path):
    from types import SimpleNamespace
    from conductor.verify_l1 import _js_import_integrity_check
    (tmp_path / "arena_world/src/arena_world").mkdir(parents=True)
    (tmp_path / "arena_world/src/arena_world/index.ts").write_text("export class ArenaWorld {}\n")
    (tmp_path / "player_controller/src/player_controller").mkdir(parents=True)
    (tmp_path / "player_controller/src/player_controller/physics.ts").write_text("export function stepPhysics() {}\n")
    ip = tmp_path / "integration_pass"
    (ip / "src/integration").mkdir(parents=True)
    (ip / "src/integration/main.ts").write_text(
        "import { ArenaWorld } from '../arena_world/index.js';\n"
        "import { stepPhysics } from '../player_controller/index.js';\n"
        "import { missing } from './nope.js';\n")
    r = _js_import_integrity_check(SimpleNamespace(id="integration_pass"), ip)
    assert "nope.js" in r.stdout_excerpt                       # its own missing file is still a defect
    assert "arena_world" not in r.stdout_excerpt and "player_controller" not in r.stdout_excerpt


def test_a_guessed_layout_that_names_the_unit_is_resolved_by_unit_and_file_name(tmp_path):
    from conductor import ts_check
    _unit(tmp_path, "arena_world", "arena_world", {"index.ts": "export class ArenaWorld {}\n"})
    _unit(tmp_path, "player_controller", "player_controller", {"physics.ts": "export function stepPhysics() {}\n",
                                                            "input.ts": "export class InputManager {}\n"})
    _unit(tmp_path, "integration_pass", "integration", {"main.ts": (
        "import { ArenaWorld } from '../../arena_world/src/index.js';\n"
        "import { stepPhysics } from '../../player_controller/src/physics.js';\n"
        "import { InputManager } from '../../player_controller/src/index.js';\n")})
    ts_check.repair_relative_imports(tmp_path)
    assert ts_check.cross_unit_imports(tmp_path) == {}
    main = (tmp_path / "integration_pass/src/integration/main.ts").read_text()
    assert "arena_world/src/arena_world/index.js" in main and "player_controller/src/player_controller/physics.js" in main


def test_l1_import_check_ignores_test_files(tmp_path):
    from types import SimpleNamespace
    from conductor.verify_l1 import _js_import_integrity_check
    u = tmp_path / "integration_pass"
    (u / "src/integration").mkdir(parents=True)
    (u / "tests").mkdir()
    (u / "src/integration/bootstrap.ts").write_text("export function start() {}\n")
    (u / "tests/bootstrap.test.ts").write_text("import { boot } from '../src/integration/bootstrap.js';\n")
    r = _js_import_integrity_check(SimpleNamespace(id="integration_pass"), u)
    assert r.exit_code == 0, r.stdout_excerpt


def test_a_guess_that_names_a_folder_inside_the_unit_is_resolved(tmp_path):
    from conductor import ts_check
    _unit(tmp_path, "effects_system", "effects", {"particles.ts": "export class ParticleSystem {}\\n",
                                                  "glow.ts": "export class GlowPipeline {}\\n"})
    _unit(tmp_path, "integration_pass", "integration", {"main.ts": (
        "import { ParticleSystem } from '../../effects/src/index.js';\\n")})
    ts_check.repair_relative_imports(tmp_path)
    assert ts_check.cross_unit_imports(tmp_path) == {}
    assert "effects_system/src/effects/index.js" in (tmp_path / "integration_pass/src/integration/main.ts").read_text()


def test_import_lines_are_physical_and_name_real_exports(tmp_path):
    from conductor import ts_check
    _unit(tmp_path, "effects_system", "effects", {"index.ts": "export * from './glow.ts';\\n", "glow.ts": "export class GlowPipeline {}\\n"})
    _unit(tmp_path, "integration_pass", "integration", {"main.ts": "export const x = 1;\\n"})
    lines = ts_check.import_lines(tmp_path)
    assert lines == ["import { GlowPipeline } from '../../../effects_system/src/effects/index';"]


def test_names_imported_from_the_wrong_file_move_to_the_file_that_exports_them(tmp_path):
    from conductor import ts_check
    _unit(tmp_path, "combat_system", "combat", {"index.ts": "export class CombatSystem {}\\n",
                                                "constants.ts": "export const BOLT_SPEED = 1;\\nexport function applyDamage() {}\\n"})
    _unit(tmp_path, "integration_pass", "integration", {"main.ts": (
        "import { CombatSystem, BOLT_SPEED, applyDamage } from '../../../combat_system/src/combat/index.js';\\n")})
    log = ts_check.repair_named_imports(tmp_path)
    body = (tmp_path / "integration_pass/src/integration/main.ts").read_text()
    assert len(log) == 1
    assert "import { CombatSystem } from '../../../combat_system/src/combat/index.js';" in body
    assert "import { BOLT_SPEED, applyDamage } from '../../../combat_system/src/combat/constants.js';" in body
    assert ts_check.cross_unit_imports(tmp_path) == {}


def test_a_made_up_package_import_is_reported_not_silently_stubbed(tmp_path):
    from conductor import ts_check
    _unit(tmp_path, "combat_system", "combat", {"constants.ts": (
        "import * as THREE from 'three';\n"
        "import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';\n"
        "import { combatDesign } from 'design-subagent';\n")})
    found = ts_check.cross_unit_imports(tmp_path)
    assert list(found) == ["combat_system"]
    assert len(found["combat_system"]) == 1 and "design-subagent" in found["combat_system"][0]


def test_interface_imports_become_type_imports_so_the_bundle_does_not_fail(tmp_path):
    from conductor import ts_check
    _unit(tmp_path, "player_controller", "player", {
        "physics.ts": "export interface PhysicsState { x: number }\nexport function stepPhysics(s: PhysicsState) { return s; }\n",
        "index.ts": "export * from './physics.ts';\n"})
    _unit(tmp_path, "integration_pass", "integration", {"main.ts": (
        "import { PhysicsState, stepPhysics } from '../../../player_controller/src/player/index.js';\n"
        "const s: PhysicsState = { x: 1 };\nstepPhysics(s);\n")})
    log = ts_check.mark_type_imports(tmp_path)
    body = (tmp_path / "integration_pass/src/integration/main.ts").read_text()
    assert len(log) == 1
    assert "{ type PhysicsState, stepPhysics }" in body


def test_summary_shows_errors_from_every_unit_not_only_the_noisiest():
    from conductor import ts_check
    issues = [{"unit": "arena_world", "file": f"arena_world/a.ts", "line": n, "code": "TS2339", "message": "x"} for n in range(1, 20)]
    issues.append({"unit": "integration_pass", "file": "integration_pass/main.ts", "line": 213, "code": "TS2588",
                   "message": "Cannot assign to 'drones' because it is a constant."})
    text = ts_check.summarize(issues)
    assert "integration_pass/main.ts:213" in text
    assert text.count("arena_world/a.ts") == 6


def test_test_files_are_not_part_of_the_import_contract(tmp_path):
    from conductor import ts_check
    _unit(tmp_path, "integration_pass", "integration", {
        "main.ts": "export const x = 1;\n",
        "bootstrap.test.ts": "import './bootstrap';\nimport { nope } from './missing';\n"})
    assert ts_check.cross_unit_imports(tmp_path) == {}


def test_api_surface_lists_constructor_and_public_methods(tmp_path):
    from conductor import ts_check
    _unit(tmp_path, "ui_hud", "ui_hud", {"hud.ts": (
        "export class UiHud {\n  constructor(root: HTMLElement,\n    bus: EventBus) {}\n"
        "  showMenu(title: string): void {}\n  private _tick() {}\n}\n"
        "export function makeBus(name: string) { return name; }\n")})
    _unit(tmp_path, "integration_pass", "integration", {"main.ts": "export const x = 1;\n"})
    out = ts_check.api_surface(tmp_path)
    assert any(l.startswith("[ui_hud] UiHud: constructor(root: HTMLElement, bus: EventBus); showMenu(title: string)") for l in out)
    assert "[ui_hud] function makeBus(name: string)" in out
    assert not any("_tick" in l for l in out)


def test_type_errors_in_test_files_are_not_reported(tmp_path, monkeypatch):
    from conductor import ts_check
    import subprocess, types
    _unit(tmp_path, "integration_pass", "integration", {"main.ts": "export const x = 1;\n"})
    out = ("integration_pass/src/integration/__tests__/bootstrap.test.ts(8,3): error TS2304: Cannot find name 'jest'.\n"
           "integration_pass/src/integration/main.ts(2,1): error TS2339: Property 'hide' does not exist on type 'Hud'.\n")
    monkeypatch.setattr(ts_check.shutil, "which", lambda n: "/usr/bin/tsc")
    monkeypatch.setattr(ts_check.subprocess, "run", lambda *a, **k: types.SimpleNamespace(stdout=out))
    issues = ts_check.check(tmp_path)
    assert [i["file"] for i in issues] == ["integration_pass/src/integration/main.ts"]


def test_every_unit_gets_a_share_of_the_surface_and_public_fields_are_listed(tmp_path):
    from conductor import ts_check
    big = "".join(f"export function helper{n}(a: number, b: number, c: number, d: number) {{ return a; }}\n" for n in range(120))
    _unit(tmp_path, "arena_world", "arena", {"index.ts": "export * from './big.ts';\n", "big.ts": big})
    _unit(tmp_path, "ui_hud", "ui_hud", {"index.ts": (
        "export class UiHud {\n  readonly menu: MenuScreen;\n  readonly hud: CombatHud;\n  destroy(): void {}\n}\n")})
    _unit(tmp_path, "integration_pass", "integration", {"main.ts": "export const x = 1;\n"})
    out = ts_check.api_surface(tmp_path)
    ui = [l for l in out if l.startswith("[ui_hud]")]
    assert ui and "fields menu: MenuScreen, hud: CombatHud" in ui[0]


def test_a_sibling_module_imported_but_never_written_is_found(tmp_path):
    from conductor import ts_check
    _unit(tmp_path, "scene_renderer", "scene_renderer", {"index.ts": (
        "import { applyBloom, BloomOptions } from './postprocess';\nexport const x = 1;\n")})
    out = ts_check.missing_sibling_modules(tmp_path)
    assert len(out) == 1
    assert out[0]["target"] == "scene_renderer/src/scene_renderer/postprocess.ts"
    assert out[0]["importers"] == {"scene_renderer/src/scene_renderer/index.ts": ["BloomOptions", "applyBloom"]}


def test_a_sibling_that_exists_or_belongs_to_another_unit_is_not_reported(tmp_path):
    from conductor import ts_check
    _unit(tmp_path, "scene_renderer", "scene_renderer", {
        "index.ts": "import { a } from './camera';\nimport { b } from '../../../other/src/other/x';\n", "camera.ts": "export const a = 1;\n"})
    assert ts_check.missing_sibling_modules(tmp_path) == []


def test_type_errors_carry_the_offending_source_line(tmp_path, monkeypatch):
    from conductor import ts_check
    import types
    _unit(tmp_path, "integration_pass", "integration", {"main.ts": "const a = 1;\nconst d = new Spawner(scene, cfg);\n"})
    out = "integration_pass/src/integration/main.ts(2,11): error TS2554: Expected 6 arguments, but got 2.\n"
    monkeypatch.setattr(ts_check.shutil, "which", lambda n: "/usr/bin/tsc")
    monkeypatch.setattr(ts_check.subprocess, "run", lambda *a, **k: types.SimpleNamespace(stdout=out))
    issues = ts_check.check(tmp_path)
    assert issues[0]["src"] == "const d = new Spawner(scene, cfg);"
    assert "| const d = new Spawner(scene, cfg);" in ts_check.summarize(issues)


def test_window_global_properties_are_not_reported(tmp_path, monkeypatch):
    from conductor import ts_check
    import types
    _unit(tmp_path, "integration_pass", "integration", {"main.ts": "window.__prosperState = {};\nhud.nope();\n"})
    out = ("integration_pass/src/integration/main.ts(1,8): error TS2339: Property '__prosperState' does not exist on type 'Window & typeof globalThis'.\n"
           "integration_pass/src/integration/main.ts(2,5): error TS2339: Property 'nope' does not exist on type 'Hud'.\n")
    monkeypatch.setattr(ts_check.shutil, "which", lambda n: "/usr/bin/tsc")
    monkeypatch.setattr(ts_check.subprocess, "run", lambda *a, **k: types.SimpleNamespace(stdout=out))
    assert [i["line"] for i in ts_check.check(tmp_path)] == [2]


def test_void_references_to_type_names_are_removed(tmp_path):
    """`void LapTimingEvent;` silences an unused import but throws ReferenceError at load when the name is a type (racing 227fdaa9)."""
    from conductor import ts_check as t
    (tmp_path / "lap" / "systems").mkdir(parents=True)
    (tmp_path / "lap" / "systems" / "index.ts").write_text("export type LapTimingEvent = { kind: string };\nexport interface TrackConfig { n: number }\nexport class Timer {}\nexport const LIMIT = 3;\n")
    (tmp_path / "integ" / "src").mkdir(parents=True)
    main = tmp_path / "integ" / "src" / "main.ts"
    main.write_text("import { type LapTimingEvent, Timer, LIMIT } from '../../lap/systems/index';\nimport type { Local } from './x';\n"
                    "export function boot() { return new Timer(); }\n"
                    "void LapTimingEvent;\nvoid TrackConfig;\nvoid Timer;\nvoid LIMIT;\nvoid Local;\n")
    out = t.strip_void_type_refs(tmp_path)
    left = main.read_text()
    assert "void LapTimingEvent" not in left and "void TrackConfig" not in left and "void Local" not in left     # types: removed
    assert "void Timer;" in left and "void LIMIT;" in left                                                    # real values stay
    assert out and "LapTimingEvent" in out[0] and "export function boot" in left
    assert t.strip_void_type_refs(tmp_path) == []                                                             # idempotent


def test_surface_lists_a_class_behind_an_exported_instance_and_a_trailing_export_list(tmp_path):
    """core_engine exported `registry = new StateRegistry()`; the class was invisible, so the integration unit invented `registry.platforms`."""
    from conductor import ts_check
    _unit(tmp_path, "core_engine", "engine", {"state.ts": (
        "class StateRegistry {\n  readonly scene: Scene;\n  setState(next: string): void {}\n}\n"
        "export const registry = new StateRegistry();\n"
        "class Menus {\n  show(): void {}\n}\nexport { Menus };\n"
        "class Hidden {\n  secret(): void {}\n}\n")})
    _unit(tmp_path, "integration_pass", "integration", {"main.ts": "export const x = 1;\n"})
    out = "\n".join(ts_check.api_surface(tmp_path))
    assert "StateRegistry (the type of the exported `registry`)" in out and "setState(next: string): void" in out
    assert "Menus:" in out and "show(): void" in out
    assert "Hidden" not in out
    err = ["main.ts:9 TS2339 Property 'platforms' does not exist on type 'StateRegistry'.   | registry.platforms"]
    got = ts_check.surface_for_errors(tmp_path, err)
    assert len(got) == 1 and "setState" in got[0]
    assert ts_check.surface_for_errors(tmp_path, ["no type named here"]) == []


def test_a_syntax_error_in_the_integration_unit_is_reported(tmp_path, monkeypatch):
    """Platformer 3D: `{ Hud as any }` in an object literal made esbuild refuse the file, the merger fell back to a library bundle, and the gate
    said no-boot with nothing in the console. Parse errors must reach the patcher like any other compiler error."""
    import subprocess
    import types
    from conductor import ts_check
    _unit(tmp_path, "integration_pass", "integration", {"main.ts": "const x = { a, Hud as any, b };\n"})
    out = "integration_pass/main.ts(1,19): error TS1005: ',' expected.\n"
    monkeypatch.setattr(ts_check.shutil, "which", lambda n: "/usr/bin/tsc")
    monkeypatch.setattr(ts_check.subprocess, "run", lambda *a, **k: types.SimpleNamespace(stdout=out))
    issues = ts_check.check(tmp_path)
    assert [(i["unit"], i["code"], i["line"]) for i in issues] == [("integration_pass", "TS1005", 1)]


def test_constants_surface_lists_flat_maps_and_matches_readonly_errors(tmp_path):
    from conductor import ts_check as t
    u = tmp_path / "core_config" / "src" / "core"
    u.mkdir(parents=True)
    (u / "eventBus.ts").write_text(
        "export const EVENTS = Object.freeze({\n  KEY_COLLECTED: 'key:collected',\n  GAME_OVER: 'game:over',\n} as const);\n"
        "export const NESTED = {\n  a: { x: 1 },\n  b: 2,\n};\n")
    (tmp_path / "integration_pass" / "src").mkdir(parents=True)
    (tmp_path / "integration_pass" / "src" / "main.ts").write_text("export const IGNORED = { A: 1, B: 2 };\n")
    out = t.constants_surface(tmp_path)
    assert len(out) == 1 and "EVENTS" in out[0] and "KEY_COLLECTED='key:collected'" in out[0] and "GAME_OVER" in out[0]
    err = ["integration_pass/src/main.ts:3 TS2339 Property 'gameVictory' does not exist on type "
           "'Readonly<{ readonly KEY_COLLECTED: \"key:collected\"; readonly GAME_OVER: \"game:over\" }>'"]
    assert any("EVENTS" in l for l in t.surface_for_errors(tmp_path, err))


def test_missing_boot_detects_an_integration_unit_that_never_starts(tmp_path):
    from conductor import ts_check as t
    src = tmp_path / "integration_pass" / "src" / "integration"
    src.mkdir(parents=True)
    f = src / "main.ts"
    f.write_text("export function runSmokeTest() { return bootstrapIt(); }\nfunction bootstrapIt() { function start() {} return start; }\n")
    assert t.missing_boot(tmp_path).startswith("NO_BOOT")
    f.write_text("export function startGame() { return 1; }\nstartGame();\n")
    assert t.missing_boot(tmp_path) == ""
    assert t.missing_boot(tmp_path / "nowhere") == ""
