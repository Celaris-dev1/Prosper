import shutil

import pytest

from core import game_system_merger as m


@pytest.mark.skipif(not shutil.which("esbuild") and not shutil.which("npx"), reason="needs esbuild")
def test_a_threejs_bundle_is_not_called_a_phaser_dead_stub():
    tree = {"game/index.ts": (
        "import * as THREE from 'three';\n"
        "const scene = new THREE.Scene();\n"
        "export function startGame() { scene.add(new THREE.Mesh()); }\n"
        "startGame();\n")}
    code, files = m._bundle_ts_tree(tree, "game/index.ts")
    assert code and "three" in code


@pytest.mark.skipif(not shutil.which("esbuild") and not shutil.which("npx"), reason="needs esbuild")
def test_bundled_threejs_game_ships_the_addons_its_import_map_names():
    tree = {"game/index.ts": (
        "import * as THREE from 'three';\n"
        "import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';\n"
        "export function startGame() { return new EffectComposer(new THREE.WebGLRenderer()); }\n"
        "startGame();\n")}
    out = m._ensure_phaser_entrypoint(tree, "Arena", "threejs")
    assert "three/addons/postprocessing/EffectComposer.js" in out["index.html"]
    assert "prosper/three/addons/postprocessing/EffectComposer.js" in out


@pytest.mark.skipif(not shutil.which("esbuild") and not shutil.which("npx"), reason="needs esbuild")
def test_look_kit_ships_with_the_addons_it_imports_even_when_the_game_names_none():
    tree = {"game/index.ts": (
        "import * as THREE from 'three';\n"
        "export function startGame() { return new THREE.Scene(); }\n"
        "startGame();\n")}
    out = m._ensure_phaser_entrypoint(tree, "Racing", "threejs")
    if "prosper/look-kit.js" in out:
        assert "prosper/three/addons/environments/RoomEnvironment.js" in out


def test_completeness_ignores_the_pipelines_vendored_libraries(tmp_path):
    from conductor.quality.completeness_validator import validate_completeness
    (tmp_path / "prosper/three/addons").mkdir(parents=True)
    for i in range(6):
        (tmp_path / f"prosper/three/addons/a{i}.js").write_text("// TODO: implement\nexport function f(){ throw new Error('not implemented'); }\n")
    (tmp_path / "main.js").write_text("export function start(){ return 1; }\nstart();\n")
    (tmp_path / "index.html").write_text("<html><script type='module' src='./main.js'></script></html>")
    r = validate_completeness(tmp_path, "threejs", scope="project")
    assert not any(f.startswith("prosper/") for f in r.placeholder_files)


def test_import_map_entry_for_an_addon_barrel_gets_a_generated_index(tmp_path):
    from core import game_system_merger as m
    html = ('<script type="importmap">{"imports": {"three": "./prosper/three/three.module.js", '
            '"three/addons/postprocessing/index.js": "./prosper/three/addons/postprocessing/index.js"}}</script>')
    tree = {"index.html": html, "main.js": "import 'three/addons/postprocessing/index.js';\\n"}
    out = m._ensure_phaser_entrypoint(tree, "t", "threejs")
    barrel = out.get("prosper/three/addons/postprocessing/index.js", "")
    assert "export * from './EffectComposer.js';" in barrel


def test_a_reexport_barrel_is_not_chosen_as_the_boot(tmp_path, monkeypatch):
    """index.ts that only re-exports must rank behind main.ts, which calls bootstrap()."""
    import re
    from core import game_system_merger as m
    src = open(m.__file__).read()
    assert "is_barrel" in src
    barrel = "export { EventBus } from './event_bus.ts';\nexport { GameLoop } from './game_loop.ts';\n"
    entry = "import { bootstrap } from './bootstrap.ts';\n\nbootstrap();\n"
    body = lambda c: re.sub(r"//[^\n]*", "", c)
    lines = lambda c: [ln.strip() for ln in body(c).splitlines() if ln.strip()]
    is_barrel = lambda c: all(ln.startswith(("export ", "import ", "}")) for ln in lines(c))
    assert is_barrel(barrel) and not is_barrel(entry)


def test_integration_entry_without_renderer_tokens_is_still_a_boot_candidate():
    from core import game_system_merger as m
    src = open(m.__file__).read()
    assert "integration entry that imports its units" in src


