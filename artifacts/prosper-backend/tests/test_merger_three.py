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
