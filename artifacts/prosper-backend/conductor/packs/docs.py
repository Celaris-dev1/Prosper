"""Per-pack documentation generated from the manifests, so it cannot drift from what the pack really is: what it is, how to play it,
its customisation knobs, the add-ons that fit it, its credits and licences, and how it was verified.

    python -m conductor.packs docs [ID ...] [--out DIR]       # default DIR = <repo>/Docs/templates
"""
from __future__ import annotations

import json
import re
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

from . import licenses, manifest as mf, registry, store


def _knob_rows(m: Dict[str, Any]) -> List[str]:
    rows = []
    for k in m.get("knobs") or []:
        if k["type"] in ("int", "float"):
            rng = f"{k.get('min', '')} to {k.get('max', '')}".strip()
        elif k["type"] == "choice":
            rng = " / ".join(map(str, k.get("choices", [])))
        else:
            rng = "text"
        rows.append(f"| `{k['name']}` | {k['type']} | `{k['default']}` | {rng} | {k.get('doc', '')} |")
    return rows


def _controls(e: registry.Entry) -> List[str]:
    """Help lines the game itself shows on its menu (3D templates declare them in main.js as help: [[keys, what], ...])."""
    out: List[str] = []
    main = e.content / "integration_pass" / "main.js"
    if main.is_file():
        txt = main.read_text(encoding="utf-8", errors="ignore")
        m = re.search(r"help:\s*\[(.*?)\]\s*,\s*theme", txt, flags=re.S)
        if m:
            out = [f"- **{a}**: {b}" for a, b in re.findall(r"\[\s*'([^']+)'\s*,\s*'([^']+)'\s*\]", m.group(1))]
    return out


def _fits(pid: str, entries: Optional[Dict[str, List[registry.Entry]]]) -> List[str]:
    """The templates an add-on was written for: addon.json is the source of truth (the manifest only mirrors it)."""
    for e in (entries or {}).get(pid, []):
        f = e.dir / "addon.json"
        if f.is_file():
            return list(json.loads(f.read_text(encoding="utf-8")).get("templates") or [])
    return []


def _addons_for(m: Dict[str, Any], packs: Dict[str, Dict[str, Any]], entries: Optional[Dict[str, List[registry.Entry]]] = None) -> List[str]:
    out = []
    included = {r["id"] for r in m.get("requires") or []}
    for pid, a in sorted(packs.items()):
        if a.get("kind") != "addon" or pid in (registry.HOST_ID, registry.HOST_ID_3D):
            continue
        if pid in included:
            out.append(f"- `{pid}` (included) — {a.get('summary', '')}")
        elif m["id"] in _fits(pid, entries):
            scales = ", ".join(a.get("scales") or []) or "any size"
            out.append(f"- `{pid}` (can be added; compose a medium/large build with `python -m conductor.addons compose`) — {a.get('summary', '')}")
    return out


def render(e: registry.Entry, packs: Dict[str, Dict[str, Any]], entries: Optional[Dict[str, List[registry.Entry]]] = None) -> str:
    m = e.manifest
    lic = licenses.scan(e.content)
    desc = ""
    sk = e.dir / "SKILL.json"
    if sk.is_file():
        desc = json.loads(sk.read_text(encoding="utf-8")).get("description", "")
    v = m.get("verified") or {}
    terms = store.terms(m)
    L = [f"# {m.get('name') or m['id']}", "", f"`{m['id']}` · v{m['version']} · {m.get('engine')} · {m.get('family') or 'n/a'} · {m.get('scale') or 'n/a'}", "",
         (desc or m.get("summary", "")), ""]
    ctl = _controls(e)
    if ctl:
        L += ["## How to play", "", *ctl, ""]
    L += ["## Customisation knobs", ""]
    rows = _knob_rows(m)
    if rows:
        L += ["Edit `asset_manifest/config.json` (the agent edits config, not code). Every knob below has a safe range.", "",
              "| knob | type | default | range | what it does |", "|---|---|---|---|---|", *rows, ""]
    else:
        L += ["This pack declares no knobs yet.", ""]
    ad = _addons_for(m, packs, entries)
    if ad:
        L += ["## Add-ons", "", *ad, ""]
    L += ["## Credits and licences", "", f"Code: `{(m.get('license') or {}).get('code', '')}`. Assets: {', '.join(lic['licenses']) or 'none'}. "
          f"Uncovered files: {len(lic['uncovered'])}.", ""]
    named = [r for r in lic["records"] if r.get("attribution") or str(r.get("source", "")).startswith("http")]   # a folder-level LICENSE sidecar only names its folder
    credits = "\n".join(licenses.attribution_markdown(named, "Asset credits").splitlines()[1:]).strip()   # drop the title line
    L += [credits or "No third-party assets.", ""]
    L += ["## Verification", "", f"Level `{v.get('level', 'none')}`" + (f", gate `{v.get('gate')}`" if v.get("gate") else "")
          + (f", at {time.strftime('%Y-%m-%d', time.gmtime(v['at']))}" if v.get("at") else "") + (", **currently failing**" if m.get("failing") else "") + ".", ""]
    if terms["price_usd"] or terms["tier"] != "free":
        L += ["## Store", "", f"Price ${terms['price_usd']}, requires the **{terms['tier']}** licence tier.", ""]
    L += ["---", "_Generated from `pack.json` by `python -m conductor.packs docs`; do not edit by hand._", ""]
    return "\n".join(L)


def write_all(ids: Optional[List[str]] = None, out: Optional[Path] = None) -> List[Path]:
    entries = registry.discover()
    packs = registry.primary(entries)
    out = Path(out) if out else registry.BACKEND.parents[1] / "Docs" / "templates"
    out.mkdir(parents=True, exist_ok=True)
    written = []
    for pid in sorted(packs):
        if packs[pid]["kind"] != "template" or (ids and pid not in ids) or pid.startswith("?"):
            continue
        e = entries[pid][0]
        e = next((x for x in entries[pid] if x.origin == "seed"), e)
        p = out / f"{pid}.md"
        p.write_text(render(e, packs, entries), encoding="utf-8")
        written.append(p)
    index = ["# Templates", "", "| template | engine | family | scale | verified | knobs |", "|---|---|---|---|---|---|"]
    for pid in sorted(packs):
        m = packs[pid]
        if m["kind"] == "template" and not pid.startswith("?"):
            v = (m.get("verified") or {}).get("level", "none")
            index.append(f"| [{pid}]({pid}.md) | {m['engine']} | {m.get('family') or ''} | {m.get('scale') or ''} | {'**failing**' if m.get('failing') else v} | {len(m.get('knobs') or [])} |")
    (out / "README.md").write_text("\n".join(index) + "\n", encoding="utf-8")
    return written
