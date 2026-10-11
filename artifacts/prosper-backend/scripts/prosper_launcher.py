#!/usr/bin/env python3
"""The one program behind the `prosper` command (Linux) and the Prosper shortcut (Windows). Standard library only, so any Python 3.11+ can run it.

    prosper            start Prosper if it is not running, then open it in the browser (first run: sets itself up)
    prosper stop       stop it
    prosper status     is it running, and where
    prosper logs       the last lines of the server log
    prosper open       open the browser only
    prosper activate --pin XXXX-XXXX-XXXX   activate this copy with the PIN from your purchase email
    prosper --gui      same as `prosper`, with a small window for progress and errors (what the Windows shortcut uses; no console appears)

First run creates a private Python environment next to the code (.venv) and installs the packages into it, then starts the server on
127.0.0.1 and opens http://localhost:PORT, which sends a new install to the browser setup page (licence PIN, AI key). Nothing is installed
system-wide, and nobody has to see a command line.

Environment, all optional: PROSPER_PORT (default 8000), PROSPER_VENV (use this Python environment instead of .venv),
PROSPER_SKIP_DEPS=1 (do not install packages), PROSPER_NO_BROWSER=1.
"""
from __future__ import annotations

import hashlib
import json
import os
import signal
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
import webbrowser
from pathlib import Path
from typing import Callable, Optional

APP = Path(__file__).resolve().parents[1]                       # the backend folder (main.py lives here)
IS_WIN = os.name == "nt"
RUN_DIR = Path(os.environ.get("PROSPER_RUN_DIR") or (Path.home() / ".prosper" / "run"))
PID_FILE = RUN_DIR / "prosper.json"
LOG_FILE = RUN_DIR / "server.log"
SETUP_LOG = RUN_DIR / "setup.log"
MIN_PY = (3, 11)

Say = Callable[[str], None]


def _console_python() -> str:
    """python.exe rather than pythonw.exe: the windowless one has no stdout, which breaks child processes that need pipes."""
    exe = sys.executable
    if IS_WIN and exe.lower().endswith("pythonw.exe"):
        cand = exe[:-len("pythonw.exe")] + "python.exe"
        if os.path.exists(cand):
            return cand
    return exe


def venv_dir() -> Path:
    return Path(os.environ.get("PROSPER_VENV") or (APP / ".venv"))


def venv_python() -> Path:
    v = venv_dir()
    return v / ("Scripts/python.exe" if IS_WIN else "bin/python")


def _flags() -> int:
    return getattr(subprocess, "CREATE_NO_WINDOW", 0) if IS_WIN else 0


def _run(cmd: list, log: Path, say: Say, what: str) -> None:
    say(what)
    log.parent.mkdir(parents=True, exist_ok=True)
    with open(log, "ab") as f:
        f.write(f"\n$ {' '.join(map(str, cmd))}\n".encode())
        r = subprocess.run(cmd, stdout=f, stderr=subprocess.STDOUT, cwd=str(APP), creationflags=_flags())
    if r.returncode != 0:
        raise RuntimeError(f"{what} failed (see {log})")


# --------------------------------------------------------------------------------------------------- environment
def ensure_env(say: Say) -> Path:
    """Make sure the private Python environment exists and has the packages. Returns its python."""
    if sys.version_info < MIN_PY:
        raise RuntimeError(f"Prosper needs Python {MIN_PY[0]}.{MIN_PY[1]} or newer; this is {sys.version_info.major}.{sys.version_info.minor}.")
    build = APP / "BUILD.json"                                   # a compiled release only loads in the Python minor version it was built with
    if build.exists():
        try:
            want = str(json.loads(build.read_text()).get("python", ""))
        except (OSError, ValueError):
            want = ""
        have = f"{sys.version_info.major}.{sys.version_info.minor}"
        if want and want != have:
            raise RuntimeError(f"This copy of Prosper was built for Python {want}, but this is Python {have}. Install Python {want} from python.org, then start Prosper again.")
    py = venv_python()
    if not py.exists():
        _run([_console_python(), "-m", "venv", str(venv_dir())], SETUP_LOG, say, "Creating Prosper's private Python environment")
    req = APP / "requirements.txt"
    if os.environ.get("PROSPER_SKIP_DEPS") != "1" and req.exists():
        marker = venv_dir() / ".prosper-deps"
        digest = hashlib.sha256(req.read_bytes()).hexdigest()
        if not marker.exists() or marker.read_text().strip() != digest:
            _run([str(py), "-m", "pip", "install", "--disable-pip-version-check", "--upgrade", "pip"], SETUP_LOG, say, "Preparing the installer")
            _run([str(py), "-m", "pip", "install", "--disable-pip-version-check", "-r", str(req)], SETUP_LOG, say,
                 "Installing Prosper's packages (first run only, a few minutes)")
            marker.write_text(digest)
    if not (APP / "ui" / "dist" / "index.html").exists():
        say("Note: the web interface files are missing from this copy of Prosper")
    return py


