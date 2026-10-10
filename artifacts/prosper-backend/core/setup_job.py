"""System checks and the one-shot install job behind the setup page.

The launcher (a shortcut on Windows, the `prosper` command on Linux) has already installed the Python packages and started this server. What
is left, and what the page does with a progress bar so nobody needs a terminal: prepare the folders, make sure the game-test browser exists,
check the database and the optional queue, and confirm Prosper is ready. Every step reports what it did in plain words.
"""
from __future__ import annotations

import os
import platform
import shutil
import socket
import subprocess
import sys
import threading
import time
from pathlib import Path
from typing import Callable, Dict, List, Optional

BACKEND = Path(__file__).resolve().parents[1]
DATA_DIRS = ["data", "data/uploads", "data/conductor", "data/shared_contracts", "data/memory", "data/staging", "data/rollback_snapshots",
             "data/llm_cache", "data/game_assets", "agent/sessions", "agent/downloads"]


def system_checks() -> List[Dict[str, object]]:
    """Fast, read-only checks shown on the welcome step. `ok` False with `blocking` True stops the install; otherwise it is only a note."""
    out: List[Dict[str, object]] = []
    v = sys.version_info
    out.append({"id": "python", "label": "Python", "ok": v >= (3, 10), "blocking": True,
                "detail": f"Python {v.major}.{v.minor}.{v.micro}" + ("" if v >= (3, 10) else " (3.10 or newer is needed)")})
    free_gb = shutil.disk_usage(BACKEND).free / 1e9
    out.append({"id": "disk", "label": "Free disk space", "ok": free_gb >= 3, "blocking": free_gb < 1,
                "detail": f"{free_gb:.1f} GB free" + ("" if free_gb >= 3 else " (about 3 GB is recommended)")})
    try:
        probe = BACKEND / ".write-test"
        probe.write_text("x"); probe.unlink()
        wr = True
    except OSError:
        wr = False
    out.append({"id": "write", "label": "Install folder is writable", "ok": wr, "blocking": True, "detail": str(BACKEND) if wr else "Prosper cannot write to its folder"})
    out.append({"id": "os", "label": "System", "ok": True, "blocking": False, "detail": f"{platform.system()} {platform.release()}"})
    try:
        socket.create_connection(("1.1.1.1", 443), timeout=3).close()
        net, nd = True, "Online"
    except OSError:
        net, nd = False, "No internet found: Prosper needs it to activate and to reach your AI provider"
    out.append({"id": "net", "label": "Internet", "ok": net, "blocking": False, "detail": nd})
    return out


def _browser_path() -> Optional[str]:
    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            path = p.chromium.executable_path
            return path if path and Path(path).exists() else None
    except Exception:
        return None


def _redis_up() -> bool:
    try:
        socket.create_connection(("127.0.0.1", 6379), timeout=1).close()
        return True
    except OSError:
        return False


class InstallJob:
    STEPS = [("folders", "Preparing folders"), ("browser", "Game test browser"), ("database", "Database"),
             ("services", "Starting services"), ("ready", "Final check")]

    def __init__(self, ready_check: Optional[Callable[[], Dict[str, object]]] = None, install_browser: bool = True):
        self.state: Dict[str, Dict[str, str]] = {sid: {"label": lab, "status": "pending", "detail": ""} for sid, lab in self.STEPS}
        self.finished = False
        self.ok = False
        self.started_at = time.time()
        self._ready_check = ready_check
        self._install_browser = install_browser
        self._lock = threading.Lock()

    def _set(self, sid: str, status: str, detail: str = "") -> None:
        with self._lock:
            self.state[sid] = {**self.state[sid], "status": status, "detail": detail}

    def snapshot(self) -> Dict[str, object]:
        with self._lock:
            done = sum(1 for s in self.state.values() if s["status"] in ("done", "warn"))
            return {"steps": [{"id": sid, **self.state[sid]} for sid, _ in self.STEPS], "finished": self.finished, "ok": self.ok,
                    "percent": int(100 * done / len(self.STEPS)), "seconds": int(time.time() - self.started_at)}

    def run(self) -> None:
        try:
            self._folders(); self._browser(); self._database(); self._services(); self._ready()
            self.ok = all(s["status"] in ("done", "warn") for s in self.state.values())
        except Exception as e:                      # a step that blew up must not leave the page spinning forever
            self.ok = False
            for sid, _ in self.STEPS:
                if self.state[sid]["status"] in ("running", "pending"):
                    self._set(sid, "error", f"{type(e).__name__}: {e}")
                    break
        finally:
            self.finished = True

    def _folders(self) -> None:
        self._set("folders", "running")
        for d in DATA_DIRS:
            (BACKEND / d).mkdir(parents=True, exist_ok=True)
        self._set("folders", "done", f"{len(DATA_DIRS)} folders ready")

    def _browser(self) -> None:
        self._set("browser", "running", "Looking for the browser Prosper uses to play-test your games")
        path = _browser_path()
        if path:
            self._set("browser", "done", "Already installed")
            return
        if not self._install_browser:
            self._set("browser", "warn", "Not installed; games cannot be play-tested until it is")
            return
        self._set("browser", "running", "Downloading it now (about 150 MB, a few minutes)")
        try:
            r = subprocess.run([sys.executable, "-m", "playwright", "install", "chromium"], capture_output=True, text=True, timeout=1500)
        except Exception as e:
            self._set("browser", "warn", f"Could not install it ({type(e).__name__}); games will build but not be play-tested")
            return
        if r.returncode == 0 and _browser_path():
            self._set("browser", "done", "Installed")
        else:
            self._set("browser", "warn", "Could not install it; games will build but not be play-tested")

    def _database(self) -> None:
        self._set("database", "running")
        import sqlite3
        db = BACKEND / "prosper.db"
        con = sqlite3.connect(str(db))
        con.execute("select 1")
        con.close()
        self._set("database", "done", "Local database ready (no setup needed)")

    def _services(self) -> None:
        self._set("services", "running")
        port = os.getenv("PORT") or os.getenv("PROSPER_PORT") or "8000"
        if _redis_up():
            self._set("services", "done", f"Prosper is running on port {port}; queue service found")
        else:
            self._set("services", "done", f"Prosper is running on port {port}; using the built-in queue (no extra service needed)")

    def _ready(self) -> None:
        self._set("ready", "running")
        info = self._ready_check() if self._ready_check else {"ok": True, "detail": "Ready"}
        self._set("ready", "done" if info.get("ok") else "error", str(info.get("detail", "")))


_JOB: Optional[InstallJob] = None


def start_job(ready_check: Optional[Callable[[], Dict[str, object]]] = None, install_browser: bool = True) -> InstallJob:
    global _JOB
    if _JOB is not None and not _JOB.finished:
        return _JOB
    _JOB = InstallJob(ready_check, install_browser)
    threading.Thread(target=_JOB.run, daemon=True, name="prosper-setup-install").start()
    return _JOB


def current_job() -> Optional[InstallJob]:
    return _JOB
