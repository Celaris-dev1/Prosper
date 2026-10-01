"""Carving a source repo into packs: grouping, derived dependencies, cycle detection, export, node lint."""
import json
import shutil
from pathlib import Path

import pytest

from conductor.packs import celaris as C
from conductor.packs import manifest as mf
from conductor.packs import node_lint, registry as R


def _svc(repo: Path, name: str, port: int, calls=(), env=(), db=""):
    d = repo / "services" / name
    d.mkdir(parents=True)
    lines = ["const express = require('express');", "const { jwtSecret } = require('../_shared/secrets');",
             f"const PORT = process.env.{name.split('-')[0].upper()}_PORT || {port};", "const JWT_SECRET = jwtSecret();"]
    if db == "mongo":
        lines.append("const { MongoClient } = require('mongodb');")
    for c in calls:
        lines.append(f"axios.get('http://localhost:{c}/x');")
    for e in env:
        lines.append(f"const _{e} = process.env.{e};")
    lines += ["const app = express();", "app.get('/health', (q, r) => r.json({}));", "app.post('/things', (q, r) => r.json({}));",
              "app.listen(PORT);"]
    (d / "index.js").write_text("\n".join(lines) + "\n")
    (d / "package.json").write_text(json.dumps({"name": name, "main": "index.js", "dependencies": {"express": "4", "mongodb": "6"}}))


@pytest.fixture
def repo(tmp_path, monkeypatch):
    r = tmp_path / "celaris"
    (r / "services" / "_shared").mkdir(parents=True)
    (r / "services" / "_shared" / "secrets.js").write_text("module.exports={jwtSecret:()=>'x'};\n")
    (r / "services" / "_shared" / "package.json").write_text('{"type":"commonjs"}')
    (r / ".env.example").write_text("JWT_SECRET=\n")
    # one service per real group so the group table is satisfied
    ports = {}
    for i, name in enumerate(sorted(s for _, (_, _, svcs) in C.SERVICE_GROUPS.items() for s in svcs)):
        ports[name] = 3000 + i
    monkeypatch.setattr(C, "SERVICE_GROUPS", {
        "identity": ("Accounts", "ids", ["identity-service"]),
        "inventory": ("Inventory", "inv", ["inventory-service"]),
        "market-economy": ("Market", "mkt", ["market-service"]),
    })
    monkeypatch.setattr(C, "MODULE_GROUPS", {
        "three-render": ("Render", "r", ["src/render"]),
        "three-universe": ("Universe", "u", ["src/universe"]),
    })
    _svc(r, "identity-service", 3001, db="mongo")
    _svc(r, "inventory-service", 3008, calls=[3001], env=["MONGO_URL"], db="mongo")
    _svc(r, "market-service", 3011, calls=[3008])
    (r / "src" / "render").mkdir(parents=True)
    (r / "src" / "render" / "env.ts").write_text("export const env = 1;\n")
    (r / "src" / "universe").mkdir(parents=True)
    (r / "src" / "universe" / "engine.ts").write_text("import { env } from '@/render/env';\nexport const e = env;\n")
    monkeypatch.setenv("PROSPER_PACK_SOURCES", str(r))
    monkeypatch.setattr(R, "SEEDS", tmp_path / "noseeds")
    monkeypatch.setattr(R, "ADDONS", tmp_path / "noaddons")
    monkeypatch.setattr(R, "PACKS", tmp_path / "nopacks")
    monkeypatch.setenv("PROSPER_SKILL_TEMPLATES_DIR", str(tmp_path / "notemplates"))
    return r


def test_dependencies_come_from_the_real_call_and_import_graph(repo):
    packs = C.carve(repo)
    assert {r["id"] for r in packs["celaris.inventory"]["requires"]} == {"celaris.core", "celaris.identity"}
    assert {r["id"] for r in packs["celaris.market-economy"]["requires"]} == {"celaris.core", "celaris.inventory"}
    assert {r["id"] for r in packs["celaris.three-universe"]["requires"]} == {"celaris.three-render"}
    assert packs["celaris.identity"]["service"]["ports"] == ["3001"]
    assert packs["celaris.inventory"]["service"]["db"] == ["mongo"]
    assert "MONGO_URL" in packs["celaris.inventory"]["service"]["env"] and "JWT_SECRET" in packs["celaris.identity"]["service"]["env"]
    assert packs["celaris.market-economy"]["service"]["endpoints"] == 2


def test_a_service_in_no_group_is_an_error(repo):
    _svc(repo, "orphan-service", 3999)
    with pytest.raises(SystemExit, match="orphan-service"):
        C.carve(repo)


def test_dependency_cycles_stop_the_carve(repo):
    _svc_path = repo / "services" / "identity-service" / "index.js"
    _svc_path.write_text(_svc_path.read_text() + "axios.get('http://localhost:3011/x');\n")      # identity -> market -> inventory -> identity
    with pytest.raises(SystemExit, match="cycle"):
        C.carve(repo)


def test_write_is_idempotent_and_a_change_bumps_the_version(repo):
    C.carve(repo, write=True)
    first = mf.read(repo / "packs" / "identity")
    C.carve(repo, write=True)
    assert mf.read(repo / "packs" / "identity") == first
    (repo / "services" / "identity-service" / "index.js").write_text((repo / "services" / "identity-service" / "index.js").read_text() + "// edit\n")
    C.carve(repo, write=True)
    assert mf.read(repo / "packs" / "identity")["version"] == "1.0.1"


def test_registry_finds_source_packs_and_resolves_them(repo):
    C.carve(repo, write=True)
    packs = R.primary(R.discover())
    assert {"celaris.core", "celaris.identity", "celaris.inventory", "celaris.three-render"} <= set(packs)
    assert mf.resolve("celaris.market-economy", packs)["order"] == ["celaris.core", "celaris.identity", "celaris.inventory", "celaris.market-economy"]
    assert R.validate_all() == {}


def test_export_copies_the_pack_and_its_dependencies_only(repo, tmp_path):
    C.carve(repo, write=True)
    out = tmp_path / "out"
    res = R.export("celaris.inventory", out)
    assert res["order"] == ["celaris.core", "celaris.identity", "celaris.inventory"]
    assert (out / "services" / "inventory-service" / "index.js").is_file()
    assert (out / "services" / "identity-service" / "index.js").is_file()
    assert (out / "services" / "_shared" / "secrets.js").is_file()
    assert not (out / "services" / "market-service").exists()
    lock = json.loads((out / "PACKS.lock.json").read_text())
    assert [p["id"] for p in lock["packs"]] == res["order"] and all(p["hash"] for p in lock["packs"])
    assert "MONGO_URL" in (out / "PACKS.md").read_text()


@pytest.mark.skipif(not shutil.which("node"), reason="needs node")
def test_node_lint_passes_a_clean_export_and_catches_breakage(repo, tmp_path):
    C.carve(repo, write=True)
    out = tmp_path / "out"
    R.export("celaris.market-economy", out)
    assert node_lint.check_export(out) == {}
    idx = out / "services" / "market-service" / "index.js"
    idx.write_text(idx.read_text() + "\nrequire('left-pad');\nrequire('./gone');\n")
    probs = " | ".join(p for ps in node_lint.check_export(out).values() for p in ps)
    assert "left-pad" in probs and "./gone" in probs
    idx.write_text("function (")
    assert "does not parse" in " ".join(node_lint.check_export(out)["market-service"])
