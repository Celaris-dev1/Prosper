#!/usr/bin/env python3
"""Build the customer release of Prosper: compiled, stripped, watermarked, with the template content encrypted. The source is never shipped.

    python scripts/build_release.py --out build/release [--customer ID] [--version 0.1.0] [--jobs 4] [--no-compile] [--no-pak] [--no-zip]

What it does, in order (each step is separate so a failure names itself):
  1. stage   copy only what a customer needs into <out>/prosper/ (no tests, no data, no dev scripts, no .env, no node_modules, no UI source)
  2. strip   rewrite every .py: drop comments and docstrings, and replace each long plain string (prompts, templates) with an encrypted blob that
             core-free helper `_pz` decrypts at run time, so `strings` on the compiled files shows no prompts
  3. pak     encrypt conductor/skill_seeds into one file (AES-256-GCM); the key is handed out per licence by the activation server, see core/protected_assets.py
  4. compile Cython: every .py becomes a native module (.so / .pyd) and the .py and .c files are deleted
  5. mark    write RELEASE (the developer licence bypass is ignored), the build manifest, and a per-customer watermark
  6. verify  no .py source of the product is left, and the compiled tree imports
  7. zip     <out>/prosper-<version>-<os>-<arch>-cp<py>.zip and its SHA-256

A compiled module only loads in the Python minor version it was built with, so build once per (OS, CPU, Python) on that OS: see Docs/RELEASE-BUILD.md.
Honest limit: code that runs on a customer's machine can be reverse engineered by a determined person. This makes copying slow and traceable, not impossible.
"""
from __future__ import annotations

import argparse
import ast
import base64
import hashlib
import json
import os
import platform
import re
import secrets
import shutil
import subprocess
import sys
import time
import zlib
from pathlib import Path
from typing import Optional

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

INCLUDE_DIRS = ["core", "routes", "conductor", "memory", "addons", "agent", "contracts", "packs", "scaffolds", "tools", "swarm"]
INCLUDE_FILES = ["main.py", "config.py", "mcp_server.py", "Install Prosper.bat", "Install Prosper.command"]
SKIP_DIR_NAMES = {"__pycache__", "tests", "node_modules", ".git", ".venv", "data", "build", "dist", ".pytest_cache"}
SKIP_SUFFIXES = {".pyc", ".pyo", ".db", ".db-shm", ".db-wal", ".log", ".env", ".bak", ".jsonl"}   # .jsonl: swarm run output, never customer files (verify() rejects it too)
OWNER_ONLY = {Path("core/activation_server.py"), Path("core/release_stamp.py")}   # the licence service and the stamping tool stay with the owner
KEEP_PY = {Path("scripts/prosper_launcher.py")}             # the launcher must stay readable Python: it starts everything else
MIN_STRING = 80                                             # plain strings at least this long get encrypted


def log(msg: str) -> None:
    print(f"[build] {msg}", flush=True)


from core.release_stamp import WM_PLACEHOLDER, ledger as _ledger, make_wm, patch_wm  # noqa: E402


