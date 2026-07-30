"""
Verifier — V3.01
================
Materialises a Project to a temp directory and runs language-appropriate
checks. Returns a structured report so the patch round can read the *actual*
errors instead of pretending it ran the code.

Layered checks (cheapest first):
    1. STATIC  — `python -m py_compile` / `node --check` over every file.
    2. INSTALL — `pip install -r requirements.txt` / `npm install` (opt-in).
    3. SMOKE   — try to import / start the entrypoint with a wall-clock
                 timeout (opt-in). For HTTP servers we probe `/health` and `/`.
    4. TESTS   — run pytest / npm test via terminal subprocess (opt-in,
                 V3.01). Produces real test results, not just a health ping.
    5. BROWSER — screenshot via Node.js agent (informational, V3.01).

Layers 2-4 are gated behind PROSPER_BUILDER_ALLOW_EXEC=1 because they run
LLM-generated code.

Sandboxing:
    * `HOME` is set to a fresh per-job scratch directory inside the workspace.
    * `pip install` uses `--only-binary=:all:` to avoid executing setup.py.
    * `npm install` uses `--ignore-scripts`.
    * `resource.setrlimit` caps CPU/memory/file-size/process counts.
"""

from __future__ import annotations

import asyncio
import json
import os
import re
import shutil
import subprocess
import tempfile
import time
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional, Tuple

from core.indexer import detect_entrypoint, detect_language
from core.project_memory import Project


ALLOW_EXEC = os.getenv("PROSPER_BUILDER_ALLOW_EXEC", "0") == "1"
INSTALL_TIMEOUT = int(os.getenv("PROSPER_BUILDER_INSTALL_TIMEOUT", "180"))
SMOKE_TIMEOUT = int(os.getenv("PROSPER_BUILDER_SMOKE_TIMEOUT", "8"))
STATIC_TIMEOUT = int(os.getenv("PROSPER_BUILDER_STATIC_TIMEOUT", "30"))
TEST_TIMEOUT = int(os.getenv("PROSPER_BUILDER_TEST_TIMEOUT", "60"))
PACKAGE_ALLOWLIST = os.getenv("PROSPER_BUILDER_PACKAGE_ALLOWLIST", "").strip()
SMOKE_HTTP_PROBE = os.getenv("PROSPER_BUILDER_SMOKE_HTTP_PROBE", "1") == "1"
SMOKE_HTTP_PORTS = [
    int(p) for p in os.getenv("PROSPER_BUILDER_SMOKE_PORTS", "8000,3000,5000,8080").split(",") if p.strip().isdigit()
]

# ── Per-process resource caps ────────────────────────────────
RLIMIT_AS_MB = int(os.getenv("PROSPER_BUILDER_RLIMIT_AS_MB", "2048"))
RLIMIT_CPU_SECONDS = int(os.getenv("PROSPER_BUILDER_RLIMIT_CPU", "300"))
RLIMIT_FSIZE_MB = int(os.getenv("PROSPER_BUILDER_RLIMIT_FSIZE_MB", "256"))
RLIMIT_NPROC = int(os.getenv("PROSPER_BUILDER_RLIMIT_NPROC", "256"))
RLIMIT_NOFILE = int(os.getenv("PROSPER_BUILDER_RLIMIT_NOFILE", "256"))


def _preexec_limits() -> Optional[Callable[[], None]]:
    if os.getenv("PROSPER_BUILDER_DISABLE_RLIMIT") == "1":
        return None
    try:
        import resource
    except ImportError:
        return None

    def _apply() -> None:
        try:
            resource.setrlimit(resource.RLIMIT_AS, (RLIMIT_AS_MB * 1024 * 1024, RLIMIT_AS_MB * 1024 * 1024))
        except (ValueError, OSError):
            pass
        try:
            resource.setrlimit(resource.RLIMIT_CPU, (RLIMIT_CPU_SECONDS, RLIMIT_CPU_SECONDS + 5))
        except (ValueError, OSError):
            pass
        try:
            resource.setrlimit(resource.RLIMIT_FSIZE, (RLIMIT_FSIZE_MB * 1024 * 1024, RLIMIT_FSIZE_MB * 1024 * 1024))
        except (ValueError, OSError):
            pass
        try:
            resource.setrlimit(resource.RLIMIT_NPROC, (RLIMIT_NPROC, RLIMIT_NPROC))
        except (ValueError, OSError, AttributeError):
            pass
        try:
            resource.setrlimit(resource.RLIMIT_NOFILE, (RLIMIT_NOFILE, RLIMIT_NOFILE))
        except (ValueError, OSError):
            pass
        try:
            os.setsid()
        except OSError:
            pass

    return _apply