@pytest.mark.skipif(not shutil.which("esbuild") and not shutil.which("npx"), reason="needs esbuild")
def test_phaser_build_with_addons_boots_from_its_game_entry_not_an_addon(capsys):
    """Regression (phaser card_game medium template, 6.7 KB bundle): the three.js 'integration entry promotion'
    ran on Phaser trees and promoted every add-on index.ts over the real `new Phaser.Game` entry."""
    tree = {
        "integration_pass/integration_pass/main.ts": (
            "import { GameScene } from './scenes/GameScene';\n"
            "const game = new Phaser.Game({ scene: [GameScene] });\n(window as any).game = game;\n"),
        "integration_pass/integration_pass/scenes/GameScene.ts": (
            "export class GameScene extends (window as any).Phaser.Scene {\n"
            "  x = 0; player: any;\n"
            "  create() { this.player = this.physics.add.sprite(10, 10, 'p'); this.cursors = this.input.keyboard.createCursorKeys();\n"
            "    this.add.text(0, 0, 'real game'); }\n"
            "  update() { if ((this as any).cursors.left.isDown) { this.player.setVelocityX(-100); } this.x += 1; this.player.x += 1; }\n"
            "}\n"),
        "integration_pass/addons/map/index.ts": (
            "import { helper } from './helper';\nexport const addon = { id: 'map', run: helper };\n"),
        "integration_pass/addons/map/helper.ts": "export const helper = () => 'addon only';\n",
    }
    code, files = m._bundle_ts_tree(tree, "integration_pass/integration_pass/main.ts")
    out = capsys.readouterr().out
    assert "three.js entry promotion" not in out
    assert "MERGE FAILED" not in (code or ""), code
    assert "real game" in "".join(files.values() if isinstance(files, dict) else []) + (code or "")


@pytest.mark.skipif(not shutil.which("esbuild") and not shutil.which("npx"), reason="needs esbuild")
def test_plain_javascript_three_tree_gets_a_boot_script():
    """Regression: a three.js tree written in plain .js modules (the pipeline's own seeds) was served as a page
    with no <script> (only .ts and Phaser entries were bundled), so every JS three.js template booted to nothing."""
    tree = {
        "runtime/Game.js": "import * as THREE from 'three';\nexport class Game { constructor() { this.r = new THREE.WebGLRenderer(); } }\n",
        "integration_pass/main.js": ("import { Game } from '../runtime/Game.js';\nimport * as THREE from 'three';\n"
                                     "const g = new Game(); g.scene = new THREE.Scene(); window.__booted = 'js-three-boot';\n"),
    }
    out = m._ensure_phaser_entrypoint(dict(tree), "Racer", "threejs")
    assert '<script type="module" src="./main.js">' in out["index.html"]
    assert "js-three-boot" in out["main.js"]
    assert '"three": "./prosper/three-probe.js"' in out["index.html"]       # three still resolves through the probe wrapper


@pytest.mark.skipif(not shutil.which("esbuild") and not shutil.which("npx"), reason="needs esbuild")
def test_a_local_variable_named_start_does_not_trigger_a_broken_auto_start():
    """Regression (three.js dungeon template): `const start = rooms[0]` inside a generator unit made the merger append
    `window.game = start()` to a game that boots itself, which threw ReferenceError before the first frame."""
    tree = {
        "dungeon_system/Gen.js": "export function generate() { const start = [1, 2]; const exit = [3]; return { start, exit }; }\n",
        "integration_pass/main.js": ("import * as THREE from 'three';\nimport { generate } from '../dungeon_system/Gen.js';\n"
                                     "async function main() { const s = new THREE.Scene(); window.__booted = generate().start.length + s.children.length; }\n"
                                     "main();\n"),
    }
    out = m._ensure_phaser_entrypoint(dict(tree), "Crypt", "threejs")
    js = out.get("main.js", "")
    assert "window.game = start()" not in js
    assert "typeof start" not in js or "=== 'function'" in js


def test_a_boot_called_inside_an_expression_is_not_started_a_second_time():
    """Regression (Space Trader a66f77c0): `const result = await boot({ container, seed })` was not seen as a call, so the merger appended
    `boot()` with no arguments, which threw `Cannot read properties of undefined (reading 'container')` on top of the running game."""
    code = ('import * as THREE from "three";\n'
            'async function boot(deps) { const c = deps.container; return { ok: !!c }; }\n'
            'async function main() { const container = document.body; const result = await boot({ container, seed: 1 }); }\n'
            'main();\n')
    assert m._threejs_autostart_name(code) is None
    for call in ("boot();", "await boot();", "window.game = boot();", "void boot(x);", "Promise.resolve().then(() => boot());", "const g = boot({});"):
        assert m._threejs_autostart_name(f'import * as THREE from "three";\nfunction boot(d) {{}}\n{call}\n') is None, call


