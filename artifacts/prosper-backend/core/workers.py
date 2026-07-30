"""
Worker Pool
===========
Abstracts away "where does a build actually run?" so the Foreman can hand a
service off to either:

  * a LocalWorker  — uses this orchestrator's own Builder instance, or
  * a RemoteWorker — calls another Prosper orchestrator's /build/start over
                     HTTP using its own X-Prosper-Secret.

The pool is a "first idle worker wins" queue. Persistence at
$PROSPER_WORKERS_FILE (default /workspace/foreman_workers.json) records
*only* the URL + name of remote workers — secrets live in env vars
(`PROSPER_WORKER_SECRET_<NAME>`) and never touch disk. The persistence file
is written with mode 0o600.

A worker is in exactly one of three states:
    idle | busy | offline

Hardening (see HARDENING_CHANGES.md v2.2):
    - Outgoing requests honour an opt-in host allowlist
      (`PROSPER_WORKER_ALLOWED_HOSTS`, comma-separated globs). When set,
      registration of a worker with a non-matching host fails immediately.
    - SSRF blocklist (loopback rejection is *off* by default to keep
      single-box dev working, but link-local + cloud-metadata IPs
      `169.254.0.0/16` are always blocked).
    - TLS verification is on by default; opt out per-deployment with
      `PROSPER_WORKER_INSECURE_TLS=1` (only useful for self-signed
      internal certs).
    - HTTP calls retry with exponential backoff on transient errors.
    - Recursion guard: every outgoing call sets `X-Prosper-Worker-Depth`,
      and the foreman/build routes refuse depth >= MAX_WORKER_DEPTH.
    - On `claim()`, the pool checks `health()` before handing out a worker
      so a foreman build can't get stuck dispatching to a dead box.
    - On register, the pool calls `/health` and checks orchestrator
      `version`; mismatched versions are warned about, not refused.
"""

from __future__ import annotations

import asyncio
import fnmatch
import ipaddress
import json
import os
import re
import socket
import stat
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import urlparse

import httpx

from core.retry import retry_with_backoff


WORKERS_FILE = os.getenv(
    "PROSPER_WORKERS_FILE",
    os.path.join(os.getenv("PROSPER_WORKSPACE_DIR", "/workspace"), "foreman_workers.json"),
)
MAX_WORKERS = int(os.getenv("PROSPER_FOREMAN_MAX_WORKERS", "10"))
POLL_INTERVAL = float(os.getenv("PROSPER_FOREMAN_POLL_INTERVAL", "5"))
WORKER_HTTP_TIMEOUT = float(os.getenv("PROSPER_WORKER_HTTP_TIMEOUT", "30"))
WORKER_HEALTH_TIMEOUT = float(os.getenv("PROSPER_WORKER_HEALTH_TIMEOUT", "5"))
ALLOWED_HOSTS = [h.strip() for h in os.getenv("PROSPER_WORKER_ALLOWED_HOSTS", "").split(",") if h.strip()]
INSECURE_TLS = os.getenv("PROSPER_WORKER_INSECURE_TLS", "0") == "1"
MAX_WORKER_DEPTH = int(os.getenv("PROSPER_WORKER_MAX_DEPTH", "1"))
EXPECTED_VERSION = os.getenv("PROSPER_EXPECTED_WORKER_VERSION", "")
STALE_BUSY_SECONDS = float(os.getenv("PROSPER_WORKER_STALE_BUSY_SECONDS", "1800"))


_NAME_RE = re.compile(r"^[a-zA-Z0-9_-]{1,40}$")
# Always-blocked CIDRs even when no allowlist is configured. Cloud metadata
# endpoints in AWS / GCP / Azure all live on 169.254.169.254.
_ALWAYS_BLOCKED_NETS = [
    ipaddress.ip_network("169.254.0.0/16"),  # link-local incl. metadata
    ipaddress.ip_network("fe80::/10"),        # IPv6 link-local
]


def _utcnow_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _safe_worker_name(raw: str) -> Optional[str]:
    if not raw or not _NAME_RE.match(raw):
        return None
    return raw


