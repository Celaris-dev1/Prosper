"""Boot/smoke test for Node service packs: export the pack (with its dependencies) to a scratch folder, install its npm packages,
start every service in it, find the port it listens on, ask it one question over HTTP and check it is still alive afterwards.

What this proves: the service starts, binds a port and answers HTTP with its declared environment. What it does not prove: anything
that needs a real database (the databases are pointed at addresses nothing listens on, so a service must survive that to pass).
A pass records ``verified = {level: gated, gate: smoke}`` on the pack.

    python -m conductor.packs smoke [PACK_ID ...]     (needs PROSPER_PACK_SOURCES pointing at the source repo)
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional

from . import manifest as mf, regress, registry

BOOT_SECONDS = 25            # a service has this long to bind a port
ALIVE_SECONDS = 2.5          # and must still be running this long after it answered


def _env_for(m: Dict[str, Any]) -> Dict[str, str]:
    """A throwaway environment: strong dummy secrets, databases pointed at ports nothing listens on."""
    env = dict(os.environ)
    for k in list(env):
        if k.startswith(("MONGO", "POSTGRES", "REDIS", "JWT", "DATABASE")):
            env.pop(k)
    secret = "smoke-test-secret-0123456789abcdef0123456789abcdef"
    for name in (m.get("service") or {}).get("env", []):
        low = name.lower()
        if "mongo" in low and ("url" in low or "uri" in low):
            env[name] = "mongodb://127.0.0.1:1/smoke"
        elif "redis" in low and ("url" in low or "uri" in low):
            env[name] = "redis://127.0.0.1:1"
        elif low.endswith("_port") or low == "port":
            continue                                   # keep the service's own default port
        elif "host" in low:
            env[name] = "127.0.0.1"
        elif "user" in low or "db" in low or "name" in low:
            env[name] = "smoke"
        else:
            env[name] = secret
    env.setdefault("JWT_SECRET", secret)
    env["NODE_ENV"] = "test"
    return env


def _listening(pid: int) -> List[int]:
    out = subprocess.run(["lsof", "-a", "-p", str(pid), "-iTCP", "-sTCP:LISTEN", "-P", "-n", "-Fn"], capture_output=True, text=True).stdout
    ports = []
    for line in out.splitlines():
        if line.startswith("n") and ":" in line:
            try:
                ports.append(int(line.rsplit(":", 1)[1]))
            except ValueError:
                pass
    return sorted(set(ports))


def _ask(port: int) -> Optional[Dict[str, Any]]:
    for path in ("/health", "/"):
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{port}{path}", timeout=4) as r:
                return {"path": path, "status": r.status}
        except urllib.error.HTTPError as e:
            return {"path": path, "status": e.code}          # any HTTP answer means the server routes requests
        except Exception:
            continue
    return None


def _main_of(svc: Path) -> str:
    try:
        return json.loads((svc / "package.json").read_text(encoding="utf-8")).get("main") or "index.js"
    except Exception:
        return "index.js"


def boot(svc: Path, env: Dict[str, str], declared: List[int]) -> Dict[str, Any]:
    """Start one service folder and judge it."""
    t0 = time.time()
    proc = subprocess.Popen(["node", _main_of(svc)], cwd=svc, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    res: Dict[str, Any] = {"service": svc.name}
    try:
        ports: List[int] = []
        while time.time() - t0 < BOOT_SECONDS:
            if proc.poll() is not None:
                break
            ports = _listening(proc.pid)
            if ports:
                break
            time.sleep(0.4)
        if proc.poll() is not None:
            out = (proc.stdout.read() if proc.stdout else "")[-500:]
            return {**res, "verdict": "crash", "detail": f"exited {proc.returncode} after {time.time() - t0:.1f}s: {out.strip()[-300:]}"}
        if not ports:
            return {**res, "verdict": "no-listen", "detail": f"no TCP port open after {BOOT_SECONDS}s"}
        ans = _ask(ports[0]) or next((a for a in (_ask(p) for p in ports[1:]) if a), None)
        if not ans:
            return {**res, "verdict": "no-answer", "detail": f"listening on {ports} but no HTTP answer", "ports": ports}
        time.sleep(ALIVE_SECONDS)
        if proc.poll() is not None:
            return {**res, "verdict": "died-after-boot", "detail": f"exited {proc.returncode} after answering", "ports": ports}
        return {**res, "verdict": "boots", "ports": ports, "answered": ans, "declared": ports[0] in declared if declared else None,
                "seconds": round(time.time() - t0, 1)}
    finally:
        proc.kill()
        try:
            proc.wait(timeout=5)
        except Exception:
            pass


def install(svc: Path) -> Optional[str]:
    if not (svc / "package.json").is_file():
        return "no package.json"
    r = subprocess.run(["npm", "install", "--omit=dev", "--no-audit", "--no-fund", "--silent"], cwd=svc, capture_output=True, text=True, timeout=600)
    return None if r.returncode == 0 else (r.stderr or r.stdout)[-300:]


def smoke(pid: str, entries: Optional[Dict[str, List[registry.Entry]]] = None, keep: Optional[Path] = None) -> Dict[str, Any]:
    entries = entries or registry.discover()
    if pid not in entries:
        return {"id": pid, "verdict": "missing", "detail": "no such pack"}
    e = entries[pid][0]
    m = registry.refresh(e, bump=False)
    svc = m.get("service") or {}
    if m.get("kind") != "service" or not any(p.startswith("services/") and "_shared" not in p for p in svc.get("paths", [])):
        return {"id": pid, "verdict": "skipped", "detail": "not a Node service pack"}
    t0 = time.time()
    scratch = Path(tempfile.mkdtemp(prefix="pack_smoke_"))
    results: List[Dict[str, Any]] = []
    try:
        registry.export(pid, scratch)
        declared = [int(p) for p in svc.get("ports", []) if str(p).isdigit()]
        env = _env_for(m)
        for p in svc.get("paths", []):
            d = scratch / p
            if not (d / "package.json").is_file() and not (d / "index.js").is_file():
                continue
            if "_shared" in p:
                continue
            err = install(d)
            if err:
                results.append({"service": d.name, "verdict": "install-failed", "detail": err})
                continue
            results.append(boot(d, env, declared))
    except Exception as ex:
        results.append({"service": "-", "verdict": "harness-error", "detail": f"{type(ex).__name__}: {ex}"})
    finally:
        if keep:
            shutil.copytree(scratch, keep, dirs_exist_ok=True, ignore=shutil.ignore_patterns("node_modules"))
        shutil.rmtree(scratch, ignore_errors=True)
    bad = [r for r in results if r["verdict"] != "boots"]
    verdict = "boots" if results and not bad else (bad[0]["verdict"] if bad else "no-services")
    detail = "; ".join(f"{r['service']}: {r['verdict']}" + (f" ({r['detail'][:120]})" if r.get("detail") else "") for r in (bad or results))
    res = {"id": pid, "version": m["version"], "hash": m["content"]["hash"], "verdict": verdict, "gate": "smoke", "detail": detail[:1500],
           "services": results, "seconds": round(time.time() - t0, 1), "pipeline": registry.pipeline_sha(), "at": int(time.time())}
    regress.record({k: v for k, v in res.items() if k != "services"})
    for en in entries[pid]:
        if not (en.dir / mf.MANIFEST).is_file():
            continue
        cur = mf.read(en.dir)
        if verdict == "boots":
            cur.pop("failing", None)
            cur["verified"] = {"level": "gated", "gate": "smoke", "at": res["at"], "pipeline": res["pipeline"], "hash": res["hash"]}
        else:
            cur["failing"] = {"verdict": verdict, "at": res["at"], "hash": res["hash"], "detail": detail[:200]}
        mf.write(en.dir, cur)
    return res


def smoke_all(ids: Optional[List[str]] = None) -> List[Dict[str, Any]]:
    entries = registry.discover()
    packs = registry.primary(entries)
    todo = [i for i in sorted(packs) if packs[i]["kind"] == "service" and (not ids or i in ids)]
    return [smoke(i, entries) for i in todo]
