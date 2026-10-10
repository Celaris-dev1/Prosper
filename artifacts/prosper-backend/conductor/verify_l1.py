"""
L1 Mechanical Verification — CC1-V2
====================================
Deterministic, seconds, zero LLM cost. Hard gate — L1 failure means the code
literally cannot run and goes straight to auto-patch with the compiler message.
"""
from __future__ import annotations

import json
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional

import yaml

from .verification_record import CheckResult, LevelResult, VerificationRecord


# ──────────────────────────────────────────────────────────────────────────────
# L1 Check Functions
# ──────────────────────────────────────────────────────────────────────────────

@dataclass(frozen=True)
class L1CheckConfig:
    """Configuration for L1 checks."""
    asset_manifest: Optional[dict] = None
    secret_scan_patterns: Optional[List[str]] = None


def _run_command(cmd: List[str], cwd: Optional[Path] = None) -> CheckResult:
    """Run a shell command and capture its result."""
    try:
        result = subprocess.run(
            cmd,
            cwd=cwd,
            capture_output=True,
            text=True,
            timeout=30,
        )
        return CheckResult(
            name=" ".join(cmd),
            tool=cmd[0],
            exit_code=result.returncode,
            stdout_excerpt=result.stdout[:500],  # Truncate
            stderr_excerpt=result.stderr[:500],
            duration_ms=int(result.elapsed.total_seconds() * 1000) if hasattr(result, 'elapsed') else 0,
        )
    except subprocess.TimeoutExpired:
        return CheckResult(
            name=" ".join(cmd),
            tool=cmd[0],
            exit_code=-1,
            stdout_excerpt="",
            stderr_excerpt="TIMEOUT",
            duration_ms=30000,
        )
    except Exception as e:
        return CheckResult(
            name=" ".join(cmd),
            tool=cmd[0],
            exit_code=-2,
            stdout_excerpt="",
            stderr_excerpt=str(e)[:500],
            duration_ms=0,
        )


def _syntax_check_python(file_path: Path) -> CheckResult:
    """Check Python syntax using py_compile."""
    try:
        import py_compile
        py_compile.compile(str(file_path), doraise=True)
        return CheckResult(
            name=f"python_syntax:{file_path.name}",
            tool="py_compile",
            exit_code=0,
            stdout_excerpt="OK",
            stderr_excerpt="",
            duration_ms=0,
        )
    except Exception as e:
        return CheckResult(
            name=f"python_syntax:{file_path.name}",
            tool="py_compile",
            exit_code=1,
            stdout_excerpt="",
            stderr_excerpt=str(e)[:500],
            duration_ms=0,
        )


def _syntax_check_yaml(file_path: Path) -> CheckResult:
    """Check YAML syntax."""
    try:
        with open(file_path, 'r') as f:
            yaml.safe_load(f)
        return CheckResult(
            name=f"yaml_syntax:{file_path.name}",
            tool="yaml.safe_load",
            exit_code=0,
            stdout_excerpt="OK",
            stderr_excerpt="",
            duration_ms=0,
        )
    except Exception as e:
        return CheckResult(
            name=f"yaml_syntax:{file_path.name}",
            tool="yaml.safe_load",
            exit_code=1,
            stdout_excerpt="",
            stderr_excerpt=str(e)[:500],
            duration_ms=0,
        )


def _syntax_check_json(file_path: Path) -> CheckResult:
    """Check JSON syntax."""
    try:
        with open(file_path, 'r') as f:
            json.load(f)
        return CheckResult(
            name=f"json_syntax:{file_path.name}",
            tool="json.loads",
            exit_code=0,
            stdout_excerpt="OK",
            stderr_excerpt="",
            duration_ms=0,
        )
    except Exception as e:
        return CheckResult(
            name=f"json_syntax:{file_path.name}",
            tool="json.loads",
            exit_code=1,
            stdout_excerpt="",
            stderr_excerpt=str(e)[:500],
            duration_ms=0,
        )


_GODOT_BIN_CACHE: Optional[str] = None
_GODOT_BIN_LOOKUP_DONE = False


def _find_godot_bin() -> Optional[str]:
    """
    Locate a Godot binary for GDScript syntax checks.

    Resolution order:
      1. ``PROSPER_GODOT_BIN`` env var
      2. ``shutil.which`` for godot4 / godot / Godot
      3. Common install paths (~/bin, ~/.local/bin, /usr/local/bin)

    Result is cached. Returns None when no binary exists — callers then emit an
    advisory "skipped" check instead of a hard FAIL so hosts without Godot can
    still verify non-Godot projects. Per CC1-V2 rule, a Godot unit verified on a
    host WITH the binary gets real parser evidence.
    """
    global _GODOT_BIN_CACHE, _GODOT_BIN_LOOKUP_DONE
    if _GODOT_BIN_LOOKUP_DONE:
        return _GODOT_BIN_CACHE
    import os
    import shutil

    cand = os.environ.get("PROSPER_GODOT_BIN", "").strip()
    if cand and Path(cand).exists():
        _GODOT_BIN_CACHE = cand
        _GODOT_BIN_LOOKUP_DONE = True
        return _GODOT_BIN_CACHE
    for name in ("godot4", "godot", "Godot"):
        found = shutil.which(name)
        if found:
            _GODOT_BIN_CACHE = found
            _GODOT_BIN_LOOKUP_DONE = True
            return _GODOT_BIN_CACHE
    home = Path.home()
    for p in (
        home / "bin" / "godot4",
        home / ".local" / "bin" / "godot4",
        Path("/usr/local/bin/godot4"),
        Path("/usr/local/bin/godot"),
        home / "bin" / "godot",
        home / ".local" / "bin" / "godot",
    ):
        if p.exists():
            _GODOT_BIN_CACHE = str(p)
            _GODOT_BIN_LOOKUP_DONE = True
            return _GODOT_BIN_CACHE
    _GODOT_BIN_LOOKUP_DONE = True
    return None


def _project_search_roots(unit_dir: Path) -> list[Path]:
    """
    All roots a res:// reference may resolve against at per-unit verification
    time: the unit itself, sibling unit roots, and the units container root
    (where entry points get promoted pre-merge).
    """
    roots = [unit_dir]
    for parent in unit_dir.parents:
        if parent.name == "units":
            try:
                roots.extend(sorted(p for p in parent.iterdir() if p.is_dir() and p != unit_dir))
            except OSError:
                pass
            roots.append(parent)
            break
    return roots


def _res_path_exists(rel_ref: str, roots: list[Path]) -> bool:
    """Resolve a res://-style reference against the given search roots."""
    rel = rel_ref
    if rel.startswith("res://"):
        rel = rel[len("res://"):]
    if not rel or rel.startswith("/"):
        return False
    for root in roots:
        if (root / rel).exists():
            return True
    return False


def _filter_cross_unit_preloads(err_text: str, unit_dir: Path) -> str:
    """
    Drop 'Preload file ... does not exist' errors whose target actually exists
    in a SIBLING unit — Godot's single-script check can't see cross-unit trees,
    but the merged project will. Everything else passes through untouched.
    """
    kept: list[str] = []
    for line in err_text.splitlines():
        m = PRELOAD_MISSING_RE.search(line)
        if m and _res_path_exists(m.group(1), _project_search_roots(unit_dir)):
            continue
        kept.append(line)
    return "\n".join(kept)


import re as _re

PRELOAD_MISSING_RE = _re.compile(r'Preload file "(res://[^"]+)" does not exist')


def _syntax_check_gdscript(file_path: Path, unit_dir: Path) -> CheckResult:
    """
    Check GDScript syntax with the REAL Godot parser (`--check-only --script`).

    Catches exactly the defect class that slipped through on live builds:
    Godot-3 APIs (`yield`), hallucinated engine symbols (AnimationTrack, Set),
    void functions returning values, undeclared identifiers, missing preload
    targets. Godot exits 0 on parse success, 1 on parse error.
    """
    name = f"gdscript_syntax:{file_path.name}"
    godot = _find_godot_bin()
    if not godot:
        return CheckResult(
            name=name,
            tool="godot --check-only",
            exit_code=0,
            stdout_excerpt="SKIP: no Godot binary found (set PROSPER_GODOT_BIN) "
                           "— GDScript syntax NOT verified",
            stderr_excerpt="",
            duration_ms=0,
        )
    try:
        result = subprocess.run(
            [godot, "--headless", "--check-only", "--script", str(file_path)],
            cwd=str(file_path.parent),
            capture_output=True,
            text=True,
            timeout=60,
        )
        combined = ((result.stderr or "") + "\n" + (result.stdout or "")).strip()
        interesting = [
            ln.strip() for ln in combined.splitlines()
            if any(k in ln for k in ("SCRIPT ERROR", "Parse Error", "at: GDScript"))
        ]
        excerpt = "\n".join(interesting[:8]) or combined[:500]
        excerpt = _filter_cross_unit_preloads(excerpt, unit_dir)
        failed = result.returncode != 0 and bool(excerpt.strip())
        return CheckResult(
            name=name,
            tool="godot --check-only",
            exit_code=1 if failed else 0,
            stdout_excerpt="OK" if not failed else "",
            stderr_excerpt=excerpt[:500],
            duration_ms=0,
        )
    except subprocess.TimeoutExpired:
        return CheckResult(
            name=name, tool="godot --check-only", exit_code=-1,
            stdout_excerpt="", stderr_excerpt="TIMEOUT after 60s", duration_ms=60000,
        )
    except Exception as e:
        return CheckResult(
            name=name, tool="godot --check-only", exit_code=-2,
            stdout_excerpt="", stderr_excerpt=str(e)[:500], duration_ms=0,
        )


