"""Roblox assembly: merge the units' Luau into one Rojo project that conductor.roblox_verify can check.

Each unit writes under its own directory in the Rojo layout:

    units/<unit>/src/shared/**    ReplicatedStorage.Shared   (pure rules + remotes)
    units/<unit>/src/server/**    ServerScriptService.Server
    units/<unit>/src/client/**    StarterPlayerScripts.Client
    units/<unit>/tests/*.spec.luau

assemble() copies them into one tree, keeps a file -> unit provenance so a failure is attributed to the unit
that wrote the file, and supplies default.project.json when no unit did.
"""
from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any, Dict, List

TEMPLATE = Path(__file__).parent / "roblox_templates" / "default.project.json"
_LUAU = (".luau", ".lua")


def assemble(units_dir: Path, out_dir: Path) -> Dict[str, Any]:
    units_dir, out_dir = Path(units_dir), Path(out_dir)
    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True)
    provenance: Dict[str, str] = {}
    conflicts: List[str] = []
    project_from = None
    for unit in sorted(p for p in units_dir.iterdir() if p.is_dir() and not p.name.startswith((".", "_"))):
        for sub in ("src", "tests"):
            root = unit / sub
            if not root.is_dir():
                continue
            for f in sorted(root.rglob("*")):
                if not f.is_file() or (sub == "tests" and not f.name.endswith(".spec.luau")):
                    continue
                if sub == "src" and f.suffix not in _LUAU:
                    continue
                rel = f"{sub}/{f.relative_to(root).as_posix()}"
                if rel in provenance:
                    conflicts.append(f"{rel} is written by both {provenance[rel]} and {unit.name}")
                    continue
                dst = out_dir / rel
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(f, dst)
                provenance[rel] = unit.name
        own = unit / "default.project.json"
        if own.is_file() and (project_from is None or unit.name == "integration_pass"):
            project_from = own
    shutil.copyfile(project_from or TEMPLATE, out_dir / "default.project.json")
    (out_dir / "provenance.json").write_text(json.dumps(provenance, indent=1), encoding="utf-8")
    return {"files": len(provenance), "conflicts": conflicts, "provenance": provenance,
            "units": sorted(set(provenance.values())), "project_file": "unit" if project_from else "template"}


def owner_of(rel_path: str, provenance: Dict[str, str]) -> str:
    """The unit that wrote `rel_path` ('' when unknown)."""
    return provenance.get(rel_path.replace("\\", "/"), "")


def owners_of_failures(result: Dict[str, Any], provenance: Dict[str, str]) -> List[str]:
    """Units to regenerate for a roblox_verify result: the authors of the files with type errors, and of the
    specs (and the modules they exercise) that failed."""
    owners: List[str] = []

    def add(u: str) -> None:
        if u and u not in owners:
            owners.append(u)

    for d in result.get("diagnostics", []):
        if d.get("kind") in ("TypeError", "SyntaxError"):
            add(owner_of(d.get("file", ""), provenance))
    for t in result.get("failed_tests", []):
        spec = t.get("name", "").split(":", 1)[0].strip()
        add(owner_of("tests/" + spec, provenance))
    return owners
