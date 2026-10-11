"""The release builder's packaging rules: no runtime leftovers, no source, no private keys; the string rewrite keeps behaviour."""
import ast
import sys
import zipfile
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import build_release as br  # noqa: E402


def tree(root: Path):
    (root / "core").mkdir(parents=True)
    (root / "core" / "a.cpython-312-x86_64-linux-gnu.so").write_bytes(b"\x7fELF")
    (root / "RELEASE").write_text("x")
    return root


def test_zip_leaves_out_runtime_files(tmp_path):
    t = tree(tmp_path / "prosper")
    (t / "prosper.log").write_text("log"); (t / "data").mkdir(); (t / "data" / "m.db").write_bytes(b"db")
    (t / "core" / "__pycache__").mkdir(); (t / "core" / "__pycache__" / "x.pyc").write_bytes(b"c")
    z = br.zip_release(tmp_path, t, "0.0.1")
    names = zipfile.ZipFile(z).namelist()
    assert "prosper/RELEASE" in names and "prosper/core/a.cpython-312-x86_64-linux-gnu.so" in names
    assert not [n for n in names if n.endswith((".log", ".db", ".pyc"))]
    assert (tmp_path / (z.name + ".sha256")).read_text().split()[0]


def test_verify_refuses_leftovers_source_and_private_keys(tmp_path):
    t = tree(tmp_path / "prosper")
    br.verify(t, compiled=True)
    (t / "prosper.log").write_text("x")
    with pytest.raises(SystemExit, match="leftovers"):
        br.verify(t, compiled=True)
    (t / "prosper.log").unlink()
    (t / "core" / "leak.py").write_text("x = 1")
    with pytest.raises(SystemExit, match="source left"):
        br.verify(t, compiled=True)
    br.verify(t, compiled=True, uncompiled=["core/leak.py"])        # allowed only when the build listed it
    (t / "core" / "leak.py").unlink()
    (t / "core" / "k.txt").write_text("-----BEGIN PRIVATE KEY-----")
    with pytest.raises(SystemExit, match="private key"):
        br.verify(t, compiled=True)


def run_rewritten(src: str, tmp_path: Path):
    """Rewrite with the build's pass, then run both versions; _pz is supplied the same way the release supplies it."""
    key = b"k" * 32
    p = tmp_path / "m.py"
    p.write_text(src)
    br.rewrite_file(p, key)
    br.write_pz(tmp_path, key)
    before, after = {}, {}
    exec(compile(src, "orig", "exec"), before)
    sys.path.insert(0, str(tmp_path))
    try:
        exec(compile(p.read_text(), "rewritten", "exec"), after)
    finally:
        sys.path.remove(str(tmp_path)); sys.modules.pop("_pz", None)
    return before, after


def test_string_rewrite_keeps_behaviour(tmp_path):
    long = "x" * 120
    src = f'''
"""docstring that must disappear"""
def f(a, n=None):
    """another"""
    tmpl = "{long} {{literal}}"
    s = f"{{a!r:>8}} {{n or 'none'}} {long} {{a + 1:03d}}"
    return tmpl, s, list((n or {{}}).items())
RESULT = f(7), f(7, {{"k": 1}})
'''
    before, after = run_rewritten(src, tmp_path)
    assert before["RESULT"] == after["RESULT"]
    assert after["f"].__doc__ is None and after.get("__doc__") is None
    assert long not in (tmp_path / "m.py").read_text(), "long strings must not remain in the rewritten source"
    ast.parse((tmp_path / "m.py").read_text())


def test_pydantic_models_with_methods_are_detected(tmp_path):
    a = tmp_path / "a.py"; a.write_text("from pydantic import BaseModel\nclass M(BaseModel):\n    x: int\n    def f(self): return 1\n")
    b = tmp_path / "b.py"; b.write_text("from pydantic import BaseModel\nclass M(BaseModel):\n    x: int\n")
    assert br.has_pydantic_methods(a) and not br.has_pydantic_methods(b)


def test_launcher_points_server_data_at_home(tmp_path, monkeypatch):
    import importlib.util
    from pathlib import Path
    spec = importlib.util.spec_from_file_location("launcher_t", Path(__file__).resolve().parents[1] / "scripts" / "prosper_launcher.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    monkeypatch.delenv("PROSPER_WORKSPACE_DIR", raising=False)
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("USERPROFILE", str(tmp_path))
    env = mod.server_env(8000)
    assert env["PROSPER_WORKSPACE_DIR"].startswith(str(tmp_path))
    assert Path(env["PROSPER_WORKSPACE_DIR"]).is_dir()
    monkeypatch.setenv("PROSPER_WORKSPACE_DIR", str(tmp_path / "mine"))
    assert mod.server_env(8000)["PROSPER_WORKSPACE_DIR"] == str(tmp_path / "mine")