def _host_is_blocked(host: str) -> bool:
    """Always-on SSRF blocklist regardless of allowlist config."""
    try:
        # Resolve symbolic hosts so an attacker can't smuggle a metadata IP
        # behind a name. We accept the resolution failure case (treat as not
        # blocked) so internal DNS that's intermittently flaky doesn't break
        # registration.
        addrs = {a[4][0] for a in socket.getaddrinfo(host, None, type=socket.SOCK_STREAM)}
    except Exception:
        addrs = set()
    addrs.add(host)  # also test the literal in case it's already an IP
    for a in addrs:
        try:
            ip = ipaddress.ip_address(a)
        except ValueError:
            continue
        for net in _ALWAYS_BLOCKED_NETS:
            if ip in net:
                return True
    return False


def _host_in_allowlist(host: str) -> bool:
    if not ALLOWED_HOSTS:
        return True
    for pat in ALLOWED_HOSTS:
        if fnmatch.fnmatch(host, pat):
            return True
    return False


def _safe_worker_url(raw: str) -> Tuple[Optional[str], Optional[str]]:
    """Validate URL. Returns (cleaned_url, None) or (None, error_message)."""
    if not raw or len(raw) > 500:
        return None, "URL is empty or too long."
    try:
        u = urlparse(raw)
    except Exception:
        return None, "URL is not parseable."
    if u.scheme not in ("http", "https") or not u.hostname:
        return None, "URL must be http:// or https:// with a hostname."
    if _host_is_blocked(u.hostname):
        return None, f"Host {u.hostname!r} resolves to a blocked range (link-local / cloud metadata)."
    if not _host_in_allowlist(u.hostname):
        return None, f"Host {u.hostname!r} is not in PROSPER_WORKER_ALLOWED_HOSTS."
    return raw.rstrip("/"), None


def _client_kwargs(timeout: float) -> Dict[str, Any]:
    return {"timeout": timeout, "verify": not INSECURE_TLS}


# ── Worker interface ───────────────────────────────────────────
class Worker(ABC):
    name: str
    status: str  # "idle" | "busy" | "offline"
    current_job: Optional[str]
    busy_since: Optional[float]
    last_heartbeat: Optional[float]
    last_progress: Optional[Dict[str, Any]]

    @abstractmethod
    async def start(
        self,
        goal: str,
        project_name: str,
        *,
        run_install: bool,
        run_smoke: bool,
        max_iterations: Optional[int],
        idempotency_key: Optional[str] = None,
        depth: int = 0,
        allow_exec: Optional[bool] = None,
    ) -> str:
        """Kick off a build. Returns this worker's local job_id.

        `allow_exec` is honoured by the LocalWorker (it owns the in-process
        Builder). RemoteWorker ignores it because the remote orchestrator
        decides its own exec policy from its own env.
        """

    @abstractmethod
    async def poll(self, job_id: str) -> Dict[str, Any]:
        """Return the worker's view of the job (status, iterations, project_id...)."""

    @abstractmethod
    async def files(self, project_id: str) -> List[Dict[str, Any]]:
        """Return [{path, content, hash}, ...] for the produced project."""

    @abstractmethod
    async def cancel(self, job_id: str) -> bool:
        ...

    @abstractmethod
    async def health(self) -> bool:
        ...

    def heartbeat(self, progress: Optional[Dict[str, Any]] = None) -> None:
        import time as _t
        self.last_heartbeat = _t.time()
        if progress is not None:
            self.last_progress = progress

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "kind": self.__class__.__name__,
            "status": self.status,
            "current_job": self.current_job,
            "busy_since": self.busy_since,
            "last_heartbeat": self.last_heartbeat,
            "last_progress": self.last_progress,
        }


