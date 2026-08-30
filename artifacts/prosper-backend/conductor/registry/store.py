"""Contract Registry — the typed seam between units.

Contracts (OpenAPI specs, JSON Schemas, SQL DDL, shared TS types) live on
disk under <workspace>/projects/<project_id>/contracts/. They are versioned
by file suffix (foo.v1.yaml, foo.v2.yaml). Units consume contracts as
read-only inputs; mutations go through the Stitcher's change-request flow.
"""
from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from ..models import Contract, ContractKind


_EXT = {
    ContractKind.OPENAPI:    ".yaml",
    ContractKind.JSONSCHEMA: ".json",
    ContractKind.SQL:        ".sql",
    ContractKind.TYPES:      ".ts",
}


@dataclass
class ContractRegistry:
    root: Path = Path("./contracts")

    def __post_init__(self) -> None:
        self.root = Path(self.root)
        self.root.mkdir(parents=True, exist_ok=True)

    def _path(self, contract_id: str, kind: ContractKind, version: int) -> Path:
        return self.root / f"{contract_id}.v{version}{_EXT[kind]}"

    def latest_version(self, contract_id: str) -> int:
        existing = sorted(self.root.glob(f"{contract_id}.v*"))
        if not existing:
            return 0
        versions = []
        for p in existing:
            stem = p.stem
            if ".v" not in stem:
                continue
            try:
                versions.append(int(stem.rsplit(".v", 1)[1]))
            except ValueError:
                continue
        return max(versions) if versions else 0

    def write(self, c: Contract) -> Path:
        path = self._path(c.id, c.kind, c.version)
        path.write_text(c.body, encoding="utf-8")
        return path

    def read(self, contract_id: str, version: Optional[int] = None) -> Optional[str]:
        v = version or self.latest_version(contract_id)
        if v == 0:
            return None
        for kind in ContractKind:
            p = self._path(contract_id, kind, v)
            if p.exists():
                return p.read_text(encoding="utf-8")
        return None

    def list_ids(self) -> list[str]:
        ids: set[str] = set()
        for p in self.root.iterdir():
            if not p.is_file():
                continue
            stem = p.stem
            if ".v" in stem:
                ids.add(stem.rsplit(".v", 1)[0])
        return sorted(ids)

    def bundle_for_unit(self, contract_ids: list[str]) -> str:
        chunks: list[str] = []
        for cid in contract_ids:
            body = self.read(cid)
            if body is None:
                chunks.append(f"# MISSING contract: {cid}\n")
                continue
            v = self.latest_version(cid)
            chunks.append(f"# ===== contract: {cid} (v{v}) =====\n{body}\n")
        return "\n".join(chunks)
