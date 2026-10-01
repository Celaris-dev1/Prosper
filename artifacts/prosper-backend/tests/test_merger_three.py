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