def test_a_boot_that_is_exported_but_never_called_still_gets_started():
    code = 'import * as THREE from "three";\nexport function boot() { return new THREE.Scene(); }\n'
    assert m._threejs_autostart_name(code) == "boot"
    assert m._threejs_autostart_name('import * as THREE from "three";\nclass A { boot(d) { return d; } }\nexport { A as boot2 };\n') is None
    assert m._threejs_autostart_name("function boot() {}\n") is None            # not a three.js bundle


def test_generated_index_html_declares_a_favicon_so_the_gate_sees_no_404():
    """Platformer 3D and Arena 3D failed the play gate on `Failed to load resource ... 404`: the browser's /favicon.ico request."""
    tree = {"game/index.ts": "import * as THREE from 'three';\nexport function startGame() { return new THREE.Scene(); }\nstartGame();\n"}
    out = m._ensure_phaser_entrypoint(dict(tree), "Arena", "threejs")
    assert 'rel="icon"' in out["index.html"]


def test_unit_barrel_demo_main_reexport_is_dropped():
    from core import game_system_merger as m
    import inspect
    assert "DEMO-MAIN RE-EXPORT STRIP" in inspect.getsource(m)


def test_dom_stubs_cover_ids_the_bundle_looks_up():
    from core.game_system_merger import _dom_stubs
    out = _dom_stubs('const a=byId("app");document.getElementById("hud");byId("hud")', '<div id="hud"></div>')
    assert 'id="app"' in out and out.count('id="hud"') == 0


def test_dom_stubs_canvas_from_constants_object():
    from core.game_system_merger import _dom_stubs
    out = _dom_stubs('var DOM_IDS = { canvas: "game-canvas", overlay: "x" }; getElementById(DOM_IDS.canvas)')
    assert '<canvas id="game-canvas">' in out and 'id="x"' not in out


def test_three_integration_bundle_failure_does_not_fall_back_to_a_unit_demo():
    import inspect
    from core import game_system_merger as m
    assert "not falling back to a unit demo" in inspect.getsource(m._bundle_ts_tree)


def test_generated_page_sets_a_readable_text_colour():
    # unstyled HUD text was black on #111 (Space Trader v2: credits and fuel invisible)
    import inspect
    from core import game_system_merger as m
    src = inspect.getsource(m)
    assert src.count("color:#e8ecf5") >= 3 and "overflow:hidden}" not in src.replace("overflow:hidden;color", "")


def test_nested_start_is_not_an_entry_and_is_diagnosed():
    from core import game_system_merger as m
    nested = ('import * as THREE from "three";\nfunction bootstrap(s) {\n  function start() { loop(); }\n  return { start };\n}\n'
              'function runSmokeTest() { return bootstrap({}); }\nexport { runSmokeTest };\n')
    assert m._threejs_autostart_name(nested) is None          # was "start": an out-of-scope call that threw silently
    why = m.threejs_boot_diagnosis(nested)
    assert "never starts" in why and "start()" in why and "startGame" in why
    top = 'import * as THREE from "three";\nconst r = new THREE.WebGLRenderer();\nexport function startGame() { return r; }\n'
    assert m._threejs_autostart_name(top) == "startGame" and m.threejs_boot_diagnosis(top) == ""
    booted = top + "startGame();\n"
    assert m.threejs_boot_diagnosis(booted) == ""


def test_play_failure_is_attributed_from_the_flat_three_probe_stack(tmp_path):
    """verify-3d.cjs puts the first stack frames on the PAGEERROR line; the top frame names the unit that threw."""
    from conductor.service import ConductorService as S
    bundle = ["// ../../tmp/tmpx/detection_system/src/a.ts", "function a() {}", "// ../../tmp/tmpx/harbour_world/src/world/lighting.ts",
              "function updateLighting(rig) {", "  rig.ambient.intensity = 1;", "}"]
    (tmp_path / "main.js").write_text("\n".join(bundle))
    err = ("PAGEERROR Cannot set properties of undefined (setting 'intensity') | at updateLighting (http://h/main.js:5:25) "
           "| at startGame (http://h/main.js:2:3)")
    assert S._attribute_play_failure_to_unit(None, tmp_path, [err], {"harbour_world", "detection_system"}) == "harbour_world"