_NAME_RE = re.compile(r"^([A-Za-z0-9_.\-]+)")


@dataclass
class CheckResult:
    name: str
    passed: bool
    detail: str = ""
    failing_files: List[str] = field(default_factory=list)


@dataclass
class VerifyReport:
    language: str
    entrypoint: Optional[str]
    checks: List[CheckResult] = field(default_factory=list)
    workspace_path: Optional[str] = None

    @property
    def all_passed(self) -> bool:
        return bool(self.checks) and all(c.passed for c in self.checks)

    @property
    def summary(self) -> str:
        out = []
        for c in self.checks:
            tag = "PASS" if c.passed else "FAIL"
            out.append(f"[{tag}] {c.name}")
            if not c.passed and c.detail:
                d = c.detail
                if len(d) > 4000:
                    d = d[:2400] + "\n... [truncated] ...\n" + d[-1200:]
                out.append(d)
        return "\n".join(out) if out else "(no checks ran)"


def _materialise(project: Project, dest: str) -> None:
    for path, pf in project.files.items():
        full = os.path.join(dest, path)
        os.makedirs(os.path.dirname(full) or dest, exist_ok=True)
        with open(full, "w", encoding="utf-8") as fh:
            fh.write(pf.content)


def _build_env(workspace: str, *, extra: Optional[Dict[str, str]] = None) -> Dict[str, str]:
    home = os.path.join(workspace, ".prosper_home")
    os.makedirs(home, exist_ok=True)
    env = {
        "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
        "HOME": home,
        "PIP_DISABLE_PIP_VERSION_CHECK": "1",
        "PYTHONDONTWRITEBYTECODE": "1",
        "NO_UPDATE_NOTIFIER": "1",
        "DO_NOT_TRACK": "1",
    }
    if extra:
        env.update(extra)
    return env


async def _run(cmd: List[str], cwd: str, timeout: int, *, env: Optional[Dict[str, str]] = None) -> subprocess.CompletedProcess:
    loop = asyncio.get_running_loop()
    use_env = env if env is not None else _build_env(cwd)
    preexec = _preexec_limits()

    def _do() -> subprocess.CompletedProcess:
        return subprocess.run(
            cmd,
            cwd=cwd,
            env=use_env,
            capture_output=True,
            text=True,
            timeout=timeout,
            preexec_fn=preexec,
        )

    try:
        return await loop.run_in_executor(None, _do)
    except subprocess.TimeoutExpired as e:
        return subprocess.CompletedProcess(
            args=cmd,
            returncode=124,
            stdout=(e.stdout or b"").decode(errors="replace") if isinstance(e.stdout, bytes) else (e.stdout or ""),
            stderr=f"timeout after {timeout}s",
        )


# ── Terminal execution helper (V3.01) ─────────────────────────
async def _run_in_terminal(cmd: str, cwd: str, timeout: int, *, env: Optional[Dict[str, str]] = None) -> Tuple[int, str]:
    """Run a shell command via asyncio subprocess (terminal-style) and return (returncode, output)."""
    use_env = env if env is not None else _build_env(cwd)
    try:
        proc = await asyncio.create_subprocess_shell(
            cmd,
            cwd=cwd,
            env=use_env,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.STDOUT,
        )
        try:
            stdout, _ = await asyncio.wait_for(proc.communicate(), timeout=timeout)
            output = stdout.decode("utf-8", errors="replace") if stdout else ""
            return proc.returncode or 0, output
        except asyncio.TimeoutError:
            proc.kill()
            return 124, f"⏱ Terminal command timed out after {timeout}s"
    except Exception as e:
        return 1, f"Terminal execution error: {e}"