# --------------------------------------------------------------------------- 1. stage
def stage(out: Path) -> Path:
    dst = out / "prosper"
    if dst.exists():
        shutil.rmtree(dst)
    dst.mkdir(parents=True)

    def copy_tree(src: Path, to: Path) -> None:
        for p in sorted(src.rglob("*")):
            rel = p.relative_to(src)
            if any(part in SKIP_DIR_NAMES for part in rel.parts) or p.suffix in SKIP_SUFFIXES or p.name.startswith(".env"):
                continue
            if (Path(src.name) / rel) in OWNER_ONLY or (src.name == "core" and Path("core") / rel in OWNER_ONLY):
                continue
            if p.is_dir():
                continue
            t = to / rel
            t.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(p, t)

    for d in INCLUDE_DIRS:
        if (ROOT / d).is_dir():
            copy_tree(ROOT / d, dst / d)
    for f in INCLUDE_FILES:
        if (ROOT / f).is_file():
            shutil.copy2(ROOT / f, dst / f)
    rel_req = ROOT / "requirements-release.txt"                  # customers get the runtime packages only, saved under the usual name the launcher reads
    shutil.copy2(rel_req if rel_req.is_file() else ROOT / "requirements.txt", dst / "requirements.txt")
    # ui/dist is a symlink to the vite output; Windows checks symlinks out as plain files, so look at the real output folder too
    real = ROOT / "prosper-ui-src" / "artifacts" / "prosper-ui" / "dist" / "public"
    ui = next((c for c in (real, ROOT / "ui" / "dist") if (c.is_dir() and (c / "index.html").is_file())), None)
    if ui is None:
        seen = [str(p.relative_to(ROOT)) for p in (real.parent, real) if p.exists()]
        raise SystemExit(f"web interface build not found (looked in {real}); present: {seen or 'nothing'}. Build it first: pnpm run build")
    if not (ui / "index.html").is_file():
        raise SystemExit("the web interface is not built: run `pnpm build` in prosper-ui-src/artifacts/prosper-ui first (see Docs/RELEASE-BUILD.md)")
    copy_tree(ui, dst / "ui" / "dist")
    copy_tree(ROOT / "assets" / "brand", dst / "assets" / "brand")
    for name in ("prosper_launcher.py",):
        (dst / "scripts").mkdir(exist_ok=True)
        shutil.copy2(ROOT / "scripts" / name, dst / "scripts" / name)
    for sub in ("linux", "windows", "macos"):
        copy_tree(ROOT / "scripts" / sub, dst / "scripts" / sub)
    (dst / "core" / "_wm.py").write_text(f'WM = "{WM_PLACEHOLDER}"\n', encoding="utf-8")
    for d in ("data", "data/uploads", "data/conductor", "data/memory"):
        (dst / d).mkdir(parents=True, exist_ok=True)
    log(f"staged {sum(1 for _ in dst.rglob('*') if _.is_file())} files")
    return dst


# --------------------------------------------------------------------------- 2. strip + encrypt strings
def _keystream(key: bytes, n: int) -> bytes:
    out = bytearray()
    i = 0
    while len(out) < n:
        out += hashlib.sha256(key + i.to_bytes(8, "big")).digest()
        i += 1
    return bytes(out[:n])


def encrypt_str(s: str, key: bytes) -> str:
    raw = zlib.compress(s.encode("utf-8"), 9)
    ks = _keystream(key + hashlib.sha256(raw[:8]).digest()[:8], len(raw))   # salted by the first bytes so equal strings differ per length only
    return base64.b85encode(raw[:8] + bytes(a ^ b for a, b in zip(raw[8:], ks[8:]))).decode("ascii")


class _Rewriter(ast.NodeTransformer):
    def __init__(self, key: bytes):
        self.key = key
        self.count = 0
        self.ident = 0

    def _drop_docstring(self, node):
        b = node.body
        if b and isinstance(b[0], ast.Expr) and isinstance(b[0].value, ast.Constant) and isinstance(b[0].value.value, str):
            node.body = b[1:] or [ast.Pass()]

    def visit_Module(self, node):
        self._drop_docstring(node)
        return self.generic_visit(node)

    def visit_FunctionDef(self, node):
        self._drop_docstring(node)
        return self.generic_visit(node)

    visit_AsyncFunctionDef = visit_FunctionDef

    def visit_ClassDef(self, node):
        self._drop_docstring(node)
        return self.generic_visit(node)

    def visit_JoinedStr(self, node):
        """f-string -> ''.join([...format(...)...]). Plain calls compile everywhere (the nested-quote f-strings that ast.unparse writes do not),
        and the literal parts go through visit_Constant, so long prompt text inside an f-string is encrypted too."""
        parts = []
        for v in node.values:
            if isinstance(v, ast.Constant):
                parts.append(self.visit_Constant(v))
                continue
            expr = self.visit(v.value)
            conv = {115: "str", 114: "repr", 97: "ascii"}.get(v.conversion)
            if conv:
                expr = ast.Call(func=ast.Name(conv, ast.Load()), args=[expr], keywords=[])
            args = [expr]
            if v.format_spec is not None:
                args.append(self.visit_JoinedStr(v.format_spec))
            parts.append(ast.Call(func=ast.Name("format", ast.Load()), args=args, keywords=[]))
        if not parts:
            return ast.copy_location(ast.Constant(""), node)
        call = ast.Call(func=ast.Attribute(ast.Constant(""), "join", ast.Load()), args=[ast.List(parts, ast.Load())], keywords=[])
        return ast.copy_location(call, node)

    def visit_Call(self, node):
        """`(a or {}).items()` crashes Cython's dict-iteration optimiser: pass the operand through an identity helper first."""
        node = self.generic_visit(node)
        f = node.func
        if isinstance(f, ast.Attribute) and f.attr in ("items", "values", "keys") and isinstance(f.value, ast.BoolOp):
            self.ident += 1
            f.value = ast.Call(func=ast.Name("_pz_i", ast.Load()), args=[f.value], keywords=[])
        return node

    def visit_ImportFrom(self, node):
        return node

    def visit_Constant(self, node):
        if isinstance(node.value, str) and len(node.value) >= MIN_STRING and "\x00" not in node.value:
            self.count += 1
            return ast.copy_location(ast.Call(func=ast.Name("_pz_d", ast.Load()), args=[ast.Constant(encrypt_str(node.value, self.key))], keywords=[]), node)
        return node

    def visit_Dict(self, node):
        return self.generic_visit(node)


