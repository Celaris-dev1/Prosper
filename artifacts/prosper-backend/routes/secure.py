"""
Commandment 8 — /secure (SECURE)
Server health monitoring, UFW/fail2ban management, secret rotation.
"""
import asyncio
import ipaddress
import os
import secrets
import subprocess
import time
import uuid

import psutil
from fastapi import APIRouter, Request, HTTPException
from pydantic import BaseModel
from typing import Optional

router = APIRouter()


class SecureRequest(BaseModel):
    action: str      # health | firewall_status | ban_list | rotate_secret | block_ip | unblock_ip | system_info
    ip: Optional[str] = None


def _validate_ip(ip: str) -> str:
    """Validate and normalise an IPv4/IPv6 address. Raises 400 on invalid input."""
    try:
        return str(ipaddress.ip_address(ip))
    except ValueError:
        raise HTTPException(400, f"Invalid IP address: {ip!r}")


@router.post("", summary="Server health, UFW firewall, fail2ban, secret rotation")
async def secure(req: SecureRequest, request: Request):
    task_id = str(uuid.uuid4())[:8]

    if req.action == "health":
        return _full_health_report()

    if req.action == "firewall_status":
        return await _run_command(["sudo", "ufw", "status", "verbose"])

    if req.action == "ban_list":
        return await _run_command(["sudo", "fail2ban-client", "status", "sshd"])

    if req.action == "block_ip":
        if not req.ip:
            raise HTTPException(400, "block_ip requires: ip")
        ip = _validate_ip(req.ip)
        return await _run_command(["sudo", "ufw", "deny", "from", ip, "to", "any"])

    if req.action == "unblock_ip":
        if not req.ip:
            raise HTTPException(400, "unblock_ip requires: ip")
        ip = _validate_ip(req.ip)
        return await _run_command(["sudo", "ufw", "delete", "deny", "from", ip, "to", "any"])

    if req.action == "rotate_secret":
        new_secret = secrets.token_urlsafe(48)
        env_path = os.getenv("ENV_FILE_PATH", "/app/.env")
        _update_env_var(env_path, "PROSPER_SECRET_KEY", new_secret)
        # Hot-reload the running secret so subsequent requests use the new value.
        os.environ["PROSPER_SECRET_KEY"] = new_secret
        # Also update the team_network instance secret if present.
        try:
            request.app.state.team_network.instance_secret = new_secret
        except Exception:
            pass

        # The new secret is written to a one-shot file on disk readable only
        # by the operator (chmod 600). It is NEVER returned in the HTTP response
        # body — that would land in reverse-proxy logs, browser history, etc.
        out_path = os.getenv("PROSPER_SECRET_OUT_FILE", "/app/.prosper_new_secret")
        try:
            with open(out_path, "w") as f:
                f.write(new_secret + "\n")
            os.chmod(out_path, 0o600)
        except Exception as e:
            print(f"Could not write new secret to {out_path}: {e}")

        # Print to stdout (orchestrator logs the operator controls) but never to the response.
        print(f"[secure] Secret rotated. New secret written to {out_path} (mode 0600).")

        return {
            "task_id": task_id,
            "action": "secret_rotated",
            "secret_written_to": out_path,
            "warning": "Read the new secret from the file above (chmod 600), then delete it. Old secret is now invalid.",
            "status": "ROTATED",
        }

    if req.action == "system_info":
        return _system_info()

    raise HTTPException(400, f"Unknown action: {req.action}. Valid: health, firewall_status, ban_list, block_ip, unblock_ip, rotate_secret, system_info")


@router.get("", summary="Quick health check")
async def quick_health():
    return _full_health_report()


def _full_health_report() -> dict:
    cpu = psutil.cpu_percent(interval=1)
    mem = psutil.virtual_memory()
    disk = psutil.disk_usage("/")
    net = psutil.net_io_counters()
    boot = psutil.boot_time()
    uptime = int(time.time() - boot)

    return {
        "status": "SECURE",
        "cpu": {"percent": cpu, "cores": psutil.cpu_count(), "alert": cpu > 85},
        "memory": {
            "total_gb": round(mem.total / 1e9, 2),
            "used_gb": round(mem.used / 1e9, 2),
            "percent": mem.percent,
            "alert": mem.percent > 85,
        },
        "disk": {
            "total_gb": round(disk.total / 1e9, 2),
            "used_gb": round(disk.used / 1e9, 2),
            "percent": disk.percent,
            "alert": disk.percent > 90,
        },
        "network": {
            "bytes_sent_mb": round(net.bytes_sent / 1e6, 2),
            "bytes_recv_mb": round(net.bytes_recv / 1e6, 2),
        },
        "uptime_hours": round(uptime / 3600, 2),
        "overall_alert": cpu > 85 or mem.percent > 85 or disk.percent > 90,
    }


async def _run_command(argv: list[str]) -> dict:
    """Run a system command (no shell). argv must be a pre-built list.

    The executed command is intentionally NOT echoed in the response — that
    would help an attacker probing the route map sensitive data.
    """
    def _exec() -> dict:
        try:
            result = subprocess.run(argv, capture_output=True, text=True, timeout=10)
            return {
                "stdout": result.stdout,
                "stderr": result.stderr,
                "success": result.returncode == 0,
            }
        except subprocess.TimeoutExpired:
            return {"error": "Command timed out", "success": False}
        except FileNotFoundError as e:
            return {"error": f"Command not available: {e}", "success": False}
        except Exception as e:
            return {"error": str(e), "success": False}

    return await asyncio.to_thread(_exec)


def _update_env_var(env_path: str, key: str, value: str) -> None:
    """Atomically rewrite KEY=value in a dotenv-style file.

    Writes to env_path.tmp then os.replace() so a crash mid-write can never
    corrupt the live .env (which would block the next orchestrator boot).
    """
    try:
        if os.path.exists(env_path):
            with open(env_path, "r") as f:
                lines = f.readlines()
        else:
            lines = []
        new_lines, found = [], False
        for line in lines:
            if line.startswith(f"{key}="):
                new_lines.append(f"{key}={value}\n")
                found = True
            else:
                new_lines.append(line)
        if not found:
            new_lines.append(f"{key}={value}\n")
        tmp_path = env_path + ".tmp"
        with open(tmp_path, "w") as f:
            f.writelines(new_lines)
        try:
            os.chmod(tmp_path, 0o600)
        except Exception:
            pass
        os.replace(tmp_path, env_path)
    except Exception as e:
        print(f"Could not persist {key} to {env_path}: {e}")


def _system_info() -> dict:
    info = os.uname()
    return {
        "platform": info.sysname,
        "node": info.nodename,
        "release": info.release,
        "cpu_count": psutil.cpu_count(),
        "total_ram_gb": round(psutil.virtual_memory().total / 1e9, 2),
    }