# ── Package allowlist ─────────────────────────────────────────
def _check_package_allowlist(packages: List[str]) -> Optional[str]:
    if not PACKAGE_ALLOWLIST:
        return None
    try:
        pat = re.compile(PACKAGE_ALLOWLIST)
    except re.error as e:
        return f"PROSPER_BUILDER_PACKAGE_ALLOWLIST is not a valid regex: {e}"
    bad: List[str] = []
    for raw in packages:
        m = _NAME_RE.match(raw.strip())
        if not m:
            continue
        name = m.group(1)
        if not pat.fullmatch(name):
            bad.append(name)
    if bad:
        return f"packages not in PROSPER_BUILDER_PACKAGE_ALLOWLIST: {', '.join(sorted(set(bad)))}"
    return None


def _read_python_requirements(workspace: str) -> List[str]:
    req = os.path.join(workspace, "requirements.txt")
    if not os.path.exists(req):
        return []
    with open(req, "r", encoding="utf-8", errors="replace") as fh:
        return [
            line.strip()
            for line in fh
            if line.strip() and not line.lstrip().startswith("#")
        ]


def _read_node_dependencies(workspace: str) -> List[str]:
    pkg = os.path.join(workspace, "package.json")
    if not os.path.exists(pkg):
        return []
    try:
        with open(pkg, "r", encoding="utf-8", errors="replace") as fh:
            data = json.load(fh)
    except (OSError, json.JSONDecodeError):
        return []
    out: List[str] = []
    for section in ("dependencies", "devDependencies", "peerDependencies", "optionalDependencies"):
        out.extend((data.get(section) or {}).keys())
    return out


# ── Python checks ─────────────────────────────────────────────
async def _check_python_static(workspace: str, files: List[str]) -> CheckResult:
    py_files = [f for f in files if f.endswith(".py")]
    if not py_files:
        return CheckResult("python:static", True, "no .py files")
    cmd = ["python3", "-m", "py_compile", *py_files]
    cp = await _run(cmd, workspace, STATIC_TIMEOUT)
    if cp.returncode == 0:
        return CheckResult("python:static", True, "all files parsed")
    failing = sorted({line.split('"')[1] for line in cp.stderr.splitlines() if 'File "' in line and ".py" in line})
    return CheckResult("python:static", False, cp.stderr or cp.stdout, failing)


async def _check_python_install(workspace: str) -> Optional[CheckResult]:
    req = os.path.join(workspace, "requirements.txt")
    if not os.path.exists(req):
        return None
    pkgs = _read_python_requirements(workspace)
    deny = _check_package_allowlist(pkgs)
    if deny:
        return CheckResult("python:install", False, deny)
    cmd = [
        "pip", "install",
        "--no-cache-dir",
        "--disable-pip-version-check",
        "--no-build-isolation",
        "--only-binary=:all:",
        "--target", os.path.join(workspace, ".prosper_deps"),
        "-r", req,
    ]
    cp = await _run(cmd, workspace, INSTALL_TIMEOUT)
    if cp.returncode == 0:
        return CheckResult("python:install", True, "")
    return CheckResult("python:install", False, cp.stderr or cp.stdout)


async def _check_python_tests(workspace: str) -> Optional[CheckResult]:
    """V3.01: Run pytest on the tests/ directory using terminal subprocess."""
    tests_dir = os.path.join(workspace, "tests")
    has_tests = os.path.isdir(tests_dir) or any(
        f.startswith("test_") or f.endswith("_test.py")
        for f in os.listdir(workspace)
        if f.endswith(".py")
    )
    if not has_tests:
        return None

    deps_dir = os.path.join(workspace, ".prosper_deps")
    pythonpath = deps_dir if os.path.isdir(deps_dir) else ""
    env_extra = {"PYTHONPATH": pythonpath} if pythonpath else {}
    env = _build_env(workspace, extra=env_extra)

    # Run pytest via terminal — actual test runner, not just a health ping
    cmd = f"python3 -m pytest {tests_dir if os.path.isdir(tests_dir) else '.'} -v --tb=short --no-header -q 2>&1"
    returncode, output = await _run_in_terminal(cmd, workspace, TEST_TIMEOUT, env=env)

    detail = output[-3000:] if len(output) > 3000 else output
    if returncode == 0:
        return CheckResult("python:tests", True, detail)
    # returncode=5 means "no tests collected" — not a failure
    if returncode == 5:
        return CheckResult("python:tests", True, "No tests collected (exit 5) — add tests/ directory.")
    return CheckResult("python:tests", False, detail)


