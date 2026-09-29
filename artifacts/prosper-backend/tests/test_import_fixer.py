"""Mechanical within-unit import repairs."""
from conductor.import_fixer import fix_unit_imports


def _w(root, rel, text):
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text)


def test_exports_a_declared_but_unexported_class(tmp_path):
    _w(tmp_path, "sys/EnemyBase.ts", "class EnemyBase {}\n")
    _w(tmp_path, "sys/Spitter.ts", "import { EnemyBase } from './EnemyBase';\nclass S extends EnemyBase {}\n")
    assert fix_unit_imports(tmp_path)
    assert "export class EnemyBase" in (tmp_path / "sys/EnemyBase.ts").read_text()


def test_adds_named_export_beside_default(tmp_path):
    _w(tmp_path, "sys/EnemyBase.ts", "export default class EnemyBase {}\n")
    _w(tmp_path, "sys/Runner.ts", "import { EnemyBase } from './EnemyBase';\n")
    fix_unit_imports(tmp_path)
    assert "export { EnemyBase };" in (tmp_path / "sys/EnemyBase.ts").read_text()


def test_moves_import_to_the_only_file_exporting_it(tmp_path):
    _w(tmp_path, "sys/steering.ts", "export function flee() {}\n")
    _w(tmp_path, "sys/math/seek.ts", "export function seek() {}\n")
    _w(tmp_path, "sys/Runner.ts", "import { flee, seek } from './steering';\n")
    fix_unit_imports(tmp_path)
    src = (tmp_path / "sys/Runner.ts").read_text()
    assert "import { flee } from './steering';" in src and "import { seek } from './math/seek';" in src


def test_leaves_unknown_names_and_correct_imports_alone(tmp_path):
    _w(tmp_path, "a.ts", "export const A = 1;\n")
    _w(tmp_path, "b.ts", "import { A, Missing } from './a';\n")
    assert fix_unit_imports(tmp_path) == []
    assert (tmp_path / "b.ts").read_text() == "import { A, Missing } from './a';\n"


def test_async_exports_count_and_are_never_rerouted(tmp_path):
    _w(tmp_path, "boss/selftest.ts", "export async function runSelfTest() {}\n")
    _w(tmp_path, "shots/selftest.ts", "export function runSelfTest() {}\n")
    _w(tmp_path, "boss/index.ts", "import { runSelfTest } from './selftest';\n")
    assert fix_unit_imports(tmp_path) == []
    assert (tmp_path / "boss/index.ts").read_text() == "import { runSelfTest } from './selftest';\n"