# ── Local worker ───────────────────────────────────────────────
class LocalWorker(Worker):
    """Wraps the in-process Builder. Useful for single-machine setups."""

    def __init__(self, name: str, builder, projects):
        self.name = name
        self.status = "idle"
        self.current_job: Optional[str] = None
        self.busy_since: Optional[float] = None
        self.last_heartbeat: Optional[float] = None
        self.last_progress: Optional[Dict[str, Any]] = None
        self._builder = builder
        self._projects = projects

    async def start(self, goal, project_name, *, run_install, run_smoke, max_iterations, idempotency_key=None, depth=0, allow_exec=None):
        import time as _t
        if depth >= MAX_WORKER_DEPTH:
            raise RuntimeError(f"Worker recursion depth {depth} >= cap {MAX_WORKER_DEPTH}; refusing to start.")
        job = self._builder.start(
            goal=goal,
            project_name=project_name,
            run_install=run_install,
            run_smoke=run_smoke,
            max_iterations=max_iterations,
            allow_exec=allow_exec,
            idempotency_key=idempotency_key,
        )
        self.current_job = job.id
        self.status = "busy"
        self.busy_since = _t.time()
        self.heartbeat({"phase": "started"})
        return job.id

    async def poll(self, job_id):
        job = self._builder.get(job_id)
        if not job:
            return {"status": "missing"}
        if job.status not in ("running", "pending"):
            self.status = "idle"
            self.current_job = None
            self.busy_since = None
        else:
            self.heartbeat({"phase": job.status, "iterations": len(job.iterations)})
        return job.to_dict()

    async def files(self, project_id):
        project = self._projects.load_project(project_id)
        if not project:
            return []
        return [
            {"path": path, "content": pf.content, "hash": pf.hash}
            for path, pf in sorted(project.files.items())
        ]

    async def cancel(self, job_id):
        ok = await self._builder.cancel(job_id)
        if ok:
            self.status = "idle"
            self.current_job = None
            self.busy_since = None
        return ok

    async def health(self):
        return True


# ── Remote worker ──────────────────────────────────────────────
class RemoteWorker(Worker):
    """Talks to another Prosper orchestrator over HTTP."""

    def __init__(self, name: str, url: str, secret: str):
        self.name = name
        self.url = url
        self._secret = secret
        self.status = "idle"
        self.current_job: Optional[str] = None
        self.busy_since: Optional[float] = None
        self.last_heartbeat: Optional[float] = None
        self.last_progress: Optional[Dict[str, Any]] = None
        self.version: Optional[str] = None

    def _headers(self, *, depth: int = 0, idempotency_key: Optional[str] = None) -> Dict[str, str]:
        h = {
            "X-Prosper-Secret": self._secret,
            "Content-Type": "application/json",
            "X-Prosper-Worker-Depth": str(depth + 1),
        }
        if idempotency_key:
            h["Idempotency-Key"] = idempotency_key
        return h

    async def _post(self, path: str, json_body: Dict[str, Any], *, depth: int = 0, idempotency_key: Optional[str] = None) -> httpx.Response:
        async def _do() -> httpx.Response:
            async with httpx.AsyncClient(**_client_kwargs(WORKER_HTTP_TIMEOUT)) as c:
                return await c.post(
                    f"{self.url}{path}",
                    headers=self._headers(depth=depth, idempotency_key=idempotency_key),
                    json=json_body,
                )

        # 4 attempts with exponential backoff. retry on network + 5xx + 429.
        return await retry_with_backoff(
            _do,
            max_retries=3,
            base_delay=1.0,
            max_delay=10.0,
            retry_on_status={429, 500, 502, 503, 504},
        )

    async def _get(self, path: str, *, params: Optional[Dict[str, str]] = None, timeout: Optional[float] = None) -> httpx.Response:
        async def _do() -> httpx.Response:
            async with httpx.AsyncClient(**_client_kwargs(timeout or WORKER_HTTP_TIMEOUT)) as c:
                return await c.get(f"{self.url}{path}", headers=self._headers(), params=params)

        return await retry_with_backoff(
            _do,
            max_retries=3,
            base_delay=0.5,
            max_delay=5.0,
            retry_on_status={429, 500, 502, 503, 504},
        )

    async def _delete(self, path: str) -> httpx.Response:
        async def _do() -> httpx.Response:
            async with httpx.AsyncClient(**_client_kwargs(WORKER_HTTP_TIMEOUT)) as c:
                return await c.delete(f"{self.url}{path}", headers=self._headers())

        return await retry_with_backoff(
            _do,
            max_retries=2,
            base_delay=0.5,
            max_delay=3.0,
            retry_on_status={429, 502, 503, 504},
        )

    async def start(self, goal, project_name, *, run_install, run_smoke, max_iterations, idempotency_key=None, depth=0, allow_exec=None):
        import time as _t
        # `allow_exec` intentionally ignored: the remote orchestrator decides
        # its own exec policy from its own env. We surface this as a header
        # for visibility but the receiver may or may not honour it.
        if depth >= MAX_WORKER_DEPTH:
            raise RuntimeError(f"Worker recursion depth {depth} >= cap {MAX_WORKER_DEPTH}; refusing to start.")
        r = await self._post(
            "/build/start",
            {
                "goal": goal,
                "project_name": project_name,
                "run_install": run_install,
                "run_smoke": run_smoke,
                "max_iterations": max_iterations,
            },
            depth=depth,
            idempotency_key=idempotency_key,
        )
        r.raise_for_status()
        data = r.json()
        self.current_job = data["job_id"]
        self.status = "busy"
        self.busy_since = _t.time()
        self.heartbeat({"phase": "started"})
        return data["job_id"]

    async def poll(self, job_id):
        try:
            r = await self._get(f"/build/jobs/{job_id}")
        except httpx.HTTPStatusError as e:
            if e.response.status_code == 404:
                return {"status": "missing"}
            raise
        data = r.json()
        wstatus = data.get("status")
        if wstatus not in ("running", "pending"):
            self.status = "idle"
            self.current_job = None
            self.busy_since = None
        else:
            self.heartbeat({"phase": wstatus, "iterations": len(data.get("iterations", []))})
        return data

    async def files(self, project_id):
        r = await self._get(
            f"/build/projects/{project_id}/files",
            params={"include_content": "true"},
        )
        r.raise_for_status()
        return r.json().get("files", [])

    async def cancel(self, job_id):
        r = await self._delete(f"/build/jobs/{job_id}")
        ok = r.status_code == 200
        if ok:
            self.status = "idle"
            self.current_job = None
            self.busy_since = None
        return ok

    async def health(self) -> bool:
        try:
            async with httpx.AsyncClient(**_client_kwargs(WORKER_HEALTH_TIMEOUT)) as c:
                # /health is unauthenticated by design (see main.py middleware).
                r = await c.get(f"{self.url}/health")
            return r.status_code == 200
        except Exception:
            return False

    async def fetch_version(self) -> Optional[str]:
        """Best-effort version handshake. Returns None on failure."""
        try:
            async with httpx.AsyncClient(**_client_kwargs(WORKER_HEALTH_TIMEOUT)) as c:
                r = await c.get(f"{self.url}/")
            if r.status_code != 200:
                return None
            data = r.json()
            ver = data.get("system") or ""
            self.version = ver
            return ver
        except Exception:
            return None

    def to_dict(self):
        d = super().to_dict()
        d["url"] = self.url
        d["version"] = self.version
        return d


