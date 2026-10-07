from pathlib import Path

from conductor.ts_check import cross_unit_imports


def _write(root: Path, rel: str, text: str) -> None:
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")


def test_test_files_are_not_bundled_so_their_imports_are_ignored(tmp_path):
    _write(tmp_path, "integration_pass/main.ts", "import * as THREE from 'three';\nexport const x = THREE;\n")
    _write(tmp_path, "integration_pass/integration/test_integration.ts", "import { expect } from 'chai';\nexpect(1);\n")
    assert cross_unit_imports(tmp_path) == {}


def test_real_files_still_fail_on_unknown_packages(tmp_path):
    _write(tmp_path, "integration_pass/main.ts", "import { expect } from 'chai';\nexpect(1);\n")
    found = cross_unit_imports(tmp_path)
    assert "integration_pass" in found and "chai" in found["integration_pass"][0]


def test_addon_classes_used_on_core_namespace_are_flagged(tmp_path):
    _write(tmp_path, "ui/main.ts", "import * as THREE from 'three';\n// THREE.FontLoader is not in core\nconst l = new THREE.FontLoader();\n")
    found = cross_unit_imports(tmp_path)
    assert "ui" in found and "THREE.FontLoader" in found["ui"][0]


def test_addon_import_form_is_fine(tmp_path):
    _write(tmp_path, "ui/main.ts", "import * as THREE from 'three';\nimport { FontLoader } from 'three/addons/loaders/FontLoader.js';\nnew FontLoader(); new THREE.Mesh();\n")
    assert cross_unit_imports(tmp_path) == {}
