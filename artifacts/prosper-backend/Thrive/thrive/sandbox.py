"""Ephemeral hardened sandbox (design section 8, assessment 2.7).

Ephemeral container or microVM per run — never reused mutated
environments. Controls: read-only rootfs, tmpfs scratch with quota wiped
per run, dropped capabilities, non-root, memory/cpu/pids/wall-clock caps,
network OFF by default (per-goal opt-in allowlist is a checkpoint at goal
creation). Fixed result.json contract; results crystallize into memory.

Docker path used when a daemon is available; otherwise a hardened local
fallback (RLIMIT_* + scrubbed env + scratch dir) keeps the contract and
tests verifiable on machines without Docker. The fallback is documented
weaker isolation.
"""
from __future__ import annotations

import json
import os
import resource
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

from .ids import new_id


class SandboxLimitError(Exception):
    pass


class Sandbox:
    RESULT_CONTRACT = ("ok", "exit_code", "stdout_tail", "stderr_tail",
                       "artifacts", "duration_ms")

    def __init__(self, settings, store=None):
        self.settings = settings
        self.store = store
        self._runs_since_recycle = 0

    # -- limits ----------------------------------------------------------

    def resolve_limits(self, requested: dict | None) -> dict:
        s = self.settings
        req = requested or {}
        mem = min(int(req.get("memory_mb", s.sandbox_memory_mb)),
                  s.sandbox_system_ceiling_memory_mb)
        cpus = min(float(req.get("cpus", s.sandbox_cpus)),
                   s.sandbox_system_ceiling_cpus)
        tmo = min(int(req.get("timeout_seconds",
                               s.sandbox_timeout_seconds)),
                  s.sandbox_system_ceiling_timeout_s)
        disk = int(req.get("max_disk_mb", s.sandbox_max_disk_mb))
        network = bool(req.get("network", False))
        return {"memory_mb": mem, "cpus": cpus, "timeout_s": tmo,
                "disk_mb": disk, "network": network}

    # -- run ----------------------------------------------------------------

    def run(self, code: str, limits: dict | None = None,
            goal_ref: str = "") -> dict:
        lim = self.resolve_limits(limits)
        if lim["network"]:
            raise SandboxLimitError(
                "network access requires the one-time checkpoint at goal "
                "creation; not grantable per-run")
        run_id = new_id("sbx")
        started = time.time()
        if self._docker_available():
            result = self._run_docker(run_id, code, lim)
        else:
            result = self._run_local(run_id, code, lim)
        result["run_id"] = run_id
        result["goal_ref"] = goal_ref
        result["engine"] = "docker" if self._docker_available() else \
            "local-fallback"
        result["duration_ms"] = int((time.time() - started) * 1000)
        self._runs_since_recycle += 1
        return {k: result.get(k) for k in
                (*self.RESULT_CONTRACT, "run_id", "goal_ref", "engine")}

    def _docker_available(self) -> bool:
        try:
            r = subprocess.run(
                ["docker", "info", "--format", "{{.ServerVersion}}"],
                capture_output=True, timeout=5)
            return r.returncode == 0
        except (OSError, subprocess.TimeoutExpired):
            return False

    def _run_docker(self, run_id: str, code: str, lim: dict) -> dict:
        scratch = Path(tempfile.mkdtemp(prefix=f"thrive-{run_id}-"))
        (scratch / "main.py").write_text(code)
        # container runs as nobody (65534): inputs must be world-readable
        scratch.chmod(0o755)
        (scratch / "main.py").chmod(0o644)
        try:
            cmd = [
                "docker", "run", "--rm",
                "--name", f"thrive-{run_id}",
                "--network", "none",
                "--memory", f"{lim['memory_mb']}m",
                "--cpus", str(lim["cpus"]),
                "--pids-limit", "128",
                "--read-only",
                "--tmpfs", f"/scratch:size={lim['disk_mb']}m,mode=1777",
                "-w", "/scratch",
                "--cap-drop", "ALL", "--security-opt",
                "no-new-privileges",
                "--user", "65534:65534",
                "-v", f"{scratch}:/in:ro",
                "python:3.11-slim",
                "python3", "-c",
                "import shutil,sys; shutil.copy('/in/main.py',"
                "'/scratch/main.py'); exec(open('main.py').read())",
            ]
            p = subprocess.run(cmd, capture_output=True,
                               timeout=lim["timeout_s"], text=True)
            ok = p.returncode == 0
            artifacts = []
            for f in scratch.iterdir():
                if f.name != "main.py":
                    artifacts.append(f.name)
            return {"ok": ok, "exit_code": p.returncode,
                    "stdout_tail": p.stdout[-4000:],
                    "stderr_tail": p.stderr[-4000:],
                    "artifacts": artifacts}
        except subprocess.TimeoutExpired:
            return {"ok": False, "exit_code": -9,
                    "stdout_tail": "", "stderr_tail":
                        f"wall-clock limit {lim['timeout_s']}s hit",
                    "artifacts": []}
        finally:
            shutil.rmtree(scratch, ignore_errors=True)

    def _run_local(self, run_id: str, code: str, lim: dict) -> dict:
        """Hardened fallback. Weaker than container isolation (documented);
        enforces memory/CPU/file-size/no-env/network-off-at-code-level."""
        scratch = Path(tempfile.mkdtemp(prefix=f"thrive-{run_id}-"))
        script = scratch / "main.py"
        script.write_text(code)
        out_file = scratch / "_result.json"

        preexec = self._preexec_factory(lim)

        env = {
            "PATH": "/usr/bin:/bin",
            "HOME": str(scratch),
            "TMPDIR": str(scratch / "tmp"),
            "PYTHONDONTWRITEBYTECODE": "1",
        }
        (scratch / "tmp").mkdir()
        try:
            p = subprocess.run(
                ["/usr/bin/env", "-i",
                 f"PATH={env['PATH']}", f"HOME={env['HOME']}",
                 f"TMPDIR={env['TMPDIR']}",
                 "PYTHONDONTWRITEBYTECODE=1",
                 "python3", "-I", "-B", str(script)],
                capture_output=True, timeout=lim["timeout_s"], text=True,
                cwd=str(scratch), preexec_fn=preexec)
            ok = p.returncode == 0
        except subprocess.TimeoutExpired:
            ok = False
            p = None
        result = {
            "ok": ok,
            "exit_code": p.returncode if p else -9,
            "stdout_tail": (p.stdout[-4000:] if p else ""),
            "stderr_tail": ((p.stderr[-4000:] if p else "")
                            + ("" if p else
                               f"\nwall-clock limit "
                               f"{lim['timeout_s']}s hit")),
            "artifacts": sorted(f.name for f in scratch.iterdir()
                                if f.name not in
                                ("main.py", "_result.json")),
        }
        shutil.rmtree(scratch, ignore_errors=True)
        return result

    @staticmethod
    def _preexec_factory(lim: dict):
        def preexec():
            mem_bytes = lim["memory_mb"] * 1024 * 1024
            try:
                resource.setrlimit(resource.RLIMIT_AS,
                                   (mem_bytes, mem_bytes))
            except (ValueError, OSError):
                pass
            cpu = max(lim["timeout_s"], 1)
            try:
                resource.setrlimit(resource.RLIMIT_CPU, (cpu, cpu + 1))
            except (ValueError, OSError):
                pass
            try:
                resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
            except (ValueError, OSError):
                pass
            try:
                resource.setrlimit(resource.RLIMIT_FSIZE,
                                   (lim["disk_mb"] * 1024 * 1024,) * 2)
            except (ValueError, OSError):
                pass
            try:
                os.setsid()
            except OSError:
                pass
        return preexec

    # -- post-run ----------------------------------------------------------

    def crystallize_result(self, memory, goal_desc: str,
                           result: dict) -> dict | None:
        if memory is None:
            return None
        success = bool(result.get("ok"))
        partial = (not success) and bool(result.get("stdout_tail"))
        learnings = (result.get("stdout_tail") or "")[:1500] + "\n" + \
            (result.get("stderr_tail") or "")[:800]
        outcome = "success" if success else (
            "partial" if partial else "failed")
        rec = memory.crystallize_experiment(
            goal_desc, outcome, learnings.strip() or "(no output)",
            success)
        if success:
            rec["note"] = ("if procedure is genuinely novel+reusable, "
                           "write a SKILL.md doc (enters quarantine)")
        return rec