# --------------------------------------------------------------------------------------------------- server
def _read_state() -> Optional[dict]:
    try:
        return json.loads(PID_FILE.read_text())
    except (OSError, ValueError):
        return None


def _alive(pid: int) -> bool:
    if IS_WIN:
        r = subprocess.run(["tasklist", "/FI", f"PID eq {pid}", "/NH"], capture_output=True, text=True, creationflags=_flags())
        return str(pid) in r.stdout
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False
    except PermissionError:
        return True


def _healthy(port: int, timeout: float = 2.0) -> bool:
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/health", timeout=timeout) as r:
            return r.status == 200
    except (urllib.error.URLError, OSError, ValueError):
        return False


def _port_free(port: int) -> bool:
    import socket
    with socket.socket() as s:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 0 if IS_WIN else 1)
        return s.connect_ex(("127.0.0.1", port)) != 0


def running() -> Optional[dict]:
    st = _read_state()
    if st and _alive(int(st.get("pid", 0))) and _healthy(int(st["port"])):
        return st
    return None


def start(say: Say) -> dict:
    st = running()
    if st:
        say("Prosper is already running")
        return st
    py = ensure_env(say)
    port = int(os.environ.get("PROSPER_PORT") or 8000)
    for p in range(port, port + 20):
        if _port_free(p):
            port = p
            break
    else:
        raise RuntimeError("No free port found near 8000. Close other programs or set PROSPER_PORT.")
    say("Starting Prosper")
    RUN_DIR.mkdir(parents=True, exist_ok=True)
    env = server_env(port)
    log = open(LOG_FILE, "ab")
    kw: dict = {}
    if IS_WIN:
        kw["creationflags"] = getattr(subprocess, "DETACHED_PROCESS", 8) | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0x200) | getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)
    else:
        kw["start_new_session"] = True
    proc = subprocess.Popen([str(py), "-m", "uvicorn", "main:app", "--host", "127.0.0.1", "--port", str(port)], cwd=str(APP), env=env,
                            stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT, **kw)
    PID_FILE.write_text(json.dumps({"pid": proc.pid, "port": port, "started": time.time()}))
    deadline = time.time() + 180
    while time.time() < deadline:
        if proc.poll() is not None:
            raise RuntimeError(f"Prosper stopped while starting. The last lines of the log:\n{tail(12)}")
        if _healthy(port):
            return {"pid": proc.pid, "port": port}
        time.sleep(0.7)
    raise RuntimeError(f"Prosper did not answer within 3 minutes. Log: {LOG_FILE}")


def stop(say: Say) -> bool:
    st = _read_state()
    if not st or not _alive(int(st.get("pid", 0))):
        say("Prosper is not running")
        PID_FILE.unlink(missing_ok=True)
        return False
    pid = int(st["pid"])
    if IS_WIN:
        subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"], capture_output=True, creationflags=_flags())
    else:
        try:
            os.killpg(os.getpgid(pid), signal.SIGTERM)
        except (ProcessLookupError, PermissionError):
            os.kill(pid, signal.SIGTERM)
        for _ in range(50):
            if not _alive(pid):
                break
            time.sleep(0.2)
        else:
            os.kill(pid, signal.SIGKILL)
    PID_FILE.unlink(missing_ok=True)
    say("Prosper stopped")
    return True


def tail(n: int = 30) -> str:
    try:
        return "\n".join(LOG_FILE.read_text(errors="replace").splitlines()[-n:])
    except OSError:
        return "(no log yet)"


def open_browser(port: int) -> None:
    if os.environ.get("PROSPER_NO_BROWSER") != "1":
        webbrowser.open(f"http://localhost:{port}/")


# --------------------------------------------------------------------------------------------------- front ends
def run_cli() -> int:
    a = [x for x in sys.argv[1:] if x != "--gui"]
    cmd = a[0] if a else "start"
    if cmd == "stop":
        stop(print)
        return 0
    if cmd == "status":
        st = running()
        print(f"Prosper is running at http://localhost:{st['port']}/ (pid {st['pid']})" if st else "Prosper is not running")
        return 0 if st else 1
    if cmd == "logs":
        print(tail(60))
        return 0
    if cmd == "activate":
        return activate_cli(a[1:])
    if cmd in ("open", "start"):
        try:
            st = running() if cmd == "open" else start(print)
            if not st:
                print("Prosper is not running. Type: prosper")
                return 1
            print(f"Prosper is ready at http://localhost:{st['port']}/")
            open_browser(st["port"])
            return 0
        except RuntimeError as e:
            print(f"\nCould not start Prosper: {e}", file=sys.stderr)
            return 1
    print(__doc__)
    return 2