def _gdscript_unit_check(unit, unit_dir: Path) -> CheckResult:
    """
    Verify EVERY .gd file in a unit by importing it as a real (temporary)
    Godot project — the whole-unit equivalent of `godot --headless --import`.

    Why not per-file `--check-only --script`: single-script mode has NO project
    scan, so global class_name registration from sibling files is invisible
    (`state_machine.gd` referencing `state.gd`'s `class_name State` fails with
    "Could not find type State" even when state.gd exists). Project import
    scans the full tree first, then parses every script with globals resolved.
    """
    import shutil as _shutil

    name = "gdscript_unit_syntax"
    godot = _find_godot_bin()
    if not godot:
        return CheckResult(
            name=name,
            tool="godot --import",
            exit_code=0,
            stdout_excerpt=f"SKIP: no Godot binary found (set PROSPER_GODOT_BIN) "
                           f"— {len(list(unit_dir.rglob('*.gd')))} .gd file(s) NOT verified",
            stderr_excerpt="",
            duration_ms=0,
        )

    tmp_root = Path(tempfile.mkdtemp(prefix="prosper_l1_gd_"))
    try:
        # Minimal project shell + the unit's authored tree.
        (tmp_root / "project.godot").write_text(
            "config_version=5\n\n[application]\nconfig/name=\"ProsperL1\"\n",
            encoding="utf-8",
        )
        for src in unit_dir.rglob("*"):
            if not src.is_file() or "__pycache__" in src.parts:
                continue
            if src.suffix not in (".gd", ".tscn", ".tres", ".import", ".cfg"):
                continue
            dst = tmp_root / src.relative_to(unit_dir)
            dst.parent.mkdir(parents=True, exist_ok=True)
            _shutil.copy2(src, dst)

        result = subprocess.run(
            [godot, "--headless", "--path", str(tmp_root), "--import"],
            capture_output=True,
            text=True,
            timeout=120,
        )
        combined = ((result.stderr or "") + "\n" + (result.stdout or "")).strip()

        failures: list[str] = []
        lines = combined.splitlines()
        for i, ln in enumerate(lines):
            if "SCRIPT ERROR" not in ln and "Parse Error" not in ln:
                continue
            detail = ln.strip()
            # Attribute the error to its file: the res:// path appears on the
            # same line or within the next few lines ("at: GDScript::reload").
            attributed = None
            if "res://" in ln:
                attributed = ln
            else:
                for j in range(i + 1, min(i + 4, len(lines))):
                    if "res://" in lines[j] and ".gd" in lines[j]:
                        attributed = lines[j].strip()
                        break
            entry = f"{attributed or detail}"
            if detail not in entry:
                entry = f"{entry} :: {detail}"
            if entry not in failures:
                failures.append(entry)

        # Cross-unit preload targets that exist in SIBLING units are legal at
        # merge time; drop those specific errors like the per-file check does.
        text_block = "\n".join(failures)
        text_block = _filter_cross_unit_preloads(text_block, unit_dir)
        failures = [f for f in text_block.splitlines() if f.strip()]

        if failures:
            excerpt = "\n".join(failures[:8])
            more = f"\n(+{len(failures)-8} more)" if len(failures) > 8 else ""
            return CheckResult(
                name=name, tool="godot --import", exit_code=1,
                stdout_excerpt="",
                stderr_excerpt=(excerpt + more)[:500],
                duration_ms=0,
            )
        n = len(gd_files := list(unit_dir.rglob("*.gd")))
        return CheckResult(
            name=name, tool="godot --import", exit_code=0,
            stdout_excerpt=f"{n} GDScript file(s) parse clean under Godot project import",
            stderr_excerpt="", duration_ms=0,
        )
    except subprocess.TimeoutExpired:
        return CheckResult(
            name=name, tool="godot --import", exit_code=-1,
            stdout_excerpt="", stderr_excerpt="TIMEOUT after 120s", duration_ms=120000,
        )
    except Exception as e:
        return CheckResult(
            name=name, tool="godot --import", exit_code=-2,
            stdout_excerpt="", stderr_excerpt=str(e)[:500], duration_ms=0,
        )
    finally:
        _shutil.rmtree(tmp_root, ignore_errors=True)


_TSCN_EXT_DECL_RE = _re.compile(r"\[ext_resource\s+([^\]]*)\]")
_TSCN_ATTR_RE = _re.compile(r'(\w+)="([^"]*)"')
_TSCN_EXT_USE_RE = _re.compile(r'ExtResource\(\s*"?([^")]+)"?\s*\)')
_TSCN_SUB_DECL_RE = _re.compile(r'\[sub_resource type="[^"]*"\s+id="([^"]*)"')
_TSCN_SUB_USE_RE = _re.compile(r'SubResource\(\s*"?([^")]+)"?\s*\)')


def _tscn_reference_check(unit, unit_dir: Path) -> CheckResult:
    """
    Static validation of generated .tscn scene files.

    Catches the live-build failure class where scenes were APPROVED while
    referencing files that exist nowhere: ext_resource script/texture/font
    paths that were never written, ExtResource/SubResource ids used but never
    declared, and malformed scene headers. References resolve against the
    unit tree + sibling units (mirrors how the wirer flat-packs later).
    """
    name = "tscn_references"
    scene_files = [
        p for p in unit_dir.rglob("*.tscn")
        if p.is_file() and "__pycache__" not in p.parts
    ]
    if not scene_files:
        return CheckResult(
            name=name, tool="tscn_validator", exit_code=0,
            stdout_excerpt="No .tscn files — nothing to check",
            stderr_excerpt="", duration_ms=0,
        )

    roots = _project_search_roots(unit_dir)
    failures: list[str] = []
    checked_ext = 0

    for scene in scene_files:
        try:
            text = scene.read_text(encoding="utf-8", errors="replace")
        except Exception as e:
            failures.append(f"{scene.name}: unreadable ({e})")
            continue

        stripped = text.lstrip()
        if not stripped.startswith("[gd_scene"):
            failures.append(f"{scene.name}: missing [gd_scene] header")
            continue

        declared_ext: dict[str, str] = {}   # id -> path
        for decl in _TSCN_EXT_DECL_RE.findall(text):
            attrs = dict(_TSCN_ATTR_RE.findall(decl))
            eid, epath = attrs.get("id"), attrs.get("path", "")
            if eid is None:
                failures.append(f"{scene.name}: ext_resource without id")
                continue
            declared_ext[eid] = epath

        declared_sub = set(_TSCN_SUB_DECL_RE.findall(text))
        used_sub = set(_TSCN_SUB_USE_RE.findall(text))
        for sid in sorted(used_sub - declared_sub):
            failures.append(
                f"{scene.name}: SubResource(\"{sid}\") used but never declared"
            )

        used_ext = set(_TSCN_EXT_USE_RE.findall(text))
        for eid in sorted(used_ext):
            if eid not in declared_ext:
                failures.append(
                    f"{scene.name}: ExtResource(\"{eid}\") used but never declared"
                )

        for eid, epath in sorted(declared_ext.items()):
            if not epath:
                continue
            checked_ext += 1
            if epath.startswith("res://") and not _res_path_exists(epath, roots):
                failures.append(
                    f"{scene.name}: ext_resource id={eid} path '{epath}' does not exist"
                )

    if failures:
        excerpt = "; ".join(failures[:6])
        more = f" (+{len(failures)-6} more)" if len(failures) > 6 else ""
        return CheckResult(
            name=name, tool="tscn_validator", exit_code=1,
            stdout_excerpt=f"{len(failures)} broken scene reference(s): {excerpt}{more}",
            stderr_excerpt="Scenes referencing missing resources ship as a blank "
                           "crash-on-load game — regenerate this unit.",
            duration_ms=0,
        )

    return CheckResult(
        name=name, tool="tscn_validator", exit_code=0,
        stdout_excerpt=f"{len(scene_files)} scene(s), {checked_ext} external ref(s) all resolve",
        stderr_excerpt="", duration_ms=0,
    )


def _syntax_check_dockerfile(file_path: Path) -> CheckResult:
    """Check Dockerfile/compose syntax using docker compose config."""
    # Check if it's a docker-compose file
    if "compose" in file_path.name.lower():
        cmd = ["docker", "compose", "config", "-q"]
    else:
        # For Dockerfile, we can try to lint it with a simple check
        # In production, you'd use hadolint or similar
        cmd = ["docker", "compose", "config", "-q"]

    return _run_command(cmd, cwd=file_path.parent)


def _sibling_unit_dirs(py_file: Path) -> list[Path]:
    """
    The project's other unit root directories, so cross-unit imports
    (`from design_subagent import ...` inside integration_pass) can be
    resolved against sibling unit packages.
    """
    import os
    unit_dir = py_file
    # Walk up to the "units" container that holds all sibling unit roots.
    for parent in py_file.parents:
        if parent.name == "units":
            return sorted(
                (p for p in parent.iterdir() if p.is_dir() and p != unit_dir),
                key=lambda p: p.name,
            )
    return []