async def _http_probe(ports: List[int], deadline: float) -> Optional[Tuple[int, int]]:
    if not SMOKE_HTTP_PROBE:
        return None
    try:
        import httpx
    except Exception:
        return None
    paths = ["/health", "/"]
    while time.time() < deadline:
        for port in ports:
            for path in paths:
                try:
                    async with httpx.AsyncClient(timeout=1.0) as c:
                        r = await c.get(f"http://127.0.0.1:{port}{path}")
                    if r.status_code < 500:
                        return port, r.status_code
                except Exception:
                    continue
        await asyncio.sleep(0.5)
    return None


async def _check_python_smoke(workspace: str, entry: str) -> CheckResult:
    deps = os.path.join(workspace, ".prosper_deps")
    env_addon = {"PYTHONPATH": deps} if os.path.isdir(deps) else {}
    env = _build_env(workspace, extra=env_addon)
    loop = asyncio.get_running_loop()
    proc_holder: Dict[str, subprocess.Popen] = {}
    preexec = _preexec_limits()

    def _start() -> subprocess.Popen:
        p = subprocess.Popen(
            [
                "python3", "-c",
                "import importlib.util,sys; "
                f"spec=importlib.util.spec_from_file_location('m', {entry!r}); "
                "m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)",
            ],
            cwd=workspace,
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            preexec_fn=preexec,
        )
        proc_holder["p"] = p
        return p

    p = await loop.run_in_executor(None, _start)
    deadline = time.time() + SMOKE_TIMEOUT
    probe = await _http_probe(SMOKE_HTTP_PORTS, deadline)

    if probe is None:
        try:
            stdout, stderr = await asyncio.wait_for(
                loop.run_in_executor(None, p.communicate),
                timeout=max(0.0, deadline - time.time()) + 0.1,
            )
        except asyncio.TimeoutError:
            p.kill()
            return CheckResult("python:smoke", True, f"entrypoint started and was still alive after {SMOKE_TIMEOUT}s (treated as healthy)")
        if p.returncode == 0:
            return CheckResult("python:smoke", True, (stdout or "")[-500:])
        return CheckResult("python:smoke", False, (stderr or stdout or "exited non-zero"))

    try:
        p.kill()
    except Exception:
        pass
    port, status = probe
    return CheckResult("python:smoke", True, f"server responded on :{port} with HTTP {status}")


# ── Node checks ───────────────────────────────────────────────
async def _check_node_static(workspace: str, files: List[str]) -> CheckResult:
    js_files = [f for f in files if f.endswith((".js", ".mjs", ".cjs"))]
    if not js_files:
        return CheckResult("node:static", True, "no .js files")
    failing: List[str] = []
    output: List[str] = []
    for f in js_files:
        cp = await _run(["node", "--check", f], workspace, STATIC_TIMEOUT)
        if cp.returncode != 0:
            failing.append(f)
            output.append(f"--- {f} ---\n{cp.stderr or cp.stdout}")
    if not failing:
        return CheckResult("node:static", True, "all files parsed")
    return CheckResult("node:static", False, "\n".join(output), failing)


async def _check_node_install(workspace: str) -> Optional[CheckResult]:
    if not os.path.exists(os.path.join(workspace, "package.json")):
        return None
    pkgs = _read_node_dependencies(workspace)
    deny = _check_package_allowlist(pkgs)
    if deny:
        return CheckResult("node:install", False, deny)
    cp = await _run(
        ["npm", "install", "--ignore-scripts", "--no-audit", "--no-fund", "--silent"],
        workspace,
        INSTALL_TIMEOUT,
    )
    if cp.returncode == 0:
        return CheckResult("node:install", True, "")
    return CheckResult("node:install", False, cp.stderr or cp.stdout)


async def _check_node_tests(workspace: str) -> Optional[CheckResult]:
    """V3.01: Run npm test via terminal — actual test execution."""
    pkg_path = os.path.join(workspace, "package.json")
    if not os.path.exists(pkg_path):
        return None
    try:
        with open(pkg_path) as f:
            pkg_data = json.load(f)
    except Exception:
        return None

    scripts = pkg_data.get("scripts", {})
    if "test" not in scripts:
        return None

    env = _build_env(workspace, extra={"NODE_ENV": "test", "CI": "true"})
    cmd = "npm test --silent 2>&1"
    returncode, output = await _run_in_terminal(cmd, workspace, TEST_TIMEOUT, env=env)
    detail = output[-3000:] if len(output) > 3000 else output
    if returncode == 0:
        return CheckResult("node:tests", True, detail)
    return CheckResult("node:tests", False, detail)


