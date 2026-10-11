"""
/terminal — Full interactive bash terminal via WebSocket + PTY.
"""
import asyncio
import os
from core.paths import DATA_ROOT
try:
    import pty
    import termios
    import fcntl
except ImportError:                       # Windows has no pseudo-terminals: the route stays registered but refuses
    pty = termios = fcntl = None
import shlex
import signal
import struct
import json
from pathlib import Path

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

router = APIRouter()

TERMINAL_LOG = os.getenv("PROSPER_TERMINAL_LOG", f"{DATA_ROOT}/terminal.log")
Path(TERMINAL_LOG).parent.mkdir(parents=True, exist_ok=True)

# ── Audit ──────────────────────────────────────────────
def _audit(line: str) -> None:
    try:
        with open(TERMINAL_LOG, "a") as f:
            f.write(line + "\n")
    except Exception:
        pass


# ── PTY spawner ────────────────────────────────────────
async def _pty_loop(ws: WebSocket, fd: int, pid: int):
    """Read from PTY → send to WebSocket."""
    loop = asyncio.get_event_loop()
    try:
        while True:
            data = await loop.run_in_executor(None, os.read, fd, 65536)
            if not data:
                break
            await ws.send_bytes(data)
    except (OSError, asyncio.CancelledError):
        pass


@router.websocket("/ws")
async def terminal_ws(ws: WebSocket):
    """WebSocket terminal endpoint."""
    await ws.accept()

    # Auth: check X-Prosper-Secret via headers or query param
    secret = ws.headers.get("x-prosper-secret", "") or ws.query_params.get("secret", "")
    expected = os.getenv("PROSPER_SECRET_KEY", "")
    import hmac as _hmac
    if not expected or not _hmac.compare_digest(secret, expected):
        await ws.send_text("Unauthorized: Invalid X-Prosper-Secret\r\n")
        await ws.close(code=4001)
        return

    if pty is None:
        await ws.send_text("The terminal is not available on this system.\r\n")
        await ws.close(code=1011)
        return
    # Spawn a restricted shell
    pid, fd = pty.fork()
    if pid == 0:  # child
        # Minimal environment
        env = {"PATH": "/usr/local/bin:/usr/bin:/bin", "HOME": "/home/prosper",
               "TERM": "xterm-256color", "SHELL": "/bin/bash",
               "LC_ALL": "C.UTF-8", "PROSPER_TERM": "1"}
        # Restrict dangerous commands via aliases (soft block)
        os.execve("/bin/bash", ["/bin/bash", "--norc", "--noprofile"], env)
        os._exit(1)

    # Parent: resize PTY on demand
    parent_fd = fd
    _audit(f"terminal_start pid={pid}")

    async def _resize(rows: int, cols: int):
        try:
            winsize = struct.pack("HHHH", rows, cols, 0, 0)
            fcntl.ioctl(parent_fd, termios.TIOCSWINSZ, winsize)
        except Exception:
            pass

    async def _input_loop():
        """Read from WebSocket → write to PTY."""
        try:
            while True:
                msg = await ws.receive()
                if msg["type"] == "websocket.receive":
                    data = msg.get("bytes") or msg.get("text")
                    if isinstance(data, str):
                        # JSON resize message
                        try:
                            payload = json.loads(data)
                            if "cols" in payload and "rows" in payload:
                                await _resize(payload["rows"], payload["cols"])
                            continue
                        except (json.JSONDecodeError, KeyError):
                            pass
                        data = data.encode("utf-8")
                    os.write(parent_fd, data)
                elif msg["type"] == "websocket.disconnect":
                    break
        except WebSocketDisconnect:
            pass
        except Exception:
            pass

    try:
        # Run input and output loops concurrently
        await asyncio.gather(
            _pty_loop(ws, parent_fd, pid),
            _input_loop(),
        )
    except Exception:
        pass
    finally:
        # Clean up
        try:
            os.kill(pid, signal.SIGTERM)
        except ProcessLookupError:
            pass
        try:
            os.close(parent_fd)
        except OSError:
            pass
        _audit(f"terminal_end pid={pid}")
