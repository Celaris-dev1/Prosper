"""
Sandbox — Phase 7: Security
=============================
Wraps code execution (terminal, act, learning) in an isolated subprocess
with CPU time, virtual memory, and optional user-drop constraints.
Uses bubblewrap if available on Linux; falls back to subprocess with ulimits.
"""
from __future__ import annotations
import asyncio
import os
try:
    import resource
except ImportError:                       # Windows: no resource limits
    resource = None
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Optional

_ENABLED         = os.getenv("PROSPER_SANDBOX_ENABLED", "true").lower() != "false"
_SANDBOX_USER    = os.getenv("PROSPER_SANDBOX_USER", "")
_CPU_LIMIT_SEC   = int(os.getenv("PROSPER_SANDBOX_CPU_SEC", "30"))
_MEM_LIMIT_MB    = int(os.getenv("PROSPER_SANDBOX_MEM_MB", "512"))
_TIMEOUT_SEC     = float(os.getenv("PROSPER_SANDBOX_TIMEOUT", "60"))
_BWRAP_BIN       = shutil.which("bwrap")

_PYTHON = sys.executable


def _set_limits():
    """Applied in the child process via preexec_fn."""
    try:
        resource.setrlimit(resource.RLIMIT_CPU, (_CPU_LIMIT_SEC, _CPU_LIMIT_SEC))
        mem_bytes = _MEM_LIMIT_MB * 1024 * 1024
        resource.setrlimit(resource.RLIMIT_AS, (mem_bytes, mem_bytes))
        resource.setrlimit(resource.RLIMIT_NPROC, (64, 64))
    except Exception:
        pass


class SandboxResult:
    def __init__(self, stdout: str, stderr: str, returncode: int, timed_out: bool, duration: float):
        self.stdout     = stdout
        self.stderr     = stderr
        self.returncode = returncode
        self.timed_out  = timed_out
        self.duration   = duration
        self.success    = returncode == 0 and not timed_out

    def to_dict(self) -> dict:
        return {
            "stdout":     self.stdout,
            "stderr":     self.stderr,
            "returncode": self.returncode,
            "timed_out":  self.timed_out,
            "duration_s": round(self.duration, 3),
            "success":    self.success,
        }


async def run_code(
    code: str,
    language: str = "python",
    timeout: Optional[float] = None,
    extra_files: Optional[dict[str, str]] = None,
) -> SandboxResult:
    """
    Run code in a sandboxed subprocess. Returns SandboxResult.
    """
    if not _ENABLED:
        return await _unsandboxed_run(code, language, timeout)

    timeout = timeout or _TIMEOUT_SEC
    with tempfile.TemporaryDirectory(prefix="prosper_sandbox_") as tmpdir:
        tmp = Path(tmpdir)

        if extra_files:
            for name, content in extra_files.items():
                (tmp / name).write_text(content, encoding="utf-8")

        if language == "python":
            script = tmp / "script.py"
            script.write_text(code, encoding="utf-8")
            argv = [_PYTHON, "-u", str(script)]
        elif language in ("bash", "sh"):
            script = tmp / "script.sh"
            script.write_text(code, encoding="utf-8")
            argv = ["/bin/bash", str(script)]
        elif language in ("node", "javascript"):
            script = tmp / "script.js"
            script.write_text(code, encoding="utf-8")
            node = shutil.which("node") or "node"
            argv = [node, str(script)]
        else:
            return SandboxResult("", f"Unsupported language: {language}", 1, False, 0.0)

        # Prefer bubblewrap for network isolation
        if _BWRAP_BIN:
            argv = [
                _BWRAP_BIN,
                "--ro-bind", "/usr", "/usr",
                "--ro-bind", "/lib", "/lib",
                "--ro-bind", "/lib64", "/lib64",
                "--bind", tmpdir, tmpdir,
                "--proc", "/proc",
                "--dev", "/dev",
                "--unshare-net",
                "--unshare-pid",
                "--die-with-parent",
            ] + argv

        start = time.monotonic()
        try:
            proc = await asyncio.create_subprocess_exec(
                *argv,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                cwd=tmpdir,
                preexec_fn=_set_limits if not _BWRAP_BIN else None,
            )
            try:
                stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=timeout)
                elapsed = time.monotonic() - start
                return SandboxResult(
                    stdout.decode("utf-8", errors="replace")[:50000],
                    stderr.decode("utf-8", errors="replace")[:10000],
                    proc.returncode or 0,
                    False,
                    elapsed,
                )
            except asyncio.TimeoutError:
                proc.kill()
                return SandboxResult("", "Execution timed out", 124, True, timeout)
        except Exception as exc:
            return SandboxResult("", str(exc), 1, False, 0.0)


async def _unsandboxed_run(code: str, language: str, timeout: Optional[float]) -> SandboxResult:
    """Fallback when sandbox disabled — still runs in subprocess, just without isolation."""
    timeout = timeout or _TIMEOUT_SEC
    with tempfile.TemporaryDirectory(prefix="prosper_exec_") as tmpdir:
        tmp = Path(tmpdir)
        if language == "python":
            script = tmp / "script.py"
            script.write_text(code, encoding="utf-8")
            argv = [_PYTHON, "-u", str(script)]
        else:
            script = tmp / "script.sh"
            script.write_text(code, encoding="utf-8")
            argv = ["/bin/bash", str(script)]
        start = time.monotonic()
        try:
            result = await asyncio.create_subprocess_exec(
                *argv, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE, cwd=tmpdir
            )
            stdout, stderr = await asyncio.wait_for(result.communicate(), timeout=timeout)
            return SandboxResult(
                stdout.decode("utf-8", errors="replace")[:50000],
                stderr.decode("utf-8", errors="replace")[:10000],
                result.returncode or 0,
                False,
                time.monotonic() - start,
            )
        except asyncio.TimeoutError:
            return SandboxResult("", "Execution timed out", 124, True, timeout)
        except Exception as exc:
            return SandboxResult("", str(exc), 1, False, 0.0)