def activate_cli(args: list) -> int:
    """`prosper activate --pin PIN`: start Prosper if needed, then ask it to activate (it talks to the licence server)."""
    pin = ""
    for i, x in enumerate(args):
        if x == "--pin" and i + 1 < len(args):
            pin = args[i + 1]
        elif x.startswith("--pin="):
            pin = x.split("=", 1)[1]
    if not pin.strip():
        print("Usage: prosper activate --pin XXXX-XXXX-XXXX", file=sys.stderr)
        return 2
    try:
        st = running() or start(print)
        req = urllib.request.Request(
            f"http://127.0.0.1:{st['port']}/activation/activate",
            data=json.dumps({"pin": pin.strip()}).encode(), headers={"Content-Type": "application/json"}, method="POST")
        with urllib.request.urlopen(req, timeout=60) as r:
            info = json.loads(r.read().decode() or "{}")
        print(f"Activated. Plan: {info.get('tier', '?')}. Open Prosper with: prosper")
        return 0
    except urllib.error.HTTPError as e:
        try:
            detail = json.loads(e.read().decode()).get("detail", "")
        except Exception:
            detail = ""
        print(f"Activation failed: {detail or e}", file=sys.stderr)
        return 1
    except Exception as e:
        print(f"Activation failed: {e}", file=sys.stderr)
        return 1


def run_gui() -> int:
    """A small progress window for people who clicked an icon. Falls back to the console if Tk is missing."""
    try:
        import tkinter as tk
        from tkinter import messagebox, ttk
    except Exception:
        return run_cli()
    root = tk.Tk()
    root.title("Prosper")
    root.resizable(False, False)
    root.configure(bg="#0a0d14")
    w, h = 420, 150
    root.geometry(f"{w}x{h}+{(root.winfo_screenwidth() - w) // 2}+{(root.winfo_screenheight() - h) // 3}")
    ico = APP / "assets" / "brand" / "prosper.ico"
    if IS_WIN and ico.exists():
        try:
            root.iconbitmap(str(ico))
        except Exception:
            pass
    tk.Label(root, text="Prosper", bg="#0a0d14", fg="#e5e9f0", font=("Segoe UI", 16, "bold")).pack(pady=(18, 2))
    msg = tk.StringVar(value="Starting…")
    tk.Label(root, textvariable=msg, bg="#0a0d14", fg="#8b95a7", font=("Segoe UI", 10), wraplength=380).pack()
    bar = ttk.Progressbar(root, mode="indeterminate", length=340)
    bar.pack(pady=14)
    bar.start(12)
    result: dict = {}

    def work() -> None:
        try:
            result["st"] = start(lambda m: root.after(0, msg.set, m))
        except Exception as e:                                   # shown to the person, never swallowed
            result["err"] = str(e)
        root.after(0, finish)

    def finish() -> None:
        bar.stop()
        if "err" in result:
            root.withdraw()
            messagebox.showerror("Prosper could not start", f"{result['err']}\n\nFull details: {SETUP_LOG}\n{LOG_FILE}")
        else:
            open_browser(result["st"]["port"])
        root.destroy()

    threading.Thread(target=work, daemon=True).start()
    root.mainloop()
    return 1 if "err" in result else 0


def server_env(port: int) -> dict:
    """Environment the server runs with. The backend defaults its data folder to /data, which an ordinary user cannot create, so
    point it at a folder in the user's home unless they chose one."""
    env = {**os.environ, "PORT": str(port), "PYTHONUNBUFFERED": "1", "PYTHONUTF8": "1", "PYTHONIOENCODING": "utf-8"}   # UTF-8 so log lines with symbols do not crash on Windows
    data = Path(env.get("PROSPER_WORKSPACE_DIR") or (Path.home() / ".prosper" / "data"))
    data.mkdir(parents=True, exist_ok=True)
    env["PROSPER_WORKSPACE_DIR"] = str(data)
    env.setdefault("PROSPER_DATA_DIR", str(data))
    return env


def main() -> int:
    return run_gui() if "--gui" in sys.argv else run_cli()


if __name__ == "__main__":
    raise SystemExit(main())
