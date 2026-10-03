"""Agent skills generated from the catalogue, so they stay true: one per game family (how the loop works, which pack to start from,
which knobs matter, what the play gate checks and how it fails) and one per Node service pack (ports, environment, databases and the
HTTP routes parsed from the source). Each is a folder with a ``SKILL.md`` (YAML front matter: name, description).

    python -m conductor.packs skills [--out DIR]       # default DIR = <repo>/skills
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional

from . import registry

GATE_NOTES = {
    "phaser": [
        "The Phaser play gate loads the game in headless Chromium and judges it in three layers: **liveness** (frames advance, the canvas is not blank), **agency** (input changes the game) and **progress** (something can be achieved).",
        "It also runs an **idle check**: a player who does nothing must not be killed or have the run end by itself within about 4 seconds. Enemies that converge on the player at spawn fail this; give a spawn grace and a hit invulnerability (see `phaser.adventure.small`).",
        "Typical verdicts: `blank-render` (nothing drawn: scene never started or textures missing), `missing-assets` (a texture or sound key was not loaded), `game-error` (a console error, often a missing texture key), `no-agency` (input moves nothing).",
        "Fix failures in the template or pipeline, never by hand-editing one generated game.",
    ],
    "threejs": [
        "The 3D play gate is state-based (software rendering runs at a few frames a second, so it never judges smoothness): the game reports `window.__prosper` through the pipeline-owned probe in `prosper/prosper-probe.js` (do not remove it).",
        "It needs: a booted scene with frames (`no-state` otherwise), more than a handful of colours on the canvas (`blank-render`), a menu that Enter/Space/click leaves (`no-start`), at least one object marked `userData.body = true` (`no-world`), and W/arrows/mouse that move a body or the camera (`no-response`).",
        "Console errors fail the gate (`game-error`); an add-on that throws at install is a real failure (the gate caught `day_night` reading a city that did not exist yet).",
        "Co-op runs through the Celaris relay with `?online=1`; every template mirrors its player actions as short string events.",
    ],
}


def _knob_union(templates: List[Dict[str, Any]]) -> List[str]:
    seen: Dict[str, Dict[str, Any]] = {}
    for m in templates:
        for k in m.get("knobs") or []:
            seen.setdefault(k["name"], {**k, "in": []})["in"].append(m["id"])
    rows = []
    for name, k in sorted(seen.items()):
        rng = f"{k.get('min', '')}..{k.get('max', '')}" if k["type"] in ("int", "float") else (" / ".join(map(str, k.get("choices", []))) if k["type"] == "choice" else "text")
        rows.append(f"| `{name}` | {k['type']} | {rng} | {k.get('doc', '')} | {', '.join(i.split('.', 1)[1] for i in k['in'])} |")
    return rows


def family_skill(family: str, templates: List[Dict[str, Any]], addons: List[Dict[str, Any]], engine: str) -> str:
    from conductor import game_families as gf
    is3d = family.startswith("3d:")
    desc = (gf.describe_3d(family[3:]) if is3d else gf.describe(family)) or family
    gated = [m for m in templates if (m.get("verified") or {}).get("level", "none") != "none" and not m.get("failing")]
    order = {"small": 0, "medium": 1, "large": 2}
    start = min(gated, key=lambda m: order.get(m.get("scale") or "small", 0)) if gated else None
    name = f"prosper-{family.replace(':', '-').replace('_', '-')}"
    L = ["---", f"name: {name}", f"description: Build and customise {desc.split(':')[0].lower()} games with Prosper's {family} templates: which template to start from, its knobs, add-ons, and how the play gate judges it.", "---", "",
         f"# {family} ({engine})", "", desc + ".", "", "## Templates", "", "| template | scale | verified | knobs |", "|---|---|---|---|"]
    for m in sorted(templates, key=lambda m: (order.get(m.get("scale") or "small", 0), m["id"])):
        v = (m.get("verified") or {}).get("level", "none")
        L.append(f"| `{m['id']}` | {m.get('scale') or ''} | {'**failing**' if m.get('failing') else v} | {len(m.get('knobs') or [])} |")
    L.append("")
    if start:
        L += [f"**Start from `{start['id']}`**: it passes the real play gate. Bigger sizes are the same template with add-ons composed in, never a rewrite.", ""]
    rows = _knob_union(templates)
    if rows:
        L += ["## Knobs", "", "Change these in `asset_manifest/config.json`; each has a safe range and the gate is the check that a change still plays.", "",
              "| knob | type | range | meaning | in |", "|---|---|---|---|---|", *rows, ""]
    if addons:
        L += ["## Add-ons", ""] + [f"- `{a['id']}` — {a.get('summary', '')}" for a in addons] + [""]
    L += ["## How the play gate judges it", ""] + [f"- {n}" for n in GATE_NOTES.get(engine, [])] + [""]
    L += ["## Rules that always apply", "", "- Every asset needs a licence record (`licenses.json`); the commercial policy blocks non-commercial, custom and unknown licences.",
          "- Re-run `python -m conductor.packs regress <id>` after any change; re-run `python -m conductor.packs migrate` and `validate`.", "",
          "---", "_Generated by `python -m conductor.packs skills`; do not edit by hand._", ""]
    return "\n".join(L)


_ROUTE = re.compile(r"""\b(?:app|router|api)\s*\.\s*(get|post|put|patch|delete|all|use)\s*\(\s*(['"`])(/[^'"`]*)\2""")


def parse_routes(src: str) -> List[Dict[str, str]]:
    """HTTP routes declared as app.get('/x', ...) / router.post('/y', ...) in a service's source."""
    out, seen = [], set()
    for m in _ROUTE.finditer(src):
        method, path = m.group(1).upper(), m.group(3)
        if method == "USE" and path == "/":
            continue
        if (method, path) not in seen:
            seen.add((method, path)); out.append({"method": method, "path": path})
    return out


def service_skill(m: Dict[str, Any], repo: Path) -> str:
    svc = m.get("service") or {}
    L = ["---", f"name: {m['id'].replace('.', '-')}", f"description: Run and call the {m.get('name', m['id'])} service pack ({', '.join(svc.get('ports', []))}): environment, databases and HTTP routes.", "---", "",
         f"# {m.get('name') or m['id']} (`{m['id']}`)", "", m.get("summary", ""), ""]
    L += ["## Run", "", f"- Ports: {', '.join(f'`{p}`' for p in svc.get('ports', [])) or 'none'}", f"- Databases: {', '.join(svc.get('db', [])) or 'none'}",
          "- Needs: " + (", ".join(f"`{r['id']}`" for r in m.get("requires") or []) or "nothing"), "",
          "Environment variables the services read:", "", *([f"- `{e}`" for e in svc.get("env", [])] or ["- none"]), "",
          "Smoke test: `PROSPER_PACK_SOURCES=<repo> python -m conductor.packs smoke " + m["id"] + "` boots each service with its databases unreachable and checks it binds its port, answers HTTP and stays up.", ""]
    for rel in svc.get("paths", []):
        d = repo / rel
        if not d.is_dir() or "_shared" in rel:
            continue
        routes: List[Dict[str, str]] = []
        for f in sorted(d.rglob("*.js")):
            if "node_modules" in f.parts or f.stat().st_size > 400_000:
                continue
            routes += [r for r in parse_routes(f.read_text(encoding="utf-8", errors="ignore")) if r not in routes]
        L += [f"## {d.name}", ""]
        if routes:
            L += ["| method | path |", "|---|---|", *[f"| {r['method']} | `{r['path']}` |" for r in routes], ""]
        else:
            L += ["No `app.<method>('/path')` routes found by the parser.", ""]
    L += ["---", "_Generated by `python -m conductor.packs skills`; do not edit by hand._", ""]
    return "\n".join(L)


def write_all(out: Optional[Path] = None) -> Dict[str, List[Path]]:
    entries = registry.discover()
    packs = registry.primary(entries)
    out = Path(out) if out else registry.BACKEND.parents[1] / "skills"
    written: Dict[str, List[Path]] = {"family": [], "service": []}
    by_family: Dict[str, List[Dict[str, Any]]] = {}
    for m in packs.values():
        if m.get("kind") == "template" and m.get("family") not in (None, "", "unknown", "3d:unknown") and not m["id"].startswith("?"):
            by_family.setdefault(m["family"], []).append(m)
    for fam, tpls in sorted(by_family.items()):
        engine = tpls[0]["engine"]
        addon_ids = {r["id"] for t in tpls for r in t.get("requires") or []}
        ads = [a for a in packs.values() if a.get("kind") == "addon" and (a["id"] in addon_ids or (a.get("family") or "").replace("3d:", "") == fam.replace("3d:", ""))
               and a["id"] not in (registry.HOST_ID, registry.HOST_ID_3D)]
        d = out / ("prosper-" + fam.replace(":", "-").replace("_", "-"))
        d.mkdir(parents=True, exist_ok=True)
        (d / "SKILL.md").write_text(family_skill(fam, tpls, sorted(ads, key=lambda a: a["id"]), engine), encoding="utf-8")
        written["family"].append(d / "SKILL.md")
    for pid, m in sorted(packs.items()):
        if m.get("kind") != "service" or not any(p.startswith("services/") and "_shared" not in p for p in (m.get("service") or {}).get("paths", [])):
            continue
        e = entries[pid][0]
        d = out / pid.replace(".", "-")
        d.mkdir(parents=True, exist_ok=True)
        (d / "SKILL.md").write_text(service_skill(m, e.content), encoding="utf-8")
        written["service"].append(d / "SKILL.md")
    return written
