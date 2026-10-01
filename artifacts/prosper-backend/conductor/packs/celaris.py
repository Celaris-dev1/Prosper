"""Carve the Celaris repository into packs.

Celaris is a space MMO: ~40 Node microservices (Mongo / Postgres / Redis) and a three.js + React client. Its
parts are reusable on their own (accounts, market, economy, inventory, chat, guilds, a zoomable universe, planet
ground combat, a PBR ship-hull shader). This module reads the repo, groups services and client modules into
packs, derives each pack's dependencies from the real call and import graph, and writes
``<repo>/packs/<id>/pack.json``. Code stays in the Celaris repo (the source of truth); a pack lists the paths
it owns. Run again after the code changes: manifests are regenerated, and a content change bumps the version.

    python -m conductor.packs celaris /path/to/Celaris [--write]
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Dict, List, Set

from . import manifest as mf

CORE = "celaris.core"
OWN = "LicenseRef-Proprietary"

# pack name -> (title, summary, [service directories])
SERVICE_GROUPS: Dict[str, tuple] = {
    "identity": ("Accounts and identity", "Register, log in (JWT), password reset, profiles, settings, player positions. Postgres.", ["identity-service"]),
    "inventory": ("Inventory, credits and ship fitting", "Per-player credits, resources, ships, modules, blueprints, fitting and upgrades.", ["inventory-service"]),
    "market-economy": ("Market and economy", "Order-book resource exchange, module/weapon shop, price simulation, supply and demand, trade routes, economic events.", ["market-service", "economy-service"]),
    "social": ("Social: chat, friends, guilds, mail, notifications", "Real-time chat, friend graph, guilds, in-game mail, notifications, contacts.", ["chat-service", "friends-service", "guilds-service", "mail-service", "notifications-service", "contacts-service"]),
    "progression": ("Progression: quests, skills, leaderboards, journal", "Quests and bounties, skill trees, leaderboards, player journal, onboarding, player contracts, analytics.", ["quest-service", "skill-service", "leaderboards-service", "journal-service", "onboarding-service", "contracts-service", "analytics-service"]),
    "nations": ("Nations, cities and structures", "Found or join nations (alliances, wars, trade), cities, base structures and ship production.", ["nations-service", "metropolis-service", "structure-service", "production-service"]),
    "world": ("World: galaxy, movement, mining, loot", "Star systems and fleets, travel, mining, salvage, loot, world generation, collision.", ["galaxy-service", "movement-service", "mining-service", "salvage-service", "loot-service", "genesis-service", "collision-service"]),
    "combat": ("Combat, warfare, NPCs and events", "Fleet combat, city war (recon, garrison, siege), mechs, NPC factions, AI, world events.", ["combat-service", "warfare-service", "mech-service", "npc-service", "ai-service", "events-service"]),
    "platform": ("Platform: gateway, security, logging, cache, admin", "API gateway and routing, security, structured logging, cache, admin tooling, action relay.", ["gateway-service", "security-service", "logging-service", "cache-service", "admin-service", "action-service"]),
}

# pack name -> (title, summary, [paths relative to the repo root])
MODULE_GROUPS: Dict[str, tuple] = {
    "client-api": ("Client API and auth", "Typed fetch client for the gateway and the React auth context (login, signup, token storage).", ["src/services/api.ts", "src/lib/auth.tsx"]),
    "three-render": ("three.js render kit", "Space-environment lighting, shared procedural textures (glow, flare, nebula, planet), world model and seeded-noise helpers, sky/scenery helpers and procedural sound effects.", ["src/render", "src/universe/textures.ts", "src/universe/world.ts", "src/lib/spaceScenery.ts", "src/lib/sfx.ts"]),
    "three-ships": ("Ship library and PBR hull shader", "FBX/glTF ship loading, class scale ladder, hull material with paint mask, wear, glow.", ["src/ships", "tools/convert-ship-models.mjs", "public/models"]),
    "three-universe": ("Zoomable universe engine", "One continuous galaxy -> system -> operation view: stars, nebulae, planets, fleets, picking, bloom.", ["src/universe", "src/components/universe", "src/components/Starfield.tsx", "src/components/WarpEffect.tsx"]),
    "three-planet": ("Planet ground combat engine", "Procedural terrain, sky, weather, liquid and props per planet type; mech rig, weapons, damage layers, HUD.", ["src/planet", "src/components/planet"]),
    "three-city": ("Procedural megacity engine", "Dusk megacity on the planet's own terrain: towers, traffic lanes, holo billboards, grows with level.", ["src/city"]),
    "ui-panels": ("Game UI panels", "React panels: market, fleets, missions, nation, war room, leaderboard, contracts, city, hangar.", ["src/components/MarketPanel.tsx", "src/components/FleetsPanel.tsx", "src/components/MissionsPanel.tsx", "src/components/NationPanel.tsx", "src/components/WarPanel.tsx", "src/components/LeaderboardPanel.tsx", "src/components/ContractsPanel.tsx", "src/components/CityPanel.tsx", "src/components/MechsPanel.tsx", "src/components/MiningSection.tsx", "src/components/Modal.tsx"]),
}

_ENV_IGNORE = {"NODE_ENV", "PORT", "PATH", "HOME"}


def _read(p: Path) -> str:
    try:
        return p.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def analyse_service(repo: Path, svc: str, ports: Dict[str, str]) -> Dict[str, Any]:
    d = repo / "services" / svc
    text = _read(d / "index.js")                 # index.js is the entry (package.json main); *-enhanced/clean are variants
    port = ""
    for m in (re.search(r"\b(?:PORT|port)\s*=\s*(?:process\.env\.\w+\s*\|\|\s*)+(\d{4})", text), re.search(r"listen\(\s*(\d{4})", text),
              re.search(r"process\.env\.\w*PORT\w*\s*\|\|\s*(\d{4})\)?\s*;?\s*\n.*listen", text)):
        if m:
            port = m.group(1)
            break
    env = {e for e in re.findall(r"process\.env\.([A-Z][A-Z0-9_]+)", text) if e not in _ENV_IGNORE and not e.endswith("_PORT")}
    env |= set(re.findall(r"requireSecret\(\s*['\"]([A-Z0-9_]+)['\"]", text))
    if "jwtSecret()" in text:
        env.add("JWT_SECRET")
    env = sorted(env)
    db = [n for n, rx in (("postgres", r"require\('pg'\)"), ("mongo", r"mongodb|MongoClient"), ("redis", r"redis")) if re.search(rx, text, re.I)]
    calls: Set[str] = set()
    for m in re.finditer(r"localhost:(\d{4})|([a-z]+-service):\d{4}|process\.env\.([A-Z_]+)_SERVICE_URL", text):
        if m.group(1) and ports.get(m.group(1)):
            calls.add(ports[m.group(1)])
        elif m.group(2):
            calls.add(m.group(2))
        elif m.group(3):
            calls.add(m.group(3).lower().replace("_", "-") + "-service")
    calls.discard(svc)
    eps = re.findall(r"app\.(get|post|put|delete|patch)\(\s*['\"`]([^'\"`]+)", text)
    return {"port": port, "env": env, "db": db, "calls": sorted(calls), "endpoints": [f"{m.upper()} {u}" for m, u in eps], "lines": len(text.splitlines())}


def _group_of_service(svc: str) -> str:
    for g, (_, _, svcs) in SERVICE_GROUPS.items():
        if svc in svcs:
            return g
    return ""


def carve_services(repo: Path) -> Dict[str, Dict[str, Any]]:
    svc_dirs = sorted(p.name for p in (repo / "services").iterdir() if p.is_dir() and p.name.endswith("-service"))
    ports: Dict[str, str] = {}
    info: Dict[str, Dict[str, Any]] = {}
    for s in svc_dirs:
        info[s] = analyse_service(repo, s, {})
        if info[s]["port"]:
            ports[info[s]["port"]] = s
    for s in svc_dirs:
        info[s] = analyse_service(repo, s, ports)
    unassigned = [s for s in svc_dirs if not _group_of_service(s)]
    if unassigned:
        raise SystemExit(f"services not in any pack group: {unassigned}")
    out: Dict[str, Dict[str, Any]] = {}
    for g, (title, summary, svcs) in SERVICE_GROUPS.items():
        calls = {c for s in svcs for c in info[s]["calls"]}
        deps = sorted({_group_of_service(c) for c in calls if _group_of_service(c) and _group_of_service(c) != g})
        recommends: List[str] = []
        if g == "platform":                              # a gateway routes to services it does not need to run
            recommends, deps = deps, [d for d in deps if d == "identity"]
            recommends = [r for r in recommends if r not in deps]
        paths = [f"services/{s}" for s in svcs]
        out[g] = mf.new_manifest(
            id=f"celaris.{g}", name=title, kind="service", engine="node", family="", summary=summary,
            requires=[{"id": CORE, "range": "^1.0.0"}] + [{"id": f"celaris.{d}", "range": "^1.0.0"} for d in deps],
            recommends=[{"id": f"celaris.{r}", "range": "^1.0.0"} for r in recommends],
            provides=[e for s in svcs for e in [s]],
            license={"code": OWN, "assets": []},
            service={"paths": paths, "ports": sorted({info[s]["port"] for s in svcs if info[s]["port"]}),
                     "env": sorted({e for s in svcs for e in info[s]["env"]}),
                     "db": sorted({d for s in svcs for d in info[s]["db"]}),
                     "endpoints": sum(len(info[s]["endpoints"]) for s in svcs), "services": svcs,
                     "lines": sum(info[s]["lines"] for s in svcs)},
            source={"origin": "celaris", "ref": "services/"},
        )
    return out


def _imports(text: str) -> List[str]:
    return re.findall(r"""from\s+['"]([^'"]+)['"]""", text) + re.findall(r"""import\(\s*['"]([^'"]+)['"]\s*\)""", text)


def _resolve(repo: Path, base: Path, spec: str) -> str:
    """Repo-relative path a local import points at ('' for packages)."""
    if spec.startswith("@/"):
        cand = repo / "src" / spec[2:]
    elif spec.startswith("."):
        cand = (base.parent / spec)
    else:
        return ""
    for suffix in ("", ".ts", ".tsx", ".js", "/index.ts", "/index.tsx"):
        q = Path(str(cand) + suffix)
        if q.is_file():
            return q.resolve().relative_to(repo.resolve()).as_posix()
    return ""


def carve_modules(repo: Path) -> Dict[str, Dict[str, Any]]:
    def owner(rel: str) -> str:
        for g, (_, _, paths) in MODULE_GROUPS.items():
            if any(rel == p or rel.startswith(p.rstrip("/") + "/") for p in paths):
                return g
        return ""

    out: Dict[str, Dict[str, Any]] = {}
    for g, (title, summary, paths) in MODULE_GROUPS.items():
        files: List[Path] = []
        for rel in paths:
            p = repo / rel
            if p.is_dir():
                files += [f for f in p.rglob("*") if f.is_file() and f.suffix in (".ts", ".tsx", ".js", ".mjs")]
            elif p.is_file():
                files.append(p)
        deps: Set[str] = set()
        lines = 0
        for f in files:
            text = _read(f)
            lines += len(text.splitlines())
            for spec in _imports(text):
                o = owner(_resolve(repo, f, spec))
                if o and o != g:
                    deps.add(o)
        assets = [p for p in paths if p.startswith("public/")]
        out[g] = mf.new_manifest(
            id=f"celaris.{g}", name=title, kind="module", engine="threejs" if g.startswith("three") else "any",
            summary=summary, requires=[{"id": f"celaris.{d}", "range": "^1.0.0"} for d in sorted(deps)],
            license={"code": OWN, "assets": [OWN] if assets else []},
            service={"paths": paths, "lines": lines, "files": len(files)},
            source={"origin": "celaris", "ref": "src/"})
    return out


def core_manifest() -> Dict[str, Any]:
    return mf.new_manifest(
        id=CORE, name="Celaris core: shared secrets, env template, local runner", kind="service", engine="node",
        summary="services/_shared/secrets.js (no default secrets, constant-time key check), .env.example, docker-compose, scripts/start-local.sh, check-no-secrets.sh.",
        license={"code": OWN, "assets": []},
        service={"paths": ["services/_shared", ".env.example", "docker-compose.yml", "scripts/start-local.sh", "scripts/check-no-secrets.sh", "scripts/lib"],
                 "ports": [], "env": ["JWT_SECRET", "POSTGRES_PASSWORD", "MONGO_PASSWORD", "REDIS_PASSWORD", "ADMIN_KEY", "CELARIS_DEV"], "db": []},
        source={"origin": "celaris", "ref": "services/_shared"})


def carve(repo: Path, write: bool = False) -> Dict[str, Dict[str, Any]]:
    repo = Path(repo)
    packs = {CORE: core_manifest()}
    for g, m in {**carve_services(repo), **carve_modules(repo)}.items():
        packs[m["id"]] = m
    by_id = {pid: m for pid, m in packs.items()}
    cycles = [pr for pid in packs for pr in mf.resolve(pid, by_id)["problems"] if "cycle" in pr]
    if cycles:
        raise SystemExit("pack dependency cycles (regroup these):\n  " + "\n  ".join(sorted(set(cycles))))
    for pid, m in packs.items():
        d = repo / "packs" / pid.split(".", 1)[1]
        old = {}
        if (d / mf.MANIFEST).is_file():
            old = mf.read(d)
            for k in ("version", "verified"):
                m[k] = old.get(k, m[k])
        m["content"] = mf.content_hash_paths(repo, m["service"]["paths"])
        if old and old.get("content", {}).get("hash") not in ("", m["content"]["hash"], None):
            m["version"] = mf.bump(m["version"])
        if write:
            d.mkdir(parents=True, exist_ok=True)
            mf.write(d, m)
    return packs