def rewrite_file(path: Path, key: bytes) -> int:
    src = path.read_text(encoding="utf-8")
    try:
        tree = ast.parse(src)
    except SyntaxError as e:
        raise SystemExit(f"cannot parse {path}: {e}")
    rw = _Rewriter(key)
    tree = rw.visit(tree)
    ast.fix_missing_locations(tree)
    body = ast.unparse(tree)
    names = (["_pz_d"] if rw.count else []) + (["_pz_i"] if rw.ident else [])
    if names:
        lines = body.splitlines()
        i = 0
        while i < len(lines) and lines[i].startswith("from __future__ import"):
            i += 1                                                   # `from __future__` must stay first
        lines.insert(i, "from _pz import " + ", ".join(names))
        body = "\n".join(lines)
    path.write_text(body + "\n", encoding="utf-8")
    return rw.count + rw.ident


def write_pz(dst: Path, key: bytes) -> None:
    (dst / "_pz.py").write_text(f'''import base64, hashlib, zlib
_K = {key!r}
_C = {{}}
def _ks(key, n):
    out = bytearray(); i = 0
    while len(out) < n:
        out += hashlib.sha256(key + i.to_bytes(8, "big")).digest(); i += 1
    return bytes(out[:n])
def _pz_i(x):
    return x
def _pz_d(blob):
    v = _C.get(blob)
    if v is None:
        raw = base64.b85decode(blob)
        head, body = raw[:8], raw[8:]
        ks = _ks(_K + hashlib.sha256(head).digest()[:8], len(raw))[8:]
        v = _C[blob] = zlib.decompress(head + bytes(a ^ b for a, b in zip(body, ks))).decode("utf-8")
    return v
''', encoding="utf-8")


def strip_all(dst: Path, key: bytes) -> None:
    files = [p for p in dst.rglob("*.py") if p.relative_to(dst) not in KEEP_PY and "scripts" not in p.relative_to(dst).parts[:1]]
    total = 0
    for p in files:
        total += rewrite_file(p, key)
    write_pz(dst, key)
    log(f"rewrote {len(files)} files, encrypted {total} long strings")


# --------------------------------------------------------------------------- 3. pak the template content
def make_pak(dst: Path, key: bytes) -> None:
    from core.protected_assets import pack_dir
    seeds = dst / "conductor" / "skill_seeds"
    if not seeds.is_dir():
        log("no skill_seeds to pack")
        return
    keep = [p for p in seeds.rglob("*.py")]                   # the seed build helpers are code: they are compiled like the rest
    stash = {p: p.read_bytes() for p in keep}
    for p in keep:
        p.unlink()
    n = pack_dir(seeds, dst / "conductor" / "seeds.pak", key)
    shutil.rmtree(seeds)
    seeds.mkdir()
    for p, b in stash.items():
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(b)
    log(f"packed {n} template files into conductor/seeds.pak")


# --------------------------------------------------------------------------- 4. compile
def _compile_one(dst: Path, p: Path, jobs: int) -> Optional[str]:
    """Compile a single module in its own setup() run, so one file's Cython quirk never takes the other
    415 down with it. Returns an error string on failure, else None."""
    from Cython.Build import cythonize
    from setuptools import Extension, setup
    rel = p.relative_to(dst)
    name = ".".join(rel.with_suffix("").parts)
    cwd = os.getcwd()
    os.chdir(dst)
    try:
        ext = cythonize([Extension(name, [str(rel)])], language_level=3, quiet=True,
                         compiler_directives={"embedsignature": False, "annotation_typing": False, "binding": True}, force=True)
        setup(script_args=["build_ext", "--inplace", "-q", "--build-temp", f"build/tmp-{name}"], ext_modules=ext, package_dir={"": "."})
        return None
    except SystemExit as e:
        return str(e)
    except Exception as e:
        return f"{type(e).__name__}: {e}"
    finally:
        os.chdir(cwd)
        shutil.rmtree(dst / "build" / f"tmp-{name}", ignore_errors=True)   # keep disk use flat: the .o files are not needed once the .so exists
        for c in (dst / rel.with_suffix(".c"), dst / rel.with_suffix(".cpp")):
            c.unlink(missing_ok=True)


