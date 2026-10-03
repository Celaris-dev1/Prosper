"""Provenance for generated assets: what made the file, with what, and under which licence, in the same `licenses.json`
record shape the licensing engine already reads, so a generated file is covered exactly like a downloaded one."""
from __future__ import annotations

import hashlib
import json
import time
from pathlib import Path
from typing import Any, Dict, Optional

from conductor.packs import licenses


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def record(rel_paths: list, backend: str, info: Dict[str, Any], prompt: str, seed: Optional[int], params: Dict[str, Any],
           files: Dict[str, Path], revision: str = "") -> Dict[str, Any]:
    """One licenses.json record for the files a generation produced."""
    from conductor.asset_gen.registry import BACKENDS
    b = BACKENDS[backend]
    return {
        "paths": rel_paths,
        "license": "LicenseRef-Generated",
        "pack": f"Generated: {backend}",
        "attribution": "",
        "source": f"https://huggingface.co/{b['repo']}",
        "confidence": "proven",
        "evidence": json.dumps({
            "model": b["repo"], "model_license": b["license"], "revision": revision, "prompt": prompt, "seed": seed, "params": params,
            "sha256": {n: sha256(p) for n, p in files.items()}, "generated_at": int(time.time()), "policy": info.get("policy", "commercial"),
            "warnings": info.get("warnings", []),
        }, sort_keys=True),
    }


def append(manifest_dir: Path, subdir: str, rec: Dict[str, Any]) -> Path:
    """Add a record to <manifest_dir>/<subdir>/licenses.json (creating it), replacing an older record for the same paths."""
    lp = Path(manifest_dir) / subdir / "licenses.json"
    lp.parent.mkdir(parents=True, exist_ok=True)
    data = json.loads(lp.read_text(encoding="utf-8")) if lp.is_file() else {"records": []}
    data["records"] = [r for r in data.get("records", []) if set(r.get("paths", [])) != set(rec["paths"])] + [rec]
    lp.write_text(json.dumps(data, indent=2), encoding="utf-8")
    return lp


def audit(manifest_dir: Path, policy: str = "commercial") -> Dict[str, Any]:
    """Licence check of the generated records under a manifest dir (each record's model licence must still pass the policy)."""
    problems = []
    for lp in Path(manifest_dir).rglob("licenses.json"):
        for r in json.loads(lp.read_text(encoding="utf-8")).get("records", []):
            if not str(r.get("pack", "")).startswith("Generated:"):
                continue
            ev = json.loads(r.get("evidence") or "{}")
            v = licenses.check([ev.get("model_license", "")], policy)
            if not v["ok"] or not ev.get("sha256"):
                problems.append({"paths": r.get("paths"), "model": ev.get("model"), "why": [x["reason"] for x in v["blocked"]] or ["no hashes recorded"]})
    return {"ok": not problems, "problems": problems}
