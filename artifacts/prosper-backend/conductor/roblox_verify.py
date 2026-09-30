"""Roblox verification, layers 1 and 2 (no Roblox account and no Studio needed).

  layer 1  static   luau-lsp analyze with a Rojo-style sourcemap and the Roblox API types (type errors and
                    Luau lints), StyLua (formatting is applied, not failed), Selene when its std is present
  layer 2  logic    the project's tests/*.spec.luau, run in Lune against an emulated Rojo instance tree

Layer 3 (Open Cloud Luau Execution) and layer 4 (Studio multiplayer) need credentials and a device; until they
run, a build passing here is reported as logic-verified, never as playable.

    python -m conductor.roblox_verify <dir with default.project.json>
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Optional

BACKEND = Path(__file__).resolve().parent.parent
TOOLS = Path(os.environ.get("PROSPER_ROBLOX_TOOLS") or "/home/user/tools/roblox")
HARNESS = BACKEND / "core" / "roblox_templates" / "lune_harness.luau"
TYPES_CACHE = TOOLS / "types"

_SERVICES = {"ReplicatedStorage", "ServerScriptService", "ServerStorage", "StarterPlayer", "StarterPlayerScripts",
             "StarterCharacterScripts", "StarterGui", "StarterPack", "Workspace", "Lighting", "ReplicatedFirst",
             "SoundService", "Teams", "TextChatService"}
_LUAU_EXT = (".luau", ".lua")


def tool(name: str) -> Optional[str]:
    p = TOOLS / "bin" / name
    if p.is_file() and os.access(p, os.X_OK):
        return str(p)
    return shutil.which(name)


# ── sourcemap (what `rojo sourcemap` would write) ─────────────────────────────

def _script_kind(fname: str) -> Optional[tuple]:
    """(instance name, class) for a script file name, or None when it is not a script."""
    for ext in _LUAU_EXT:
        if fname.endswith(ext):
            stem = fname[: -len(ext)]
            for suffix, cls in ((".server", "Script"), (".client", "LocalScript")):
                if stem.endswith(suffix):
                    return stem[: -len(suffix)], cls
            return stem, "ModuleScript"
    return None


def _dir_node(root: Path, path: Path, name: str) -> Dict[str, Any]:
    rel = lambda p: p.relative_to(root).as_posix()
    node: Dict[str, Any] = {"name": name, "className": "Folder", "filePaths": [], "children": []}
    for ext in _LUAU_EXT:
        for base, cls in (("init", "ModuleScript"), ("init.server", "Script"), ("init.client", "LocalScript")):
            f = path / (base + ext)
            if f.is_file():
                node["className"] = cls
                node["filePaths"] = [rel(f)]
    for child in sorted(path.iterdir()):
        if child.name.startswith(("init.", ".")):
            continue
        if child.is_dir():
            node["children"].append(_dir_node(root, child, child.name))
        else:
            k = _script_kind(child.name)
            if k:
                node["children"].append({"name": k[0], "className": k[1], "filePaths": [rel(child)], "children": []})
    return node


def _tree_node(root: Path, name: str, spec: Dict[str, Any]) -> Dict[str, Any]:
    if "$path" in spec:
        target = root / spec["$path"]
        node = _dir_node(root, target, name) if target.is_dir() else {"name": name, "className": "Folder", "filePaths": [], "children": []}
    else:
        node = {"name": name, "className": spec.get("$className") or ("Folder" if name not in _SERVICES else name), "filePaths": [], "children": []}
    if "$className" in spec and "$path" not in spec:
        node["className"] = spec["$className"]
    for k, v in spec.items():
        if not k.startswith("$") and isinstance(v, dict):
            node["children"].append(_tree_node(root, k, v))
    return node


def make_sourcemap(project_dir: Path) -> Dict[str, Any]:
    project_dir = Path(project_dir)
    proj = json.loads((project_dir / "default.project.json").read_text(encoding="utf-8"))
    tree = proj.get("tree") or {}
    out = _tree_node(project_dir, proj.get("name", "game"), {k: v for k, v in tree.items() if k != "$className"})
    out["className"] = tree.get("$className", "DataModel")
    return out


# ── layer 1 ───────────────────────────────────────────────────────────────────

# luau-lsp prints `<abs path> [game/ServerScriptService/X](91,12): TypeError: ...` (a DataModel path in
# brackets, and `(line,col)` with a comma); luau-analyze prints `file(91:12-20): TypeError: ...`.
_DIAG_RE = re.compile(r"^(?P<file>.+?)(?: \[[^\]]*\])?\((?P<line>\d+)(?:[:,](?P<col>\d+))?(?:-\d+(?:[:,]\d+)?)?\): (?P<kind>\w+): (?P<msg>.*)$")


def parse_diagnostics(text: str) -> List[Dict[str, Any]]:
    """luau-lsp / luau-analyze output -> [{file, line, kind, message}]. Kinds: TypeError, SyntaxError, *Warning."""
    out: List[Dict[str, Any]] = []
    for raw in (text or "").splitlines():
        m = _DIAG_RE.match(raw.strip())
        if m:
            out.append({"file": m["file"], "line": int(m["line"]), "kind": m["kind"], "message": m["msg"].strip()})
        elif out and raw.startswith(("caused by:", "  ")) and raw.strip():
            out[-1]["message"] += " " + raw.strip()        # the type checker's explanation lines
    return out


def roblox_types() -> Optional[Path]:
    """The Roblox API definitions luau-lsp needs. Fetched once and cached; None when offline."""
    f = TYPES_CACHE / "globalTypes.d.luau"
    if f.is_file() and f.stat().st_size > 10_000:
        return f
    return None


def static_check(project_dir: Path, scope: str = "src") -> Dict[str, Any]:
    project_dir = Path(project_dir)
    res: Dict[str, Any] = {"diagnostics": [], "formatted": [], "lint": [], "missing": []}
    lsp, stylua = tool("luau-lsp"), tool("stylua")
    if stylua:
        cfg = project_dir / "stylua.toml"
        if not cfg.is_file():
            cfg.write_text('column_width = 120\nindent_type = "Tabs"\nquote_style = "AutoPreferDouble"\n', encoding="utf-8")
        before = {p: p.read_text(encoding="utf-8") for p in (project_dir / scope).rglob("*") if p.suffix in _LUAU_EXT}
        subprocess.run([stylua, "--config-path", str(cfg), scope], cwd=project_dir, capture_output=True, text=True, timeout=120)
        res["formatted"] = sorted(p.relative_to(project_dir).as_posix() for p, t in before.items() if p.read_text(encoding="utf-8") != t)
    else:
        res["missing"].append("stylua")
    types = roblox_types()
    if not lsp:
        res["missing"].append("luau-lsp")
    elif not types:
        res["missing"].append("roblox types (globalTypes.d.luau)")
    else:
        smap = Path(tempfile.mkdtemp(prefix="rbx_sm_")) / "sourcemap.json"
        smap.write_text(json.dumps(make_sourcemap(project_dir)), encoding="utf-8")
        r = subprocess.run([lsp, "analyze", "--sourcemap", str(smap), "--definitions", str(types), scope],
                           cwd=project_dir, capture_output=True, text=True, timeout=300)
        res["diagnostics"] = parse_diagnostics(r.stdout + "\n" + r.stderr)
        for d in res["diagnostics"]:
            try:
                d["file"] = Path(d["file"]).resolve().relative_to(project_dir.resolve()).as_posix()
            except ValueError:
                pass
        res["raw"] = (r.stdout + r.stderr)[-2000:]
    return res


# ── layer 2 ───────────────────────────────────────────────────────────────────

def parse_test_output(text: str) -> Optional[Dict[str, Any]]:
    """The harness prints one `ROBLOX_TESTS {json}` line: {passed, failed, tests:[{name, ok, error}]}."""
    for line in reversed((text or "").splitlines()):
        if line.startswith("ROBLOX_TESTS "):
            try:
                return json.loads(line[len("ROBLOX_TESTS "):])
            except ValueError:
                return None
    return None


def run_unit_tests(project_dir: Path) -> Dict[str, Any]:
    project_dir = Path(project_dir)
    lune = tool("lune")
    if not lune:
        return {"ran": False, "reason": "lune is not installed"}
    specs = sorted((project_dir / "tests").glob("*.spec.luau")) if (project_dir / "tests").is_dir() else []
    if not specs:
        return {"ran": True, "no_tests": True, "passed": 0, "failed": 0, "tests": []}
    work = Path(tempfile.mkdtemp(prefix="rbx_lune_"))
    shutil.copyfile(HARNESS, work / "harness.luau")
    r = subprocess.run([lune, "run", str(work / "harness.luau"), "--", str(project_dir)], capture_output=True, text=True,
                       timeout=180)
    parsed = parse_test_output(r.stdout)
    if parsed is None:
        return {"ran": False, "reason": "the test harness printed no result", "raw": (r.stdout + r.stderr)[-1500:]}
    parsed["ran"] = True
    return parsed


# ── verdict ───────────────────────────────────────────────────────────────────

def judge(static: Dict[str, Any], tests: Dict[str, Any]) -> Dict[str, Any]:
    """Pure. Verdicts: rbx-type-error, rbx-test-fail, rbx-no-tests, rbx-logic-ok, rbx-not-run."""
    errs = [d for d in static.get("diagnostics", []) if d["kind"] in ("TypeError", "SyntaxError")]
    if errs:
        first = "\n".join(f"{d['file']}:{d['line']}: {d['message']}" for d in errs[:12])
        return {"verdict": "rbx-type-error", "detail": f"{len(errs)} type or syntax error(s):\n{first}"}
    if not tests.get("ran"):
        return {"verdict": "rbx-not-run", "detail": tests.get("reason", "the unit tests did not run")}
    if tests.get("no_tests"):
        return {"verdict": "rbx-no-tests",
                "detail": "no tests/*.spec.luau: game rules must live in pure modules under src/shared/Logic with specs"}
    bad = [t for t in tests.get("tests", []) if not t.get("ok")]
    if bad:
        first = "\n".join(f"{t['name']}: {t.get('error', 'failed')}" for t in bad[:10])
        return {"verdict": "rbx-test-fail", "detail": f"{len(bad)} of {tests.get('passed', 0) + len(bad)} spec(s) failed:\n{first}"}
    missing = static.get("missing") or []
    note = f" (layer 1 incomplete: missing {', '.join(missing)})" if missing else ""
    return {"verdict": "rbx-logic-ok",
            "detail": f"types clean, {tests.get('passed', 0)} spec(s) pass{note}. Not verified: the real engine "
                      "(layer 3) and multiplayer behaviour (layer 4)"}


def attribute(diagnostics: List[Dict[str, Any]], known_units: List[str]) -> Optional[str]:
    """Which unit owns the first error: the unit id that appears in the file path (src/<kind>/<unit>/...)."""
    for d in diagnostics:
        for part in Path(d["file"]).parts:
            if part in known_units:
                return part
    return None


def check(project_dir: Path) -> Dict[str, Any]:
    static = static_check(project_dir)
    tests = run_unit_tests(project_dir)
    out = judge(static, tests)
    out.update({"static": {k: static.get(k) for k in ("formatted", "missing")},
                "diagnostics": static.get("diagnostics", [])[:30], "tests": {k: tests.get(k) for k in ("passed", "failed")},
                "failed_tests": [t for t in tests.get("tests", []) if not t.get("ok")][:20]})
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description="Roblox verification layers 1 and 2.")
    ap.add_argument("project")
    a = ap.parse_args()
    v = check(Path(a.project).resolve())
    print(f"ROBLOX_VERDICT: {v['verdict']}")
    print(v["detail"])
    return 0 if v["verdict"] == "rbx-logic-ok" else 1


if __name__ == "__main__":
    sys.exit(main())