def has_pydantic_methods(p: Path) -> bool:
    """A pydantic model with its own methods cannot be compiled: Cython turns the methods into non-function objects and pydantic
    then reads them as fields. Such modules (data models, not logic) ship as stripped source instead."""
    try:
        tree = ast.parse(p.read_text(encoding="utf-8"))
    except (SyntaxError, UnicodeDecodeError):
        return False
    for n in ast.walk(tree):
        if isinstance(n, ast.ClassDef) and any((isinstance(b, ast.Name) and b.id in ("BaseModel", "BaseSettings")) or (isinstance(b, ast.Attribute) and b.attr in ("BaseModel", "BaseSettings")) for b in n.bases):
            if any(isinstance(x, (ast.FunctionDef, ast.AsyncFunctionDef)) for x in n.body):
                return True
    return False


def compile_all(dst: Path, jobs: int) -> list[str]:
    """Cython-compiles every module one at a time (parallelised across processes) and deletes the .py source
    of each one that succeeds. A module that fails to compile is left as plain .py and reported, rather than
    aborting the whole release; the build only fails outright if nothing at all compiled."""
    from concurrent.futures import ProcessPoolExecutor, as_completed
    targets = [p for p in sorted(dst.rglob("*.py")) if p.relative_to(dst) not in KEEP_PY and p.relative_to(dst).parts[0] != "scripts"]
    models = [p for p in targets if has_pydantic_methods(p) or "vendor" in p.relative_to(dst).parts]   # third-party code under vendor/ is not ours to compile
    targets = [p for p in targets if p not in models]
    log(f"{len(models)} pydantic model modules stay as source (pydantic models with methods, vendored third-party code)")
    log(f"compiling {len(targets)} modules with {jobs} parallel jobs (several minutes)")
    failed: list[str] = [str(p.relative_to(dst)) for p in models]
    ok = 0
    with ProcessPoolExecutor(max_workers=max(1, jobs)) as pool:
        futs = {pool.submit(_compile_one, dst, p, jobs): p for p in targets}
        for fut in as_completed(futs):
            p = futs[fut]
            err = fut.result()
            if err is None:
                ok += 1
                p.unlink()
            else:
                failed.append(str(p.relative_to(dst)))
                log(f"  kept as source (did not compile): {p.relative_to(dst)}")
    for p in list(dst.rglob("*.c")) + list(dst.rglob("*.cpp")):
        p.unlink()
    shutil.rmtree(dst / "build", ignore_errors=True)
    log(f"compiled {ok}/{len(targets)} modules; {len(failed)} kept as plain source")
    if ok == 0 and targets:
        raise SystemExit("nothing compiled; aborting release build")
    return failed


# --------------------------------------------------------------------------- 5. mark, 6. verify, 7. zip
def mark(dst: Path, version: str, customer: str, content_key_id: str, uncompiled: list[str], out: Optional[Path] = None) -> dict:
    (dst / "RELEASE").write_text("release build: the developer licence bypass is disabled\n")
    wm = ""
    if customer:
        wm = make_wm(customer)
        mods = list((dst / "core").glob("_wm*.so")) + list((dst / "core").glob("_wm*.pyd"))
        if not mods:
            raise SystemExit("the watermark module did not compile")
        mods[0].write_bytes(patch_wm(mods[0].read_bytes(), wm))
        if out is not None:
            _ledger(out / "watermarks.jsonl", customer, wm)
    manifest = {"version": version, "built": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "python": f"{sys.version_info.major}.{sys.version_info.minor}",
                "platform": sys.platform, "machine": platform.machine(), "content_key_id": content_key_id, "uncompiled_modules": sorted(u.replace("\\", "/") for u in uncompiled)}
    (dst / "BUILD.json").write_text(json.dumps(manifest, indent=1))        # no customer data here: the mark lives only inside the compiled code
    return manifest