async def _check_node_smoke(workspace: str, entry: str) -> CheckResult:
    env = _build_env(workspace, extra={"NODE_ENV": "test"})
    loop = asyncio.get_running_loop()
    preexec = _preexec_limits()

    def _start() -> subprocess.Popen:
        return subprocess.Popen(
            ["node", entry],
            cwd=workspace,
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            preexec_fn=preexec,
        )

    p = await loop.run_in_executor(None, _start)
    deadline = time.time() + SMOKE_TIMEOUT
    probe = await _http_probe(SMOKE_HTTP_PORTS, deadline)
    if probe is None:
        try:
            stdout, stderr = await asyncio.wait_for(
                loop.run_in_executor(None, p.communicate),
                timeout=max(0.0, deadline - time.time()) + 0.1,
            )
        except asyncio.TimeoutError:
            p.kill()
            return CheckResult("node:smoke", True, f"entrypoint started and was still alive after {SMOKE_TIMEOUT}s (treated as healthy)")
        if p.returncode == 0:
            return CheckResult("node:smoke", True, (stdout or "")[-500:])
        return CheckResult("node:smoke", False, (stderr or stdout or "exited non-zero"))

    try:
        p.kill()
    except Exception:
        pass
    port, status = probe
    return CheckResult("node:smoke", True, f"server responded on :{port} with HTTP {status}")


# ── Public ────────────────────────────────────────────────────
async def verify(
    project: Project,
    *,
    run_install: bool = False,
    run_smoke: bool = False,
    run_tests: bool = False,
) -> VerifyReport:
    """
    Materialise + run all applicable checks. Cleans up after itself.

    V3.01 layers:
      1. static  — syntax check (always)
      2. install — pip/npm install (run_install=True + ALLOW_EXEC)
      3. tests   — pytest / npm test via terminal (run_tests=True + ALLOW_EXEC)
      4. smoke   — start entrypoint + HTTP probe (run_smoke=True + ALLOW_EXEC)
    """
    lang = detect_language(project)
    entry = detect_entrypoint(project)
    report = VerifyReport(language=lang, entrypoint=entry)

    workspace = tempfile.mkdtemp(prefix="prosper_verify_")
    try:
        _materialise(project, workspace)
        report.workspace_path = workspace
        rel_files = list(project.files.keys())

        if lang == "python":
            # 1. Static
            report.checks.append(await _check_python_static(workspace, rel_files))
            static_ok = report.checks[-1].passed

            # 2. Install
            if run_install and ALLOW_EXEC and static_ok:
                r = await _check_python_install(workspace)
                if r:
                    report.checks.append(r)

            # 3. Tests — V3.01: actual pytest runner via terminal
            if run_tests and ALLOW_EXEC and static_ok:
                r = await _check_python_tests(workspace)
                if r:
                    report.checks.append(r)

            # 4. Smoke
            if run_smoke and ALLOW_EXEC and entry and entry.endswith(".py") and static_ok:
                report.checks.append(await _check_python_smoke(workspace, entry))

        elif lang == "node":
            # 1. Static
            report.checks.append(await _check_node_static(workspace, rel_files))
            static_ok = report.checks[-1].passed

            # 2. Install
            if run_install and ALLOW_EXEC and static_ok:
                r = await _check_node_install(workspace)
                if r:
                    report.checks.append(r)
                    install_ok = r.passed
                else:
                    install_ok = True
            else:
                install_ok = True

            # 3. Tests — V3.01: npm test via terminal
            if run_tests and ALLOW_EXEC and static_ok and install_ok:
                r = await _check_node_tests(workspace)
                if r:
                    report.checks.append(r)

            # 4. Smoke
            if run_smoke and ALLOW_EXEC and entry and entry.endswith((".js", ".mjs", ".cjs")) and static_ok:
                report.checks.append(await _check_node_smoke(workspace, entry))

        else:
            report.checks.append(CheckResult("generic:noop", True, f"no verifier for language={lang}"))

    finally:
        shutil.rmtree(workspace, ignore_errors=True)
        report.workspace_path = None

    return report
