"""
core/install_paths.py — Prosper 3.05 Obfuscated Installation Paths
===================================================================
Derives a machine-unique hidden directory name from a fingerprint of
system identifiers. The resulting directory:

  - Is hidden on Linux/macOS (dot-prefix)
  - Uses a generic-sounding name that does not mention "prosper"
  - Is unique per machine (fingerprint suffix) so guessing is hard
  - Blends with legitimate system cache directories

The fingerprint is a short SHA-256 of hostname + machine-id (or MAC
address as fallback). It is NOT a secret — it just makes the path
non-obvious to a casual observer.

Every other module that previously used PROSPER_WORKSPACE_DIR /
PROSPER_MEMORY_DIR / PROSPER_PROJECT_DIR env vars still works: if those
vars are set explicitly they take priority.  This module only supplies
the *defaults*.
"""
from __future__ import annotations

import hashlib
import os
import platform
import socket
import stat
from pathlib import Path


# ── Machine fingerprint ───────────────────────────────────────────────────────

def _machine_fingerprint() -> str:
    """Return a 10-char hex fingerprint of this machine."""
    parts: list[str] = []

    # 1. Hostname
    try:
        parts.append(socket.gethostname())
    except Exception:
        pass

    # 2. /etc/machine-id (Linux) or IOPlatformUUID (macOS)
    for candidate in ("/etc/machine-id", "/var/lib/dbus/machine-id"):
        try:
            data = Path(candidate).read_text().strip()
            if data:
                parts.append(data)
                break
        except Exception:
            pass

    # 3. macOS IOPlatformUUID fallback
    if platform.system() == "Darwin" and len(parts) < 2:
        try:
            import subprocess
            out = subprocess.check_output(
                ["ioreg", "-rd1", "-c", "IOPlatformExpertDevice"],
                timeout=3, text=True
            )
            for line in out.splitlines():
                if "IOPlatformUUID" in line:
                    parts.append(line.split('"')[-2])
                    break
        except Exception:
            pass

    # 4. MAC address as last resort
    if not parts:
        try:
            import uuid as _uuid
            parts.append(hex(_uuid.getnode()))
        except Exception:
            parts.append("default")

    raw = "|".join(parts).encode()
    return hashlib.sha256(raw).hexdigest()[:10]


# ── Base hidden directory ─────────────────────────────────────────────────────

def _base_dir() -> Path:
    """
    Return the machine-specific hidden base directory.
    Looks like a generic system cache dir:
      Linux/Docker:  ~/.local/share/.cache_runtime_<fp>/
      macOS:         ~/Library/Application Support/.cache_runtime_<fp>/
      Fallback:      /var/cache/.rt_<fp>/  (server / Docker without HOME)
    """
    fp = _machine_fingerprint()
    dir_name = f".cache_runtime_{fp}"

    home = Path.home()
    system = platform.system()

    if system == "Darwin":
        candidate = home / "Library" / "Application Support" / dir_name
    else:
        # Linux, Docker, etc.
        xdg = Path(os.getenv("XDG_DATA_HOME", home / ".local" / "share"))
        candidate = xdg / dir_name

    # Fallback for root / containers without a real home
    if str(home) in ("/root", "/") or not home.exists():
        candidate = Path("/var/cache") / f".rt_{fp}"

    candidate.mkdir(parents=True, exist_ok=True)
    # Mode 700 — only the owning user can read/write/execute
    try:
        candidate.chmod(0o700)
    except Exception:
        pass

    return candidate


# ── Subdirectory accessors (lazy, created on first access) ────────────────────

_base: Path | None = None


def base() -> Path:
    global _base
    if _base is None:
        _base = _base_dir()
    return _base


def data_dir() -> Path:
    """Equivalent to the old PROSPER_WORKSPACE_DIR default."""
    d = base() / "d"
    d.mkdir(exist_ok=True)
    return d


def memory_dir() -> Path:
    """Equivalent to the old PROSPER_MEMORY_DIR default."""
    d = base() / "m"
    d.mkdir(exist_ok=True)
    return d


def projects_dir() -> Path:
    """Equivalent to the old PROSPER_PROJECT_DIR default."""
    d = base() / "p"
    d.mkdir(exist_ok=True)
    return d


def license_dir() -> Path:
    """Where the license JWT and verification state are stored."""
    d = base() / "lic"
    d.mkdir(exist_ok=True)
    try:
        d.chmod(0o700)
    except Exception:
        pass
    return d


# ── Env-var aware getters (respect explicit overrides) ────────────────────────

def get_workspace_dir() -> str:
    return os.getenv("PROSPER_WORKSPACE_DIR") or str(data_dir())


def get_memory_dir() -> str:
    return os.getenv("PROSPER_MEMORY_DIR") or str(memory_dir())


def get_projects_dir() -> str:
    return os.getenv("PROSPER_PROJECT_DIR") or str(projects_dir())


def get_license_dir() -> str:
    """Always use the hidden dir for license state — never env-overridable."""
    return str(license_dir())