# ── Pool ───────────────────────────────────────────────────────
class WorkerPool:
    """Tracks workers, persists their URLs, hands out idle ones."""

    def __init__(self, builder=None, projects=None):
        self._workers: Dict[str, Worker] = {}
        self._lock = asyncio.Lock()
        self._builder = builder
        self._projects = projects
        if builder is not None and projects is not None:
            self._workers["local"] = LocalWorker("local", builder, projects)
        self._load_remote()

    # ── persistence ────────────────────────────────────────────
    def _load_remote(self) -> None:
        if not os.path.exists(WORKERS_FILE):
            return
        try:
            with open(WORKERS_FILE, "r") as fh:
                data = json.load(fh)
        except (OSError, json.JSONDecodeError):
            return
        for entry in data.get("workers", []):
            name = _safe_worker_name(entry.get("name", ""))
            url, _err = _safe_worker_url(entry.get("url", ""))
            if not name or not url:
                continue
            secret = os.getenv(f"PROSPER_WORKER_SECRET_{name.upper()}", "")
            if not secret:
                w = RemoteWorker(name, url, secret="")
                w.status = "offline"
                self._workers[name] = w
                continue
            self._workers[name] = RemoteWorker(name, url, secret)

    def _persist(self) -> None:
        os.makedirs(os.path.dirname(WORKERS_FILE), exist_ok=True)
        payload = {
            "workers": [
                {"name": w.name, "url": getattr(w, "url", "")}
                for w in self._workers.values()
                if isinstance(w, RemoteWorker)
            ]
        }
        tmp = WORKERS_FILE + ".tmp"
        # Open with restrictive mode FIRST so the secret-adjacent file is
        # never world-readable, even briefly.
        flags = os.O_WRONLY | os.O_CREAT | os.O_TRUNC
        fd = os.open(tmp, flags, 0o600)
        try:
            with os.fdopen(fd, "w") as fh:
                json.dump(payload, fh, indent=2)
        except Exception:
            try:
                os.unlink(tmp)
            except OSError:
                pass
            raise
        os.replace(tmp, WORKERS_FILE)
        try:
            os.chmod(WORKERS_FILE, 0o600)
        except OSError:
            pass

    # ── public API ─────────────────────────────────────────────
    async def add_remote(self, name: str, url: str, secret: str) -> Worker:
        async with self._lock:
            if len(self._workers) >= MAX_WORKERS:
                raise RuntimeError(f"Worker cap reached ({MAX_WORKERS}).")
            sname = _safe_worker_name(name)
            surl, url_err = _safe_worker_url(url)
            if not sname:
                raise ValueError("Invalid name (must match ^[a-zA-Z0-9_-]{1,40}$).")
            if not surl:
                raise ValueError(url_err or "Invalid URL.")
            if not secret or len(secret) < 8:
                raise ValueError("Worker secret must be at least 8 characters.")
            w = RemoteWorker(sname, surl, secret)
            self._workers[sname] = w
            self._persist()
        # Outside the lock: best-effort version handshake, doesn't block reg.
        try:
            ver = await w.fetch_version()
            if EXPECTED_VERSION and ver and EXPECTED_VERSION not in ver:
                # Just a warning — version skew is a soft constraint.
                print(f"[workers] WARNING: {sname} reports version {ver!r}, expected substring {EXPECTED_VERSION!r}")
        except Exception:
            pass
        return w

    async def remove(self, name: str) -> bool:
        async with self._lock:
            if name == "local":
                return False
            if name not in self._workers:
                return False
            del self._workers[name]
            self._persist()
            return True

    def list(self) -> List[Dict[str, Any]]:
        return [w.to_dict() for w in self._workers.values()]

    def get(self, name: str) -> Optional[Worker]:
        return self._workers.get(name)

    def _recycle_stale(self) -> None:
        """Mark workers as idle if they've been busy past STALE_BUSY_SECONDS.

        Defends against a worker that crashed without releasing — the pool
        would otherwise refuse to ever hand it out again.
        """
        import time as _t
        now = _t.time()
        for w in self._workers.values():
            if w.status == "busy" and w.busy_since and (now - w.busy_since) > STALE_BUSY_SECONDS:
                print(f"[workers] recycling stale-busy worker {w.name} (busy for {int(now - w.busy_since)}s)")
                w.status = "idle"
                w.current_job = None
                w.busy_since = None

    async def claim(self, *, exclude_offline: bool = True, timeout: float = 300.0, depth: int = 0) -> Worker:
        """Block until a healthy idle worker is available; raise on timeout.

        `depth` is the recursion depth this caller represents — passed through
        to the worker's `start()` so deeper nesting can be refused early.
        """
        if depth >= MAX_WORKER_DEPTH:
            raise RuntimeError(f"Refusing to claim a worker at depth {depth} >= {MAX_WORKER_DEPTH}.")
        deadline = asyncio.get_running_loop().time() + timeout
        while True:
            self._recycle_stale()
            candidate: Optional[Worker] = None
            async with self._lock:
                for w in self._workers.values():
                    if exclude_offline and w.status == "offline":
                        continue
                    if w.status == "idle":
                        # Tentatively reserve; verify health outside the lock.
                        w.status = "busy"
                        candidate = w
                        break
            if candidate is not None:
                healthy = await candidate.health()
                if healthy:
                    import time as _t
                    candidate.busy_since = _t.time()
                    return candidate
                # Failed health: revert and mark offline so we don't keep
                # trying it this cycle.
                async with self._lock:
                    candidate.status = "offline"
                continue
            if asyncio.get_running_loop().time() > deadline:
                raise TimeoutError(f"No idle worker after {timeout}s.")
            await asyncio.sleep(POLL_INTERVAL)

    def release(self, worker: Worker) -> None:
        worker.status = "idle"
        worker.current_job = None
        worker.busy_since = None