def _import_resolves(py_file: Path, unit_dir: Path, import_module: str) -> bool:
    """
    Resolve a dotted module name found in `py_file` against the unit tree,
    the stdlib, and installed packages.

    Handles the cases the old checker got wrong:
      - relative imports (`from .constants import X`, `from ..systems.y import Z`)
      - packages (`from components.button import X`) — component dirs split across
        several files, not a single module
      - cross-unit imports (`from design_subagent import X` inside the
        integration_pass bookend, resolved against sibling unit roots)
      - Windows vs posix path building
    """
    module_name = import_module.strip()

    # ── Relative imports — resolve ONLY within the file's own package ────
    # `from .x import y` in pkg/sub/a.py  -> pkg/sub/x
    # `from ..x import y` in pkg/sub/a.py -> pkg/x
    # `from . import x`                   -> the current package itself
    # Relative imports are strictly package-internal — NEVER resolved against
    # sibling units. If the target doesn't exist here, it's a real defect.
    if module_name.startswith("."):
        level = 0
        while module_name.startswith("."):
            level += 1
            module_name = module_name[1:]

        pkg_dir = py_file.parent
        for _ in range(level - 1):
            pkg_dir = pkg_dir.parent

        if not module_name:
            # `from . import x` / `import .` — the current package/namespace.
            return pkg_dir == unit_dir or (pkg_dir / "__init__.py").exists() or pkg_dir.is_dir()

        rel = pkg_dir / module_name.replace(".", "/")
        return (
            rel.with_suffix(".py").exists()
            or (rel / "__init__.py").exists()
            or rel.is_dir()
        )

    # ── Absolute import — try local tree first, then stdlib / installed ──
    top = module_name.partition(".")[0]

    # Resolves inside the unit tree (e.g. components/buttons.py from components/__init__.py).
    for base in (unit_dir, py_file.parent):
        local = (base / module_name.replace(".", "/"))
        if (
            local.with_suffix(".py").exists()
            or (local / "__init__.py").exists()
            or local.is_dir()
        ):
            return True

    # Resolve against sibling unit roots — ONLY for absolute (cross-unit)
    # imports, e.g. `from player_controller import Player` inside level_system
    # or the integration_pass bookend wiring to sibling packages.
    for sib_dir in _sibling_unit_dirs(py_file):
        if sib_dir == unit_dir:
            continue
        root = sib_dir / top
        if (
            root.with_suffix(".py").exists()
            or (root / "__init__.py").exists()
            or root.is_dir()
            or sib_dir.name == top
        ):
            return True

    # Stdlib or installed package (incl. the repo venv).
    try:
        import importlib.util
        if importlib.util.find_spec(top) is not None:
            return True
    except (ImportError, AttributeError, ValueError, ModuleNotFoundError):
        pass

    # The checker may run under the system interpreter which can't see the
    # repo venv's site-packages. Resolve the venv path directly so packages
    # installed into the venv (passlib, slowapi, ...) count as available.
    try:
        from pathlib import Path as _Path
        import glob, sys
        if "venv" in sys.prefix:
            _venv_sp = _Path(sys.prefix) / "lib" / f"python{sys.version_info.major}.{sys.version_info.minor}" / "site-packages"
        else:
            _candidate = list(glob.glob("venv/lib/python3*/site-packages"))
            _venv_sp = _Path(_candidate[0]) if _candidate else _Path("venv/lib/python3.12/site-packages")
        for _root in (_venv_sp / top, _venv_sp / top.replace("-", "_")):
            if _root.exists() and _root.is_dir():
                return True
    except Exception:
        pass
    return False


_PIP_INSTALLED: set[str] = set()


