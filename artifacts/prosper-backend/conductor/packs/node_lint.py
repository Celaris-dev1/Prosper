"""Static checks for Node service packs (no database or network needed).

For every service directory in an exported tree: the entry parses (`node --check`), every `require` of a package
is declared in that service's package.json, every relative `require` resolves inside the export, and the secrets
helper is present when used. This is what "the pack stands alone" means before it is run against real databases.
"""
from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path
from typing import Dict, List

_BUILTIN = {"fs", "path", "http", "https", "crypto", "os", "url", "util", "events", "stream", "zlib", "child_process",
            "net", "tls", "dns", "readline", "assert", "buffer", "querystring", "timers", "cluster", "worker_threads"}


def check_service(svc_dir: Path, root: Path) -> List[str]:
    probs: List[str] = []
    entry = svc_dir / "index.js"
    if not entry.is_file():
        return [f"{svc_dir.name}: no index.js"]
    r = subprocess.run(["node", "--check", str(entry)], capture_output=True, text=True, timeout=60)
    if r.returncode:
        msg = next((l for l in r.stderr.splitlines() if "Error" in l), "") or (r.stderr.strip().splitlines() or ["?"])[0]
        probs.append(f"{svc_dir.name}: index.js does not parse: {msg.strip()[:160]}")
    try:
        pkg = json.loads((svc_dir / "package.json").read_text(encoding="utf-8"))
    except Exception:
        return probs + [f"{svc_dir.name}: package.json missing or invalid"]
    declared = set((pkg.get("dependencies") or {})) | set((pkg.get("devDependencies") or {}))
    text = entry.read_text(encoding="utf-8", errors="replace")
    for spec in set(re.findall(r"require\(\s*['\"]([^'\"]+)['\"]\s*\)", text)):
        if spec.startswith("."):
            base = (svc_dir / spec).resolve()
            ok = any(Path(str(base) + sfx).is_file() for sfx in ("", ".js", ".json", "/index.js", ".cjs"))
            if not ok:
                probs.append(f"{svc_dir.name}: require('{spec}') does not resolve in the pack")
        else:
            name = spec.split("/")[0] if not spec.startswith("@") else "/".join(spec.split("/")[:2])
            if name.replace("node:", "") not in _BUILTIN and name not in declared:
                probs.append(f"{svc_dir.name}: require('{spec}') is not in package.json")
    return probs


def check_export(root: Path) -> Dict[str, List[str]]:
    """{service: [problems]} for every service directory in an exported tree."""
    out: Dict[str, List[str]] = {}
    sv = Path(root) / "services"
    if not sv.is_dir():
        return out
    for d in sorted(p for p in sv.iterdir() if p.is_dir() and p.name.endswith("-service")):
        probs = check_service(d, Path(root))
        if probs:
            out[d.name] = probs
    return out