def verify(dst: Path, compiled: bool, uncompiled: Optional[list[str]] = None) -> None:
    if compiled:
        allowed = {u.replace("\\", "/") for u in (uncompiled or [])}
        left = [str(p.relative_to(dst)) for p in dst.rglob("*.py") if p.relative_to(dst) not in KEEP_PY and p.relative_to(dst).parts[0] != "scripts"
                and p.relative_to(dst).as_posix() not in allowed]
        if left:
            raise SystemExit(f"source left in the release: {left[:5]} (+{max(0, len(left) - 5)} more)")
        if not list(dst.rglob("*.so")) and not list(dst.rglob("*.pyd")):
            raise SystemExit("no compiled modules found")
    junk = [str(p.relative_to(dst)) for p in dst.rglob("*") if p.is_file() and (p.suffix in (".pyc", ".db", ".log", ".jsonl") or "__pycache__" in p.parts)]
    if junk:
        raise SystemExit(f"runtime leftovers in the release (was it booted before packaging?): {junk[:5]} (+{max(0, len(junk) - 5)} more)")
    for bad in (".env", "data/.master_key"):
        if (dst / bad).exists():
            raise SystemExit(f"{bad} must not be in a release")
    for p in dst.rglob("*"):
        if p.is_file() and p.stat().st_size < 400_000 and p.suffix in (".pem", ".key", ".txt", ".json", ".md", ".yml", ".yaml", ".env"):
            if b"PRIVATE KEY" in p.read_bytes()[:400_000]:
                raise SystemExit(f"{p.relative_to(dst)} contains a private key")
    log("verify ok")


def zip_release(out: Path, dst: Path, version: str) -> Path:
    import zipfile
    tag = f"{version}-{sys.platform}-{platform.machine().lower()}-cp{sys.version_info.major}{sys.version_info.minor}"
    z = out / f"prosper-{tag}.zip"
    z.unlink(missing_ok=True)
    n = 0
    with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for p in sorted(dst.rglob("*")):
            if p.is_dir() or "__pycache__" in p.parts or p.suffix in (".pyc", ".db", ".log", ".jsonl", ".part"):
                continue
            info = zipfile.ZipInfo.from_file(p, Path("prosper") / p.relative_to(dst))
            info.compress_type = zipfile.ZIP_DEFLATED
            zf.writestr(info, p.read_bytes())
            n += 1
    digest = hashlib.sha256(z.read_bytes()).hexdigest()
    (out / (z.name + ".sha256")).write_text(f"{digest}  {z.name}\n")
    log(f"{z.name}  {n} files  {z.stat().st_size / 1e6:.1f} MB  sha256 {digest[:16]}…")
    return z


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default=str(ROOT / "build" / "release"))
    ap.add_argument("--version", default=os.getenv("PROSPER_VERSION", "0.1.0"))
    ap.add_argument("--customer", default="")
    ap.add_argument("--jobs", type=int, default=os.cpu_count() or 2)
    ap.add_argument("--no-compile", action="store_true")
    ap.add_argument("--no-pak", action="store_true")
    ap.add_argument("--no-zip", action="store_true")
    ap.add_argument("--content-key-file", default=os.getenv("PROSPER_CONTENT_KEY_PATH", ""), help="the owner's 32-byte content key (created if missing); never inside the repository")
    a = ap.parse_args()
    out = Path(a.out).resolve()
    if ROOT.parent.parent in out.parents and "build" not in out.parts:
        raise SystemExit("choose an output folder outside the repository, or one named build")
    out.mkdir(parents=True, exist_ok=True)

    from core.protected_assets import load_or_create_content_key, key_id
    ck = load_or_create_content_key(Path(a.content_key_file)) if a.content_key_file else secrets.token_bytes(32)
    if not a.content_key_file:
        log("no --content-key-file: using a one-off content key, so this build's templates can only be opened by this key (test builds only)")
    dst = stage(out)
    str_key = secrets.token_bytes(32)
    if not a.no_compile:
        strip_all(dst, str_key)
    if not a.no_pak:
        make_pak(dst, ck)
    if not a.no_compile:
        uncompiled = compile_all(dst, a.jobs)
    else:
        uncompiled = []
    manifest = mark(dst, a.version, a.customer, key_id(ck), uncompiled, out)
    verify(dst, compiled=not a.no_compile, uncompiled=uncompiled)
    log(f"release staged at {dst}")
    if not a.no_zip:
        z = zip_release(out, dst, a.version)
        print(str(z))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())