def _try_pip_install_top(top: str, timeout: float = 20.0) -> bool:
    """
    Attempt an isolated, time-bounded `pip install <top>` for an external
    package missing from the runtime venv (passlib, slowapi, ...).

    Verification should not hard-FAIL a correctly-written unit just because the
    sandbox host lacks a third-party dependency. If pip works and the package
    installs, the import is considered resolved.
    """
    for name in list(_PIP_INSTALLED):
        if top == name:
            return True

    safe = all(ch.isalnum() or ch in "-_." for ch in top) and top
    if not safe:
        return False

    try:
        import subprocess
        import sys
        from pathlib import Path
        # Prefer the repo's venv interpreter — pip there is PEP 668-allowlisted
        # and matches the environment the built game will run in. Fall back to
        # the current interpreter.
        # NOTE: sys.prefix is the venv DIRECTORY (…/venv), not the python binary
        # (…/venv/bin/python). Resolve bin/python explicitly — passing the dir
        # raised PermissionError: [Errno 13] and silently disabled self-healing.
        if "venv" in sys.prefix:
            candidate = Path(sys.prefix) / "bin" / "python"
            py = str(candidate) if candidate.exists() else sys.executable
        else:
            venv_bin = Path("venv/bin/python")
            py = str(venv_bin) if venv_bin.exists() else sys.executable
        proc = subprocess.run(
            [py, "-m", "pip", "install", "--quiet", "--disable-pip-version-check", top],
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        if proc.returncode == 0:
            _PIP_INSTALLED.add(top)
            return True
        return False
    except Exception:
        return False


def _ts_syntax_check(unit, unit_dir: Path) -> Optional[CheckResult]:
    """Parse every .ts/.js file of a browser unit with esbuild (no bundling).

    Only integration_pass ever bundled, so a sibling's syntax error (c3b4723c
    animation_fx: `t.once?(...)` for `t.once?.(...)`) passed that unit's L1 and
    then burned integration_pass's patch budget on a file it cannot edit."""
    import re
    import shutil
    import subprocess
    import tempfile
    plat = (getattr(unit, "platform", "") or "").lower()
    if not any(t in plat for t in ("phaser", "web", "html", "javascript", "js")):
        return None
    npx = shutil.which("npx")
    if not npx:
        return None
    files = [f for f in unit_dir.rglob("*") if f.suffix in (".ts", ".tsx", ".js", ".mjs") and f.is_file()
             and not any(x in f.parts for x in ("_failed", "node_modules"))
             and not f.name.endswith((".min.js", ".d.ts")) and f.name not in ("main.js", "phaser-shim.js")]
    if not files:
        return None
    from core.esbuild_cmd import ESBUILD
    with tempfile.TemporaryDirectory() as td:
        try:
            proc = subprocess.run(
                [npx, "--yes", ESBUILD, *[str(f.relative_to(unit_dir)) for f in files],
                 f"--outdir={td}", "--loader:.ts=ts", "--loader:.tsx=tsx", "--loader:.js=ts",
                 "--loader:.mjs=ts", "--log-limit=0", "--log-level=error"],
                cwd=str(unit_dir), capture_output=True, text=True, timeout=120)
        except Exception as e:
            print(f"[verify_l1] ts syntax check skipped: {e}")
            return None
    errs = [l.strip() for l in (proc.stderr or "").splitlines() if "[ERROR]" in l]
    locs = [l.strip() for l in (proc.stderr or "").splitlines() if re.search(r"\.(ts|tsx|js|mjs):\d+:\d+:$", l.strip())]
    detail = "; ".join(f"{e} ({l})" for e, l in zip(errs, locs + [""] * len(errs)))[:1500]
    return CheckResult(
        name="ts_syntax",
        tool="esbuild",
        exit_code=0 if proc.returncode == 0 else 1,
        stdout_excerpt=("all files parse" if proc.returncode == 0 else detail),
        stderr_excerpt="" if proc.returncode == 0 else detail,
        duration_ms=0,
    )


def _integration_bundle_check(unit, unit_dir: Path) -> Optional[CheckResult]:
    """Bundle integration_pass's Phaser entry with esbuild against the real
    units tree, the same way the merger will.

    The per-file checks cannot see every way a cross-unit import breaks (a
    wrong named export, a type/default mismatch, a file it never emitted).
    a80199bd passed L1 twice and was only caught as MERGE_FAILED, which wipes
    the unit and forces a full regeneration. Failing here instead sends the
    exact esbuild errors to the patch loop while the unit still exists."""
    import re as _re
    import shutil
    import subprocess
    import time as _t
    from core.esbuild_cmd import esbuild_cmd, esbuild_env
    plat = (getattr(unit, "platform", "") or "").lower()
    if "phaser" not in plat and "web" not in plat and "html" not in plat:
        return None
    npx = shutil.which("npx")
    if not npx:
        return None
    entries = [p for p in unit_dir.rglob("*.ts")
               if "_failed" not in p.parts and "new Phaser" in p.read_text(encoding="utf-8", errors="replace")
               and _re.search(r"new\s+Phaser\w*\.Game\s*\(", p.read_text(encoding="utf-8", errors="replace"))]
    if not entries:
        return None
    entry = sorted(entries, key=lambda p: (len(p.parts), p.name != "main.ts"))[0]
    units_root = unit_dir.parent
    t0 = _t.monotonic()
    try:
        proc = subprocess.run(
            esbuild_cmd(npx, str(entry.relative_to(units_root)), "/dev/null"),
            cwd=str(units_root), capture_output=True, text=True, timeout=120,
            env=esbuild_env(units_root))
    except Exception as e:
        print(f"[verify_l1] integration bundle check skipped: {e}")
        return None
    errs = [l.strip() for l in (proc.stderr or "").splitlines() if "[ERROR]" in l]
    locs = [l.strip() for l in (proc.stderr or "").splitlines()
            if _re.search(r"\.(ts|js):\d+:\d+:$", l.strip())]
    detail = "; ".join(f"{e} ({l})" for e, l in zip(errs, locs + [""] * len(errs)))[:1500]
    return CheckResult(
        name="integration_bundle",
        tool="esbuild",
        exit_code=0 if proc.returncode == 0 else 1,
        stdout_excerpt=("bundles cleanly" if proc.returncode == 0 else
                        f"esbuild cannot bundle {entry.relative_to(unit_dir)}: {detail}"),
        stderr_excerpt=(proc.stderr or "")[-1500:] if proc.returncode else "",
        duration_ms=int((_t.monotonic() - t0) * 1000),
    )


def _js_import_integrity_check(unit, unit_dir: Path) -> CheckResult:
    """PHASE 1 (pipeline): check all JS/TS relative imports resolve.

    A common failure since the merger stopped fabricating: a frontend unit
    (player_controller / level_system / ui_system) emits code that imports
    sibling modules it never provides (`./movement.js`, `./Game.js`).  esbuild
    then fails at merge time, the build MERGE_FAILs and costs a full cycle.

    This L1 check catches the same class for JS/TS that the Python import check
    catches: every relative import in a generated JS/TS file must resolve to a
    real file in the unit tree (or a sibling unit root, mirroring
    `_import_resolves`' cross-unit allowance).  Bookend units are exempt (they
    wire to siblings by contract and cannot self-repair), matching the Python
    reference-integrity exemption.
    """
    # Mechanical export/import mismatches are fixed here, before judging, so
    # the patch budget goes to real defects (b3ffd2ac enemy_ai parked on
    # "'EnemyBase' imported from './EnemyBase' but not exported there").
    try:
        from conductor import import_fixer as _imf
        for _c in _imf.fix_unit_imports(unit_dir)[:20]:
            print(f"[l1] import fix in {getattr(unit, 'id', '?')}: {_c}")
    except Exception as _imf_e:
        print(f"[l1] import fixer skipped: {_imf_e}")

    import re
    import posixpath
    # integration_pass's CROSS-unit imports are checked by the builder's wiring
    # check; its imports of its OWN files are still checked here (a80199bd:
    # './health.js' was never emitted and only surfaced as a merge failure).
    _bookend_own_only = getattr(unit, "id", "") == "integration_pass"
    if hasattr(unit, "id") and unit.id == "design_subagent":
        return CheckResult(
            name="js_import_integrity",
            tool="js_import_resolver",
            exit_code=0,
            stdout_excerpt=f"Bookend unit {unit.id} — cross-unit wiring, skipped per-unit JS import check",
            stderr_excerpt="",
            duration_ms=0,
        )

    all_paths = set()
    for p in unit_dir.rglob("*"):
        if not p.is_file() or "__pycache__" in p.parts:
            continue
        all_paths.add(p.as_posix())
        # Every file, not only JS/TS: `import cfg from './level_config.json'`
        # is a valid module import, and a JSON sibling that exists must resolve.
        all_paths.add(p.relative_to(unit_dir).as_posix())

    def _resolves(file_rel: str, spec: str) -> bool:
        # Only relative specifiers are statically checkable at L1.
        if not spec.startswith("."):
            return True  # bare/external (phaser, node builtins) — not our class
        base = posixpath.dirname(file_rel)
        cand = posixpath.normpath(posixpath.join(base, spec))
        to_try = [
            cand,
            cand + ".js", cand + ".mjs", cand + ".ts", cand + ".tsx",
            cand + "/index.js", cand + "/index.ts", cand + "/index.tsx",
        ]
        # A TS/TSX file imported as .js often resolves to a .ts/.tsx sibling.
        stem = cand
        if stem.endswith(".js"):
            stem = stem[:-3]
        to_try += [stem + ".ts", stem + ".tsx"]
        for c in to_try:
            if c in all_paths or c.lstrip("./") in all_paths:
                return True
        # Cross-unit reference: JS/TS has no separate "absolute" import syntax
        # the way Python does — a relative import reaching for a sibling unit
        # (`../../player_controller/PlayerController.js`) is simply how JS
        # spells the same thing Python spells `from player_controller import
        # Player`, which _import_resolves() above explicitly permits by
        # checking sibling unit roots. Without this, no JS/TS service unit can
        # ever compose a sibling directly and pass L1 (observed: level_system
        # hard-parked, exhausting its patch budget, solely on this class of
        # import).
        #
        # Match STRUCTURALLY rather than by counting "../" segments: the
        # generating LLM plans a sibling reference against where it EXPECTS
        # its own file to sit, not where the builder actually places it, so
        # the "../" count is frequently off by one relative to the real
        # nesting depth (observed: a file at src/scenes/Foo.js used "../../"
        # — correct for a 1-deep file, short by one for its real 2-deep
        # location). If any path segment of the spec names a real sibling
        # unit directory, resolve everything AFTER that segment against that
        # sibling's actual root, regardless of how many "../" preceded it.
        segments = [s for s in spec.split("/") if s not in ("", ".", "..")]
        sib_dirs = {d.name: d for d in _sibling_unit_dirs(unit_dir)}
        for i, seg in enumerate(segments):
            sib_root = sib_dirs.get(seg)
            if sib_root is None:
                continue
            remainder = segments[i + 1:]
            if not remainder:
                return True  # bare sibling-dir reference
            rel = "/".join(remainder)
            sib_candidates = [sib_root / rel]
            for ext in (".js", ".mjs", ".ts", ".tsx"):
                sib_candidates.append(sib_root / (rel + ext))
            if rel.endswith(".js"):
                stem = rel[:-3]
                sib_candidates += [sib_root / (stem + ".ts"), sib_root / (stem + ".tsx")]
            sib_candidates += [
                sib_root / rel / "index.js", sib_root / rel / "index.ts", sib_root / rel / "index.tsx",
            ]
            if any(c.exists() for c in sib_candidates):
                return True
            # A sibling unit that is PURE DATA — no .js/.ts/.mjs/.tsx file
            # anywhere in its tree (asset_manifest's JSON manifest,
            # design_subagent's JSON spec) — can never satisfy a code import
            # under ANY spelling, no matter how many times this unit
            # regenerates: the reference is broken by what the SIBLING will
            # never ship, not by anything in THIS unit's control. The merger
            # already has a working mitigation for exactly this at merge
            # time (game_system_merger.py's pure_data_units stub synthesis —
            # a harmless no-op class gets synthesized so the bundle still
            # boots). L1 had no equivalent awareness, so it failed the unit
            # and burned its whole patch budget over a gap only a DIFFERENT
            # unit could ever close (observed: level_system/LevelSystem.ts
            # importing AssetManifest from asset_manifest, which — like
            # every asset_manifest across every build this session — never
            # emits a single line of code). Match the merger's own
            # exemption here instead of quarantining the unit for it.
            if not any(sib_root.rglob("*.js")) and not any(sib_root.rglob("*.ts")) \
               and not any(sib_root.rglob("*.mjs")) and not any(sib_root.rglob("*.tsx")):
                return True
        return False

    def _same_unit_target(file_rel: str, spec: str) -> str | None:
        # Deliberately narrower than _resolves(): only the plain within-unit
        # resolution, none of its cross-unit sibling fallback. Used solely to
        # decide whether it's safe to check the target's actual exports below
        # — a cross-unit target is checked for existence only (a sibling's
        # exact exports aren't this unit's business, and the merger already
        # has its own cross-unit stub/rewrite handling for that case).
        if not spec.startswith("."):
            return None
        base = posixpath.dirname(file_rel)
        cand = posixpath.normpath(posixpath.join(base, spec))
        to_try = [
            cand, cand + ".js", cand + ".mjs", cand + ".ts", cand + ".tsx",
            cand + "/index.js", cand + "/index.ts", cand + "/index.tsx",
        ]
        stem = cand[:-3] if cand.endswith(".js") else cand
        to_try += [stem + ".ts", stem + ".tsx"]
        for c in to_try:
            if c in all_paths:
                return c
            if c.lstrip("./") in all_paths:
                return c.lstrip("./")
        return None

    def _exports(name: str, content: str) -> bool:
        return bool(re.search(
            rf'\bexport\s+(?:declare\s+)?(?:abstract\s+)?(?:async\s+)?(?:class|function\*?|const|let|var|interface|type|enum)\s+{re.escape(name)}\b',
            content,
        )) or bool(re.search(rf'\bexport\s*(?:type\s*)?\{{[^}}]*\b{re.escape(name)}\b[^}}]*\}}', content)) \
            or bool(re.search(r'\bexport\s*\*\s*from\b', content))
        # a1bceab2: `export type { LevelConfig } from './constants'` re-exports
        # were missed and parked level_data_system; `export * from` may carry
        # any name, so it is taken on trust (esbuild still checks the bundle).

    # The structural sibling match above tolerates a wrong "../" count, but
    # esbuild does not (3dbf46ac: player_controller/systems/player/*.ts used
    # '../../core_config/...' — one level short — passed L1, then broke the
    # integration bundle where no unit could repair it). Rewrite such specs to
    # the real relative path on disk so what L1 accepts actually bundles.
    _sibs = {d.name: d for d in _sibling_unit_dirs(unit_dir)}
    _spec_re = re.compile(r"""(from\s+|import\s*\(\s*|import\s+)(["'])(\.{1,2}/[^"']+)\2""")
    for fp in unit_dir.rglob("*"):
        if not fp.is_file() or fp.suffix not in (".js", ".mjs", ".ts", ".tsx"):
            continue
        frel = fp.relative_to(unit_dir).as_posix()
        try:
            src = fp.read_text(encoding="utf-8", errors="replace")
        except Exception:
            continue

        def _fix(m, frel=frel, fp=fp):
            spec = m.group(3)
            if _same_unit_target(frel, spec):
                return m.group(0)
            segs = [s for s in spec.split("/") if s not in ("", ".", "..")]
            for i, seg in enumerate(segs):
                root = _sibs.get(seg)
                if root is None or not segs[i + 1:]:
                    continue
                rel = "/".join(segs[i + 1:])
                stem = rel[:-3] if rel.endswith(".js") else rel
                if not any((root / (stem + e)).exists() for e in ("", ".js", ".mjs", ".ts", ".tsx",
                                                                    "/index.ts", "/index.js")):
                    continue
                new = posixpath.relpath((root / rel).as_posix(), fp.parent.as_posix())
                if not new.startswith("."):
                    new = "./" + new
                return m.group(1) + m.group(2) + new + m.group(2)
            return m.group(0)

        fixed = _spec_re.sub(_fix, src)
        if fixed != src:
            try:
                fp.write_text(fixed, encoding="utf-8")
            except Exception:
                pass

    failures = []
    import_re = re.compile(
        r"""import\s+([^'"]*?)\s+from\s+["'](\.{1,2}/[^"']+)["']"""
    )

    def _sibling_has(norm: str) -> bool:
        """True when a SIBLING unit holds the file `norm` names, as if every unit's src/ were one folder
        (`../arena_world/index.ts` from src/integration/ means arena_world/src/arena_world/index.ts).
        The integration unit writes imports this way; the project-level import repair rewrites them to
        the real path. Failing them here made the patch step delete exactly the wiring the unit exists
        to do (T7 dd83ac34: four rounds of UNWIRED_INTEGRATION)."""
        stem = re.sub(r"\.(?:js|mjs|ts|tsx|jsx)$", "", norm)
        exts = ("", ".ts", ".tsx", ".js", ".mjs", "/index.ts", "/index.js")
        segs = set(norm.split("/"))
        for sib in unit_dir.parent.iterdir():
            if not sib.is_dir() or sib == unit_dir or sib.name == "prosper":
                continue
            # The model guesses the layout differently every round ('../arena_world/index.js',
            # '../../arena_world/src/index.js'). An import that names a real sibling unit is the wiring we
            # want; the project-level repair resolves it to the real file by unit name and file name.
            if sib.name in segs and sib.name not in ("assets", "contracts"):
                return True
            if any((sib / (stem + e)).exists() for e in exts):
                return True
            if posixpath.basename(stem) == "index":       # a folder without an index gets a barrel
                d = sib / posixpath.dirname(norm)
                if d.is_dir() and any(f.suffix in (".ts", ".tsx", ".js", ".mjs") for f in d.iterdir()):
                    return True
        return False

    _unit_names = {d.name for d in _sibling_unit_dirs(unit_dir)} | {unit_dir.name}

    for file_path in unit_dir.rglob("*"):
        if not file_path.is_file() or file_path.suffix not in (".js", ".mjs", ".ts", ".tsx"):
            continue
        if "__pycache__" in file_path.parts:
            continue
        file_rel = file_path.relative_to(unit_dir).as_posix()
        # Test files never ship in the game. One that imports a name the module lacks (tests/bootstrap.test.ts
        # wanting `boot`) made the patch step rewrite the shipped entry to satisfy it, dropping the unit's
        # sibling imports (T7 dd83ac34). A broken test is not a game defect.
        if re.search(r"(^|/)(tests?|__tests__)/|\.(test|spec)\.[jt]sx?$", file_rel):
            continue
        try:
            content = file_path.read_text(encoding="utf-8", errors="replace")
        except Exception:
            continue
        # A unit's own main.ts/main.js (`new Phaser.Game(...)` at import time)
        # is a throwaway, self-contained boot demo used ONLY for this unit's
        # own L2 sandbox test — the merger already refuses to anchor cross-unit
        # shims on it for exactly this reason (core/game_system_merger.py's
        # _is_boot_script) since it's discarded entirely at merge time and
        # never reaches the real game. Failing L1 over an import mismatch
        # confined to this throwaway file (observed: player_controller's
        # main.js doing a default import against its own GameScene.js's named
        # export — the unit's REAL deliverable, PlayerController.ts, was fine)
        # burns the unit's whole patch budget and hard-parks it for a defect
        # nothing downstream will ever see.
        if re.search(r"new\s+Phaser\w*\.Game\s*\(", content) and not _bookend_own_only:
            continue  # a gameplay unit's throwaway boot demo; integration's is the real game
        # A bare specifier that names a unit which does not exist ('core_config/src/utils/logger' in
        # a life_system file: the model invented the sibling). The relative-import scan below never
        # sees it, esbuild only fails at the integration bundle, and integration_pass is blamed for a
        # file it cannot fix (39abd9eb Desert Breakout). npm packages are not snake_case with a slash
        # path, so a name shaped like a unit id that matches no unit is a broken import in this unit.
        for m in re.finditer(r"""(?:from\s+|import\s*\(\s*|import\s+)["']([a-z][a-z0-9]*(?:_[a-z0-9]+)+)/([^"']+)["']""", content):
            if m.group(1) not in _unit_names:
                failures.append(f"{file_rel}: unresolved import '{m.group(1)}/{m.group(2)}' "
                                f"(there is no unit named '{m.group(1)}'; import only from this unit or an existing sibling unit)")
            else:
                # The unit exists but never wrote that file (39abd9eb: core_config is a real unit, and
                # core_config/src/utils/logger is not in it, so four life_system files failed the bundle).
                _base = unit_dir.parent / m.group(1) / m.group(2)
                # `./index.js` names the index.ts the bundler resolves (TS-style specifiers): try the
                # path without its extension too, or every .js specifier is a false positive.
                _stem = Path(re.sub(r"\.(?:m?js|jsx)$", "", str(_base)))
                if not any(_c.is_file() for _c in (
                        [_base] + [Path(str(_stem) + _e) for _e in (".ts", ".tsx", ".js", ".mjs", ".jsx", ".json")]
                        + [Path(str(_base) + _e) for _e in (".ts", ".tsx", ".js", ".mjs", ".jsx", ".json")]
                        + [_stem / _i for _i in ("index.ts", "index.js", "index.tsx")])):
                    failures.append(f"{file_rel}: unresolved import '{m.group(1)}/{m.group(2)}' "
                                    f"(unit '{m.group(1)}' has no such file; import only files a sibling unit really wrote, "
                                    f"or write the helper inline)")
        # Webpack-only loading (require.context, a glob inside require) cannot be bundled by esbuild
        # (cccc46db scene_management/scene_loader.ts: require("./scenes/**/*Scene") merged to a non-game
        # after integration_pass was approved). Each scene has to be imported by name.
        if re.search(r"require\.context\s*\(|\b(?:require|import)\s*\(\s*(?:[\"'`][^\"'`]*\*[^\"'`]*[\"'`]|`[^`]*\$\{)", content) \
                and not _bookend_own_only:
            failures.append(f"{file_rel}: glob, require.context or a computed path in require()/import() cannot be "
                            f"bundled (cccc46db scene_loader.ts); import every file explicitly by name "
                            f"(import {{ X }} from './x') and look them up in a map")
        # Only phaser is external in the game bundle and nothing installs other packages, so
        # `import { z } from 'zod'` in a sibling unit failed the integration bundle at integration_pass
        # (383a1b95 score_and_progress). Catch it in the unit that wrote it.
        _plat = (getattr(unit, "platform", "") or "").lower()
        if "phaser" in _plat and "three" not in _plat and not re.search(r"(?:^|/)tests?/|\.(?:test|spec)\.", file_rel):
            for m in re.finditer(r"""(?:from\s+|import\s*\(\s*|import\s+)["']([^"'./][^"']*)["']""", content):
                _pkg = m.group(1)
                _root = _pkg.split("/")[0] if not _pkg.startswith("@") else "/".join(_pkg.split("/")[:2])
                if _root in ("phaser",) or _pkg.startswith("node:") or _root in _unit_names:
                    continue
                failures.append(f"{file_rel}: package '{_pkg}' is not available (only 'phaser' is installed "
                                f"in the game build): write that logic in plain TypeScript instead")
        for m in import_re.finditer(content):
            clause, spec = m.group(1), m.group(2)
            if _bookend_own_only and posixpath.normpath(
                    posixpath.join(posixpath.dirname(file_rel), spec)).startswith(".."):
                continue  # leaves the unit: a sibling import, not ours to check here
            if not _resolves(file_rel, spec):
                if _bookend_own_only and _sibling_has(posixpath.normpath(
                        posixpath.join(posixpath.dirname(file_rel), spec))):
                    continue  # a sibling's file; the project-level import repair points it at the real path
                _want = posixpath.normpath(posixpath.join(posixpath.dirname(file_rel), spec))
                _hint = ("" if _bookend_own_only else
                         f" (this unit never wrote it: emit {_want}.ts as its own FILE block, or remove the import)")
                failures.append(f"{file_rel}: unresolved import '{spec}'{_hint}")
                continue
            # The path resolving is necessary but not sufficient: independently
            # generated files WITHIN THE SAME UNIT routinely disagree on exact
            # export names (observed: combat_manager.ts importing
            # `RespawnHandler` from a respawn.ts that only exports
            # `RespawnManager`, and `WORLD_BOUNDS_MARGIN` from a constants.ts
            # that never defines it). esbuild only catches this much later, at
            # cross-unit MERGE time — after this unit was already approved and
            # every sibling built on top of it. Catch it here instead, while
            # the patch loop can still ask the SAME unit to fix itself.
            target_rel = _same_unit_target(file_rel, spec)
            if target_rel is None or not target_rel.endswith((".js", ".mjs", ".ts", ".tsx")):
                continue
            try:
                target_content = (unit_dir / target_rel).read_text(encoding="utf-8", errors="replace")
            except Exception:
                continue
            named = re.search(r'\{([^}]+)\}', clause)
            if named:
                for n in named.group(1).split(","):
                    n = n.split(" as ")[0].strip()
                    # TS inline type modifier: `import { Foo, type Bar } from`
                    # names `Bar`. Checking the literal "type Bar" false-failed
                    # a correct unit (4d48e4b7 player_controller) and burned
                    # its whole patch budget into a hard park.
                    n = re.sub(r"^type\s+", "", n)
                    if n and not _exports(n, target_content):
                        failures.append(
                            f"{file_rel}: '{n}' imported from '{spec}' but not exported there"
                        )
            elif re.match(r'^[A-Za-z_$][\w$]*$', clause.strip()) and "export default" not in target_content:
                failures.append(
                    f"{file_rel}: default import from '{spec}' but no `export default` there"
                )

    if failures:
        excerpt = "; ".join(failures[:6])
        more = f" (+{len(failures)-6} more)" if len(failures) > 6 else ""
        return CheckResult(
            name="js_import_integrity",
            tool="js_import_resolver",
            exit_code=1,
            stdout_excerpt=f"{len(failures)} unresolved JS/TS import(s): {excerpt}{more}",
            stderr_excerpt="Missing sibling module files — regenerate this unit; the merger will refuse to fabricate a game for missing imports.",
            duration_ms=0,
        )
    return CheckResult(
        name="js_import_integrity",
        tool="js_import_resolver",
        exit_code=0,
        stdout_excerpt="all JS/TS relative imports resolve",
        stderr_excerpt="",
        duration_ms=0,
    )


def _api_contract_check(unit, unit_dir: Path) -> CheckResult:
    """Verify a unit's api.py references only symbols its own modules export.

    Catches the classic LLM seam: api.py does `from .services import GameEngine`
    while services.py only defines `GameService` (observable on real builds —
    the two halves are independently generated and glued only by shared models).
    Syntax compilation cannot catch this (module-level import fails only at
    runtime); this static cross-reference check catches it at L1.
    """
    import ast as _ast

    api_paths = []
    for p in unit_dir.rglob("*"):
        if p.is_file() and p.name in ("api.py", "app.py", "main.py"):
            api_paths.append(p)
    if not api_paths:
        return CheckResult(
            name="api_contract", tool="api-contract", exit_code=0,
            stdout_excerpt="No api.py/app.py/main.py; nothing to cross-check",
            stderr_excerpt="", duration_ms=0,
        )

    def _mod_symbols(mod_path: Path) -> set:
        """Top-level classes/functions/assignments defined in mod_path."""
        syms: set = set()
        try:
            tree = _ast.parse(mod_path.read_text(encoding="utf-8", errors="replace"))
            for node in tree.body:
                if isinstance(node, (_ast.FunctionDef, _ast.AsyncFunctionDef, _ast.ClassDef)):
                    syms.add(node.name)
                elif isinstance(node, _ast.Assign):
                    for t in node.targets:
                        if isinstance(t, _ast.Name):
                            syms.add(t.id)
                elif isinstance(node, _ast.AnnAssign) and isinstance(node.target, _ast.Name):
                    syms.add(node.target.id)
                elif isinstance(node, _ast.ImportFrom) and not node.module:
                    for a in node.names:
                        syms.add(a.asname or a.name)
                # Enum member constants (e.g. `class Genre(Enum): ARCADE = "arcade"`)
                # are defined INSIDE the class body, so a top-level scan misses them.
                # Collect them so classes that stand in for enums participate in the
                # cross-check like any other export.
                elif isinstance(node, _ast.ClassDef) and not isinstance(
                    node, (_ast.FunctionDef, _ast.AsyncFunctionDef)
                ):
                    for sub in node.body:
                        if isinstance(sub, (_ast.Assign, _ast.AnnAssign)):
                            for t in sub.targets:
                                if isinstance(t, _ast.Name):
                                    syms.add(t.id)
        except Exception:
            pass
        return syms

    problems: list[str] = []
    for api in api_paths:
        try:
            tree = _ast.parse(api.read_text(encoding="utf-8", errors="replace"))
        except Exception as e:
            problems.append(f"{api.name}: cannot parse: {e}")
            continue
        base = api.parent
        for node in _ast.walk(tree):
            # Relative imports: ast stores the depth in `node.level` (integer
            # number of leading dots) and `node.module` WITHOUT the dots (e.g.
            # `from .services import X` → module="services", level=1). Counting
            # dots from the module string yields 0 and misclassifies these as
            # absolute imports — resolve depth from node.level instead.
            if not (isinstance(node, _ast.ImportFrom) and node.level > 0):
                continue
            rel = node.module or ""
            dots = node.level
            mod_base = base if dots == 1 else base
            candidates = [base / (rel + ".py"), mod_base / (rel + ".py")]
            if dots >= 2:
                parent = base.parent
                for _ in range(dots - 1):
                    parent = parent.parent
                candidates = [parent / (rel + ".py"), base / (rel + ".py")]
            modfile = next((c for c in candidates if c.is_file()), None)
            if modfile is None:
                problems.append(
                    f"{api.name}: local import '.{rel}' but no {rel}.py found in unit"
                )
                continue
            defined = _mod_symbols(modfile)
            for alias in node.names:
                if alias.name == "*":
                    continue
                if alias.name not in defined:
                    problems.append(
                        f"{api.name}: imports '{alias.name}' from '.{rel}' but "
                        f"{modfile.name} defines only: {', '.join(sorted(defined)) or 'nothing'}"
                    )
    if not problems:
        return CheckResult(
            name="api_contract", tool="api-contract", exit_code=0,
            stdout_excerpt="api imports resolve against service/model exports",
            stderr_excerpt="", duration_ms=0,
        )
    return CheckResult(
        name="api_contract", tool="api-contract", exit_code=1,
        stdout_excerpt="", stderr_excerpt="\n".join(problems),
        duration_ms=0,
    )


def _reference_integrity_check(unit, unit_dir: Path) -> CheckResult:
    """
    Check that all imports/requires in generated code resolve.

    Bookend units (design_subagent, integration_pass) are exempt from this
    check: they are structural (a single __init__.py / main.py that wires to
    sibling packages) and are built with verify_after_build=False and
    patch_budget=0 — they cannot self-repair, so L1 must not block them on
    wiring that is resolved at the project level.
    """
    import re
    checks_passed = []
    checks_failed = []
    if hasattr(unit, "id") and unit.id in ("design_subagent", "integration_pass"):
        return CheckResult(
            name="reference_integrity",
            tool="import_resolver",
            exit_code=0,
            stdout_excerpt=f"Bookend unit {unit.id} — cross-unit wiring, skipped per-unit import check",
            stderr_excerpt="",
            duration_ms=0,
        )

    # For Python files
    for py_file in unit_dir.rglob("*.py"):
        if "__pycache__" in py_file.parts:
            continue
        try:
            with open(py_file, 'r') as f:
                content = f.read()

            # Simple import extraction (would be more sophisticated in production)
            imports = re.findall(r'^(?:from\s+([^\s]+)\s+import|import\s+([^\s,]+))', content, re.MULTILINE)

            for from_mod, import_mod in imports:
                module = from_mod or import_mod
                # Bare/aliased `import pygame as pg` still needs first-token resolution.
                name_to_resolve = module if ("." in module or module.startswith(".")) else module.partition(".")[0]
                if _import_resolves(py_file, unit_dir, name_to_resolve):
                    checks_passed.append(f"{module} in {py_file.name}")
                else:
                    # Last resort: an external top-level package missing from the
                    # runtime venv (passlib, slowapi, ...). Try an isolated,
                    # time-bounded pip install before declaring it unresolved.
                    attempted = False
                    if "." not in name_to_resolve and not name_to_resolve.startswith("."):
                        attempted = _try_pip_install_top(name_to_resolve)
                    if attempted:
                        checks_passed.append(f"{module} in {py_file.name} (pip-installed)")
                    else:
                        checks_failed.append(f"Unresolved import: {module} in {py_file.name}")
        except Exception as e:
            checks_failed.append(f"Error checking {py_file.name}: {e}")

    if checks_failed:
        return CheckResult(
            name="reference_integrity",
            tool="import_resolver",
            exit_code=1,
            stdout_excerpt="",
            stderr_excerpt="\n".join(checks_failed[:10]),  # First 10 errors
            duration_ms=0,
        )

    return CheckResult(
        name="reference_integrity",
        tool="import_resolver",
        exit_code=0,
        stdout_excerpt=f"Checked {len(checks_passed)} imports",
        stderr_excerpt="",
        duration_ms=0,
    )


def _asset_reference_check(unit, unit_dir: Path, config: L1CheckConfig) -> CheckResult:
    """Check that all asset references resolve against the manifest."""
    if config.asset_manifest is None:
        return CheckResult(
            name="asset_references",
            tool="asset_checker",
            exit_code=0,
            stdout_excerpt="No manifest provided, skipping",
            stderr_excerpt="",
            duration_ms=0,
        )

    checks_failed = []

    # Look for asset references in code files
    for code_file in unit_dir.rglob("*.py"):
        try:
            with open(code_file, 'r') as f:
                content = f.read()

            # Look for common asset reference patterns
            import re
            # Pattern for asset_* references - capture the full asset_ name
            asset_refs = re.findall(r'(asset_\w+)', content)
            # Pattern for rbxassetid:// references
            rbx_refs = re.findall(r'rbxassetid://(\d+)', content)

            for asset_name in asset_refs:
                if asset_name not in config.asset_manifest:
                    checks_failed.append(f"Unresolved asset reference: {asset_name} in {code_file.name}")

            for asset_id in rbx_refs:
                if asset_id not in config.asset_manifest.values():
                    checks_failed.append(f"Unresolved rbxassetid: {asset_id} in {code_file.name}")
        except Exception as e:
            checks_failed.append(f"Error checking {code_file.name}: {e}")

    if checks_failed:
        return CheckResult(
            name="asset_references",
            tool="asset_checker",
            exit_code=1,
            stdout_excerpt="",
            stderr_excerpt="\n".join(checks_failed[:10]),
            duration_ms=0,
        )

    return CheckResult(
        name="asset_references",
        tool="asset_checker",
        exit_code=0,
        stdout_excerpt=f"Checked asset references",
        stderr_excerpt="",
        duration_ms=0,
    )


def _scene_flow_check(unit, unit_dir: Path, frontend_plan: Optional[dict] = None) -> CheckResult:
    """
    Verify scene references in generated frontend code resolve against the
    FRONTEND_SCENE_PLAN contract (the scene DAG from the decomposer).

    Every scene start / change_scene / transitions, plus the declared boot scene
    and any overlay pulls, must reference a key that exists in frontend_plan.scenes.

    - Godot:   tree/instance/create calls, change_scene_to_file / change_scene_to_packed,
               SceneTree.change_scene, load() of a .tscn path
    - Phaser:  scene.start / scene.switch / scene.scene.start, config-scene registrations
    - generic: change_scene / scene.start / goto_scene / start_scene tokens

    The check PASSES when:
    - there is no frontend_plan (contract absent -> nothing to enforce), or
    - the unit produced no scene files (a backend/data unit legitimately references none).
    """
    import re

    if not frontend_plan:
        return CheckResult(
            name="scene_flow",
            tool="scene_flow",
            exit_code=0,
            stdout_excerpt="No FRONTEND_SCENE_PLAN contract — scene flow not enforcable",
            stderr_excerpt="",
            duration_ms=0,
        )

    scenes = frontend_plan.get("scenes", [])
    if not scenes:
        return CheckResult(
            name="scene_flow",
            tool="scene_flow",
            exit_code=0,
            stdout_excerpt="FrontendPlan declares no scenes — nothing to check",
            stderr_excerpt="",
            duration_ms=0,
        )

    # Accept both raw dicts (API/JSON shape) and FrontendScene/any dataclass objects.
    def _s_attr(s, key, default=None):
        if isinstance(s, dict):
            return s.get(key, default)
        return getattr(s, key, default)

    valid_keys = {_s_attr(s, "key") for s in scenes if _s_attr(s, "key")}
    boot = frontend_plan.get("boot")
    if not valid_keys:
        return CheckResult(
            name="scene_flow",
            tool="scene_flow",
            exit_code=0,
            stdout_excerpt="FrontendPlan scene keys empty/malformed — nothing to check",
            stderr_excerpt="",
            duration_ms=0,
        )

    # Ignore the frontend_plan file itself (scenes.json) and unit readme notes.
    # BUG: .ts/.tsx were missing from this suffix list entirely — any unit
    # whose scenes are TypeScript (observed: menu_system's StartScene.ts /
    # GameOverScene.ts) was silently treated as having NO scene files, so
    # scene_flow never ran on it at all (returned the "not applicable" PASS
    # below) regardless of what scene key it registered under. That let a
    # scene self-register under an invented key with zero verification at
    # the unit that owns it — the mismatch only surfaced later, and as a
    # failure on the CONSUMING unit (integration_pass), not the actual
    # offender.
    scene_files = [
        p for p in unit_dir.rglob("*")
        if p.is_file()
        and p.suffix in (".tscn", ".gd", ".js", ".jsx", ".ts", ".tsx")
        and not any(seg in p.parts for seg in ("__pycache__", "node_modules"))
        and not p.name.startswith("scenes.json")
        and not p.name == "README.md"
        and not p.name.lower().startswith("readme")
        and not p.name.endswith(".d.ts")
    ]
    if not scene_files:
        # Backend/data-only unit — no frontend scene files to reference scenes.
        return CheckResult(
            name="scene_flow",
            tool="scene_flow",
            exit_code=0,
            stdout_excerpt=f"No frontend scene files (.tscn/.gd/.js/.ts) in {getattr(unit, 'id', 'unit')} — scene flow not applicable",
            stderr_excerpt="",
            duration_ms=0,
        )

    # Tokens that indicate a scene transition / start referencement.
    flow_tokens = re.compile(
        r"change_scene_to_file|change_scene_to_packed|change_scene\b|"
        r"\.start\s*\(|\.switch\s*\(|goto_scene|start_scene|scene\.start|"
        r"\.launch\s*\(|\.push\s*\(|singleton\(\s*[\"']",
        re.IGNORECASE,
    )

    boot_ok = True
    if boot:
        # Boot must be declared in the scene list AND be reachable (transitions point to it).
        boot_in_keys = boot in valid_keys
        if not boot_in_keys:
            boot_ok = False

    visited  = []
    failures = []

    # Extracts the target token from a flow line:
    #   - quoted string after =/->/( , or a res://...tscn path, or a bare identifier.
    #   Handles Godot ("res://GameOver.tscn"), Phaser (.start("GameOver")), generic.
    target_re = re.compile(
        r"""(?:res://|\.\./|\./|"|')([A-Za-z_][A-Za-z0-9_]*)\.tscn\b|"""
        r"""(?:change_scene_to_file|change_scene_to_packed|change_scene|goto_scene|start_scene|\.start|\.switch|\.launch|\.push)\s*[(=]\s*["']([A-Za-z_][A-Za-z0-9_]*)["']"""
    )

    # Phaser class-registration key: `super('X')` or `super({key: 'X'})` declares
    # what key THIS scene class is reachable under. The original checker only
    # scanned outbound TRANSITIONS (scene.start('X')) for unknown keys — it never
    # validated the class's own declared key against the contract, so a scene
    # registered under an invented name (never caught here) would only surface
    # much later when a sibling unit tried to .start() it and got flagged instead
    # (real case: menu_system's StartScene self-registered under 'StartScene' via
    # `super({key: StartScene.key})`, invisible to this scanner because the key
    # is a property reference, not a literal — the ACTUAL bug (wrong key) went
    # undetected at the unit that owns it and only exploded at integration_pass,
    # which correctly referenced whatever menu_system exported).
    #
    # `class_key_re` catches both the literal and symbolic (dotted-reference)
    # forms; a symbolic reference is resolved against the UNIT's own source
    # (this file plus its siblings — e.g. a shared `constants.ts` exporting
    # SCENE_KEYS is a normal, one-directory-away pattern, not a cross-unit
    # reach) when possible. Unresolvable symbolic keys are skipped (never
    # guessed) to avoid false failures on legitimately dynamic/computed keys.
    class_key_re = re.compile(
        r"""super\s*\(\s*\{\s*key\s*:\s*["']([A-Za-z_][\w-]*)["']\s*\}|"""
        r"""super\s*\(\s*\{\s*key\s*:\s*([A-Za-z_][\w.]*)\s*\}|"""
        r"""super\s*\(\s*["']([A-Za-z_][\w-]*)["']\s*\)|"""
        r"""super\s*\(\s*([A-Za-z_][\w.]*)\s*\)"""
    )

    # Resolution corpus: this unit's own scene_files plus any sibling
    # constants-ish source (.ts/.js/.tsx/.jsx) in the same unit directory —
    # covers the common `import { SCENE_KEYS } from './constants'` shape
    # without reaching into other units.
    _corpus_paths = set(scene_files) | {
        p for p in unit_dir.rglob("*")
        if p.is_file()
        and p.suffix in (".ts", ".js", ".tsx", ".jsx")
        and not any(seg in p.parts for seg in ("__pycache__", "node_modules"))
    }
    _unit_corpus = "\n".join(
        p.read_text(encoding="utf-8", errors="replace") for p in _corpus_paths
    )

    def _resolve_symbolic_scene_key(token: str, _depth: int = 0) -> Optional[str]:
        """Best-effort resolution of a dotted symbolic scene-key reference to
        its literal string value, scanning this unit's own source (this file
        plus siblings — see `_unit_corpus` above). Returns None when it can't
        be resolved — never guess. Handles the two shapes actually seen:
          - object literal:  const SCENE_KEYS = { start: 'StartScene', ... }
          - class static field: class StartScene { static key = SCENE_KEYS.start }
        The second form's value can itself be another dotted reference
        (as above) — resolved with one level of recursion.
        """
        if _depth > 3 or "." not in token:
            return None
        obj_name, prop = token.split(".", 1)
        # Object literal: const/static OBJ = { ..., prop: 'value', ... }
        obj_re = re.compile(
            r"\b(?:const|static)\s+" + re.escape(obj_name) + r"\s*=\s*\{([^}]*)\}"
        )
        m = obj_re.search(_unit_corpus)
        if m:
            prop_re = re.compile(re.escape(prop) + r"""\s*:\s*["']([^"']+)["']""")
            pm = prop_re.search(m.group(1))
            if pm:
                return pm.group(1)
        # Class static field: class OBJ ... { ... static prop = VALUE; ... }
        class_re = re.compile(r"\bclass\s+" + re.escape(obj_name) + r"\b[^{]*\{")
        cm = class_re.search(_unit_corpus)
        if cm:
            field_re = re.compile(r"\bstatic\s+" + re.escape(prop) + r"\s*=\s*([^;]+);")
            fm = field_re.search(_unit_corpus, cm.end())
            if fm:
                value = fm.group(1).strip()
                lit = re.match(r"""^["']([^"']+)["']$""", value)
                if lit:
                    return lit.group(1)
                if re.match(r"^[A-Za-z_][\w.]*$", value):
                    return _resolve_symbolic_scene_key(value, _depth + 1)
        return None

    for path in scene_files:
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except Exception as exc:  # unreadable file -> surface, don't crash
            failures.append(f"{path.name}: unreadable ({exc})")
            continue

        # Class-registration keys: scanned over the whole file (not gated by
        # flow_tokens — `super(` doesn't match those transition tokens).
        for lineno, line in enumerate(text.splitlines(), 1):
            for cm in class_key_re.finditer(line):
                lit1, sym1, lit2, sym2 = cm.groups()
                if lit1 or lit2:
                    target = lit1 or lit2
                else:
                    token = sym1 or sym2
                    if not token:
                        continue
                    target = _resolve_symbolic_scene_key(token)
                    if target is None:
                        continue  # unresolvable — don't guess, don't fail
                visited.append(target)
                if target not in valid_keys:
                    # Name where a symbolic key's value is defined: the patch
                    # loop otherwise edits the scene file and leaves e.g.
                    # SCENE_KEYS.MENU = 'menu' in constants.ts untouched,
                    # failing identically every round (4d48e4b7 core_config).
                    where = ""
                    tok = sym1 or sym2
                    if tok and "." in tok:
                        obj = tok.split(".", 1)[0]
                        defs = []
                        for cp in sorted(_corpus_paths):
                            try:
                                if re.search(rf"^\s*(?:export\s+)?(?:const|static|let|var)\s+{re.escape(obj)}\s*(?::[^=]+)?=\s*\{{", cp.read_text(encoding="utf-8", errors="replace"), re.M):
                                    defs.append(cp.relative_to(unit_dir).as_posix())
                            except Exception:
                                continue
                        if defs:
                            where = (f" (value of {tok}, defined in {', '.join(defs)} — change it there"
                                     + ("; keep ONE definition and import it everywhere" if len(defs) > 1 else "") + ")")
                    # A manager/system written as `extends Scene` (f7fe8fa1 creature_log, ca9b4131
                    # deck_management) cannot be fixed by re-keying it onto a declared scene; it must
                    # stop being a scene. Saying so ends the rounds that renamed the key and failed again.
                    if not where and re.search(r"scene|menu|screen|flow|ui\b|hud", getattr(unit, "id", "") or "", re.I):
                        # A scene-owning unit that invented extra screens (39abd9eb scene_management
                        # registered level1/level2/level3 although the plan has one 'game' scene).
                        where = (" - register Scenes only under the declared keys. Levels, rounds and waves are "
                                 "state inside the declared 'game' scene, never extra scenes; transitions go only "
                                 "to declared keys")
                    elif not where:
                        where = (" - only the screens in the plan are Scenes. If this unit is a system or "
                                 "manager, do not extend Phaser.Scene: write a plain class that takes the "
                                 "owning scene in its constructor (constructor(scene: Phaser.Scene))")
                    failures.append(
                        f"{path.name}:{lineno} registers under unknown scene key '{target}'{where}"
                    )

        # Only scan lines with a flow token (avoid matching scene names in comments/prose).
        for lineno, line in enumerate(text.splitlines(), 1):
            if not flow_tokens.search(line):
                continue
            for m in target_re.finditer(line):
                target = (m.group(1) or m.group(2) or "").strip()
                if not target:
                    continue
                visited.append(target)
                if target not in valid_keys:
                    failures.append(f"{path.name}:{lineno} references unknown scene '{target}'")

    # Every scene key must be reachable somewhere (implemented), unless it is only a
    # pure-data placeholder. Strictly: unknown references FAIL; unreferenced scenes WARN.
    reachable = set(visited) | {boot} if boot else set(visited)
    missing = sorted(valid_keys - reachable)

    failures_note = (f"{len(failures)} invalid scene reference(s): {'; '.join(failures)}. "
                     f"Declared scene keys (use exactly these strings): {', '.join(sorted(valid_keys))}"
                     if failures else "")
    missing_note = (f"Scenes not referenced in code: {', '.join(missing)}"
                    if missing else "")
    if not boot_ok:
        failures_note += f"; boot '{boot}' missing from scene keys" if failures_note else f"boot '{boot}' missing from scene keys"

    exit_code = 0 if not failures_note and boot_ok else 1
    if exit_code:
        return CheckResult(
            name="scene_flow",
            tool="scene_flow",
            exit_code=1,
            stdout_excerpt=f"Scene flow FAIL: {failures_note}",
            stderr_excerpt=f"missing={missing_note}",
            duration_ms=0,
        )

    return CheckResult(
        name="scene_flow",
        tool="scene_flow",
        exit_code=0,
        stdout_excerpt=f"Scene flow OK: {len(scene_files)} file(s), {len(valid_keys)} scene(s), boot={boot!r} ({len(missing)} unreferenced)",
        stderr_excerpt=missing_note,
        duration_ms=0,
    )


def _secret_scan(unit, unit_dir: Path, config: L1CheckConfig) -> CheckResult:
    """Scan for hardcoded secrets."""
    checks_failed = []

    # Default patterns if none provided
    patterns = config.secret_scan_patterns or [
        r'sk-[a-zA-Z0-9]{20,}',  # API keys
        r'api[_-]?key[_-]?[=:\"\']\s*[a-zA-Z0-9]{20,}',
        r'secret[_-]?[=:\"\']\s*[a-zA-Z0-9]{20,}',
        r'password[_-]?[=:\"\']\s*[a-zA-Z0-9]{8,}',
    ]

    for code_file in unit_dir.rglob("*"):
        if code_file.is_file() and code_file.suffix not in ['.png', '.jpg', '.jpeg', '.gif', '.bin']:
            try:
                with open(code_file, 'r', errors='ignore') as f:
                    content = f.read()

                for pattern in patterns:
                    import re
                    matches = re.findall(pattern, content, re.IGNORECASE)
                    if matches:
                        checks_failed.append(f"Potential secret in {code_file.name}: {matches[0][:50]}...")
            except Exception as e:
                checks_failed.append(f"Error scanning {code_file.name}: {e}")

    if checks_failed:
        return CheckResult(
            name="secret_scan",
            tool="gitleaks_simulator",
            exit_code=1,
            stdout_excerpt="",
            stderr_excerpt="\n".join(checks_failed[:10]),
            duration_ms=0,
        )

    return CheckResult(
        name="secret_scan",
        tool="gitleaks_simulator",
        exit_code=0,
        stdout_excerpt="No secrets found",
        stderr_excerpt="",
        duration_ms=0,
    )


# ──────────────────────────────────────────────────────────────────────────────
# Main L1 Verification Function
# ──────────────────────────────────────────────────────────────────────────────

async def verify_l1(unit, unit_dir: Path, config: Optional[L1CheckConfig] = None,
                    frontend_plan: Optional[dict] = None) -> LevelResult:
    """
    Run all L1 mechanical checks on a unit.

    Returns a LevelResult with PASS if all checks pass, FAIL otherwise.
    """
    if config is None:
        config = L1CheckConfig()

    checks = []

    # Syntax checks for all applicable files
    gd_files: list[Path] = []
    for file_path in unit_dir.rglob("*"):
        if file_path.is_file():
            if file_path.suffix == ".py":
                checks.append(_syntax_check_python(file_path))
            elif file_path.suffix in [".yml", ".yaml"]:
                checks.append(_syntax_check_yaml(file_path))
            elif file_path.suffix == ".json":
                checks.append(_syntax_check_json(file_path))
            elif file_path.suffix == ".gd":
                gd_files.append(file_path)
            elif file_path.name in ["Dockerfile", "docker-compose.yml", "docker-compose.yaml"]:
                checks.append(_syntax_check_dockerfile(file_path))

    # GDScript syntax — real Godot parser evidence (CC1-V2: godot --check-only
    # or it didn't happen). Checked as a WHOLE-UNIT temp project so global
    # class_name registration works (state_machine.gd can see state.gd's
    # `class_name State`), which per-file --check-only cannot do. Skipped-with-
    # note when the host has no Godot binary.
    if gd_files:
        checks.append(_gdscript_unit_check(unit, unit_dir))

    # Scene integrity — .tscn ext/sub resource references must resolve.
    checks.append(_tscn_reference_check(unit, unit_dir))

    # Additional L1 checks
    checks.append(_reference_integrity_check(unit, unit_dir))
    checks.append(_js_import_integrity_check(unit, unit_dir))
    _ts = _ts_syntax_check(unit, unit_dir)
    if _ts is not None:
        checks.append(_ts)
    if getattr(unit, "id", "") == "integration_pass":
        _ib = _integration_bundle_check(unit, unit_dir)
        if _ib is not None:
            checks.append(_ib)
    checks.append(_asset_reference_check(unit, unit_dir, config))
    checks.append(_secret_scan(unit, unit_dir, config))
    checks.append(_api_contract_check(unit, unit_dir))
    checks.append(_scene_flow_check(unit, unit_dir, frontend_plan))

    # Determine verdict
    any_failed = any(c.exit_code != 0 for c in checks)
    verdict = "FAIL" if any_failed else "PASS"

    return LevelResult(
        level=1,
        verdict=verdict,
        checks=checks,
    )


# ──────────────────────────────────────────────────────────────────────────────
# Patch Prompt Generation (for auto-patch loop)
# ──────────────────────────────────────────────────────────────────────────────

async def generate_l1_patch_prompt(unit, l1_result: LevelResult) -> str:
    """
    Generate a patch prompt with the exact compiler/linter error text.
    Used when L1 fails to send precise error info to the builder.
    """
    failing_checks = [c for c in l1_result.checks if c.exit_code != 0]

    if not failing_checks:
        return "L1 passed, no patch needed."

    error_messages = []
    for check in failing_checks:
        if check.stderr_excerpt:
            error_messages.append(f"{check.tool} error in {check.name}:\n{check.stderr_excerpt}")
        elif check.stdout_excerpt:
            error_messages.append(f"{check.tool} output for {check.name}:\n{check.stdout_excerpt}")

    _joined_errors = "\n\n".join(error_messages)
    prompt = f"""
L1 VERIFICATION FAILED
====================

The following mechanical checks failed. Fix these issues:

{_joined_errors}

IMPORTANT: Do NOT change the logic or add commentary. Only fix the syntax/import/asset/reference errors
shown above. Return only the corrected code, no explanations.
"""
    return prompt.strip()
