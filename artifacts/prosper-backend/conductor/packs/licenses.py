"""Licensing engine: normalise license names to SPDX, classify them, check a set against a distribution
policy, scan a pack's assets for license coverage, and write the attribution file.

Prosper's users sell what they build, so the default policy is ``commercial``: permissive and
attribution licenses pass; share-alike passes with a warning; non-commercial, no-derivatives, copyleft code,
custom and unknown licenses are blocked. Every asset file must be covered by a license record.
"""
from __future__ import annotations

import json
import re
from collections import defaultdict
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional

# SPDX id -> properties.
#   commercial   may be used in a game that is sold
#   attribution  credit must ship with the game
#   share_alike  adaptations must carry the same license
#   copyleft     linking/bundling pulls the game under the license (code licenses)
#   derivatives  may be modified/adapted
LICENSES: Dict[str, Dict[str, Any]] = {
    "CC0-1.0":        {"name": "CC0 1.0 Universal", "commercial": True, "attribution": False, "share_alike": False, "copyleft": False, "derivatives": True},
    "Unlicense":      {"name": "The Unlicense", "commercial": True, "attribution": False, "share_alike": False, "copyleft": False, "derivatives": True},
    "MIT":            {"name": "MIT", "commercial": True, "attribution": True, "share_alike": False, "copyleft": False, "derivatives": True},
    "BSD-2-Clause":   {"name": "BSD 2-Clause", "commercial": True, "attribution": True, "share_alike": False, "copyleft": False, "derivatives": True},
    "BSD-3-Clause":   {"name": "BSD 3-Clause", "commercial": True, "attribution": True, "share_alike": False, "copyleft": False, "derivatives": True},
    "Apache-2.0":     {"name": "Apache 2.0", "commercial": True, "attribution": True, "share_alike": False, "copyleft": False, "derivatives": True},
    "ISC":            {"name": "ISC", "commercial": True, "attribution": True, "share_alike": False, "copyleft": False, "derivatives": True},
    "Zlib":           {"name": "zlib", "commercial": True, "attribution": False, "share_alike": False, "copyleft": False, "derivatives": True},
    "OFL-1.1":        {"name": "SIL Open Font License 1.1", "commercial": True, "attribution": True, "share_alike": False, "copyleft": False, "derivatives": True},
    "CC-BY-3.0":      {"name": "CC BY 3.0", "commercial": True, "attribution": True, "share_alike": False, "copyleft": False, "derivatives": True},
    "CC-BY-4.0":      {"name": "CC BY 4.0", "commercial": True, "attribution": True, "share_alike": False, "copyleft": False, "derivatives": True},
    "CC-BY-SA-3.0":   {"name": "CC BY-SA 3.0", "commercial": True, "attribution": True, "share_alike": True, "copyleft": False, "derivatives": True},
    "CC-BY-SA-4.0":   {"name": "CC BY-SA 4.0", "commercial": True, "attribution": True, "share_alike": True, "copyleft": False, "derivatives": True},
    "CC-BY-NC-3.0":   {"name": "CC BY-NC 3.0", "commercial": False, "attribution": True, "share_alike": False, "copyleft": False, "derivatives": True},
    "CC-BY-NC-4.0":   {"name": "CC BY-NC 4.0", "commercial": False, "attribution": True, "share_alike": False, "copyleft": False, "derivatives": True},
    "CC-BY-NC-SA-4.0": {"name": "CC BY-NC-SA 4.0", "commercial": False, "attribution": True, "share_alike": True, "copyleft": False, "derivatives": True},
    "CC-BY-ND-4.0":   {"name": "CC BY-ND 4.0", "commercial": True, "attribution": True, "share_alike": False, "copyleft": False, "derivatives": False},
    "GPL-2.0-only":   {"name": "GPL 2.0", "commercial": True, "attribution": True, "share_alike": True, "copyleft": True, "derivatives": True},
    "GPL-3.0-only":   {"name": "GPL 3.0", "commercial": True, "attribution": True, "share_alike": True, "copyleft": True, "derivatives": True},
    "AGPL-3.0-only":  {"name": "AGPL 3.0", "commercial": True, "attribution": True, "share_alike": True, "copyleft": True, "derivatives": True},
    "LGPL-3.0-only":  {"name": "LGPL 3.0", "commercial": True, "attribution": True, "share_alike": True, "copyleft": True, "derivatives": True},
    # model licenses (for the weights that generate assets): the outputs are not encumbered, but using the model is restricted
    "CreativeML-OpenRAIL-M": {"name": "CreativeML Open RAIL-M", "commercial": True, "attribution": False, "share_alike": False, "copyleft": False, "derivatives": True, "restricted_use": True},
    "OpenRAIL++":     {"name": "CreativeML Open RAIL++-M", "commercial": True, "attribution": False, "share_alike": False, "copyleft": False, "derivatives": True, "restricted_use": True},
    # an asset made by a policy-approved model: provenance (model, revision, prompt, seed, hash) is in the record's evidence
    "LicenseRef-Generated": {"name": "AI-generated (approved model)", "commercial": True, "attribution": False, "share_alike": False, "copyleft": False, "derivatives": True},
    "LicenseRef-Proprietary": {"name": "Proprietary (own work)", "commercial": True, "attribution": False, "share_alike": False, "copyleft": False, "derivatives": True},
    "LicenseRef-Unknown": {"name": "Unknown", "commercial": False, "attribution": False, "share_alike": False, "copyleft": False, "derivatives": False},
}

_ALIASES = {
    "cc0": "CC0-1.0", "cc0 1.0": "CC0-1.0", "cc-0": "CC0-1.0", "public domain": "CC0-1.0", "publicdomain": "CC0-1.0",
    "cc0-1.0": "CC0-1.0", "pd": "CC0-1.0",
    "unlicense": "Unlicense", "the unlicense": "Unlicense",
    "mit": "MIT", "mit license": "MIT", "expat": "MIT",
    "bsd": "BSD-3-Clause", "bsd-2": "BSD-2-Clause", "bsd-3": "BSD-3-Clause",
    "apache": "Apache-2.0", "apache 2": "Apache-2.0", "apache 2.0": "Apache-2.0", "apache-2": "Apache-2.0",
    "isc": "ISC", "zlib": "Zlib", "ofl": "OFL-1.1", "ofl 1.1": "OFL-1.1", "sil ofl": "OFL-1.1",
    "gpl": "GPL-3.0-only", "gpl-3.0": "GPL-3.0-only", "gpl3": "GPL-3.0-only", "gpl-2.0": "GPL-2.0-only",
    "agpl": "AGPL-3.0-only", "agpl-3.0": "AGPL-3.0-only", "lgpl": "LGPL-3.0-only", "lgpl-3.0": "LGPL-3.0-only",
    "creativeml-openrail-m": "CreativeML-OpenRAIL-M", "openrail": "CreativeML-OpenRAIL-M", "openrail-m": "CreativeML-OpenRAIL-M", "creativeml open rail-m": "CreativeML-OpenRAIL-M",
    "openrail++": "OpenRAIL++", "creativeml-openrail++": "OpenRAIL++", "creativeml open rail++-m": "OpenRAIL++",
    "generated": "LicenseRef-Generated", "ai-generated": "LicenseRef-Generated",
    "proprietary": "LicenseRef-Proprietary", "own": "LicenseRef-Proprietary", "original": "LicenseRef-Proprietary",
    "": "LicenseRef-Unknown", "unknown": "LicenseRef-Unknown", "none": "LicenseRef-Unknown",
}


def normalize(name: Optional[str]) -> str:
    """Any spelling ('CC-BY 3.0', 'cc by 4.0', 'CC BY-NC-SA 4.0', 'public domain') -> SPDX id, or
    'LicenseRef-Unknown' when it is not recognised."""
    raw = (name or "").strip()
    low = re.sub(r"\s+", " ", raw.lower())
    if low in _ALIASES:
        return _ALIASES[low]
    if raw in LICENSES:
        return raw
    for spdx in LICENSES:
        if spdx.lower() == low:
            return spdx
    m = re.match(r"^cc[ -]?by((?:[ -]?(?:nc|nd|sa))*)[ -]?(\d\.\d)$", low)
    if m:
        mods = "".join(f"-{x.upper()}" for x in re.findall(r"nc|nd|sa", m.group(1)))
        cand = f"CC-BY{mods}-{m.group(2)}"
        return cand if cand in LICENSES else "LicenseRef-Unknown"
    return "LicenseRef-Unknown"


def info(spdx: str) -> Dict[str, Any]:
    return LICENSES.get(normalize(spdx), LICENSES["LicenseRef-Unknown"])


POLICIES = {
    # what a user who sells their game can ship
    "commercial": {"allow_noncommercial": False, "allow_copyleft": False, "allow_share_alike": True,
                   "allow_unknown": False, "allow_no_derivatives": False},
    # a free, non-commercial game (jam entry, hobby)
    "noncommercial": {"allow_noncommercial": True, "allow_copyleft": False, "allow_share_alike": True,
                      "allow_unknown": False, "allow_no_derivatives": False},
    # open-source game: copyleft is fine
    "open": {"allow_noncommercial": False, "allow_copyleft": True, "allow_share_alike": True,
             "allow_unknown": False, "allow_no_derivatives": False},
}


def check(licenses: Iterable[str], policy: str = "commercial") -> Dict[str, Any]:
    """Judge a set of licenses. Returns {"ok", "blocked": [{license, reason}], "warnings": [...],
    "attribution_required": [spdx], "licenses": [spdx]}."""
    pol = POLICIES[policy]
    seen = sorted({normalize(x) for x in licenses})
    blocked: List[Dict[str, str]] = []
    warnings: List[str] = []
    attribution: List[str] = []
    for spdx in seen:
        p = LICENSES[spdx]
        if spdx == "LicenseRef-Unknown" and not pol["allow_unknown"]:
            blocked.append({"license": spdx, "reason": "license is unknown or not recognised"})
            continue
        if not p["commercial"] and not pol["allow_noncommercial"] and spdx != "LicenseRef-Unknown":
            blocked.append({"license": spdx, "reason": "non-commercial license: the game could not be sold"})
            continue
        if not p["derivatives"] and not pol["allow_no_derivatives"]:
            blocked.append({"license": spdx, "reason": "no-derivatives license: assets cannot be adapted or bundled into a game"})
            continue
        if p["copyleft"] and not pol["allow_copyleft"]:
            blocked.append({"license": spdx, "reason": "copyleft license: bundling it pulls the whole game under the license"})
            continue
        if p["share_alike"] and pol["allow_share_alike"]:
            warnings.append(f"{spdx}: share-alike; adapted copies of those assets must stay {spdx}")
        if p.get("restricted_use"):
            warnings.append(f"{spdx}: the model's use is restricted (no illegal, harmful or deceptive uses); the generated output is unencumbered")
        if p["attribution"]:
            attribution.append(spdx)
    return {"ok": not blocked, "blocked": blocked, "warnings": warnings,
            "attribution_required": attribution, "licenses": seen}


# ── scanning a pack ───────────────────────────────────────────────────────

ASSET_SUFFIXES = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg", ".ogg", ".mp3", ".wav", ".m4a", ".flac",
                  ".glb", ".gltf", ".fbx", ".obj", ".hdr", ".exr", ".ttf", ".otf", ".woff", ".woff2", ".ktx2"}


def _asset_manifests(root: Path) -> Iterable[Path]:
    for p in root.rglob("manifest.json"):
        if "asset_manifest" in p.parts or p.parent.name == "assets":
            yield p


def scan(root: Path) -> Dict[str, Any]:
    """License coverage of a pack directory.

    Reads every asset manifest (``meta_license`` / ``meta_attribution`` / ``meta_pack`` / ``meta_source`` per
    sourced entry) and every ``license``/``licence`` sidecar. Returns::

        {"records": [{path, license, pack, attribution, source}], "uncovered": [asset paths with no record],
         "licenses": [spdx], "files": N}
    """
    root = Path(root)
    records: List[Dict[str, str]] = []
    covered: set = set()
    for mp in _asset_manifests(root):
        try:
            data = json.loads(mp.read_text(encoding="utf-8"))
        except Exception:
            continue
        base = mp.parent
        for key in ("sourced", "assets", "entries"):
            for ent in (data.get(key) or []) if isinstance(data, dict) else []:
                lp = ent.get("local_path") or ent.get("path") or ""
                lic = ent.get("meta_license") or ent.get("license") or ""
                rec = {"path": lp, "license": normalize(lic), "raw": lic,
                       "pack": ent.get("meta_pack") or ent.get("pack") or "",
                       "attribution": ent.get("meta_attribution") or ent.get("attribution") or "",
                       "source": ent.get("meta_source") or ent.get("source") or ""}
                records.append(rec)
                if lp:
                    # local_path is relative to the folder holding ``assets/`` (or to the manifest itself)
                    for b in (base, base.parent, base.parent.parent):
                        cand = (b / lp).resolve()
                        if cand.parent.is_dir() and cand.parent != b.resolve():
                            # each entry owns its folder: files renamed from the original (tile_0089.png ->
                            # chest.png) and sibling frames or atlas json share the entry's record
                            covered.add(cand.parent)
                            if cand.exists():
                                covered.add(cand)
                            break
    # supplementary records (licenses.json): provenance for files added by hand after the asset fetch
    for lp in root.rglob("licenses.json"):
        if "node_modules" in lp.parts:
            continue
        try:
            sup = json.loads(lp.read_text(encoding="utf-8"))
        except Exception:
            continue
        for rec in sup.get("records", []) if isinstance(sup, dict) else []:
            lic = rec.get("license", "")
            conf = rec.get("confidence", "proven")
            matched = False
            for pat in rec.get("paths", []):
                for hit in list(root.glob(pat)) + list(lp.parent.glob(pat)):
                    covered.add(hit.resolve())
                    matched = True
            records.append({"path": ",".join(rec.get("paths", [])), "license": normalize(lic), "raw": lic,
                            "pack": rec.get("pack", ""), "attribution": rec.get("attribution", ""),
                            "source": rec.get("source", ""), "confidence": conf, "evidence": rec.get("evidence", ""),
                            "matched": matched})
    # directory-level sidecars: a LICENSE*/LICENCE*/CREDITS* file covers its directory tree
    sidecars: List[Path] = []
    for p in root.rglob("*"):
        if p.is_file() and re.match(r"^(licen[sc]e|credits|attribution)", p.name, re.I) and p.suffix.lower() in ("", ".txt", ".md"):
            sidecars.append(p)
            try:
                text = p.read_text(encoding="utf-8", errors="replace")[:4000]
            except Exception:
                text = ""
            m = re.search(r"(CC0|CC[- ]BY(?:[- ](?:NC|ND|SA))*[- ]\d\.\d|MIT|Apache[- ]2\.0|OFL|Public Domain)", text, re.I)
            if m and p.name.lower().startswith("licen"):
                records.append({"path": p.parent.relative_to(root).as_posix() or ".", "license": normalize(m.group(1)),
                                "raw": m.group(1), "pack": p.parent.name, "attribution": "", "source": p.name})
                # only a plain LICENSE / LICENSE.txt speaks for its folder; LICENSE-<pack>.txt is a copy kept for
                # the record (the files it applies to are named in licenses.json)
                if re.match(r"^licen[sc]e(\.(txt|md))?$", p.name, re.I):
                    covered.add(p.parent.resolve())
    uncovered: List[str] = []
    files = 0
    for p in root.rglob("*"):
        if not p.is_file() or p.suffix.lower() not in ASSET_SUFFIXES:
            continue
        rel = p.relative_to(root)
        if any(part in ("node_modules", ".godot", "__pycache__") for part in rel.parts):
            continue
        files += 1
        rp = p.resolve()
        if rp in covered or any(par in covered for par in rp.parents):
            continue
        uncovered.append(rel.as_posix())
    return {"records": records, "uncovered": sorted(uncovered),
            "licenses": sorted({r["license"] for r in records}), "files": files}


def audit(root: Path, policy: str = "commercial", declared: Optional[Iterable[str]] = None) -> Dict[str, Any]:
    """scan() + check(). ``declared`` adds licenses the manifest names. An asset file with no license record
    blocks (unless the policy allows unknown licenses); an attribution license needs a named author; an inferred
    record is a warning."""
    s = scan(root)
    c = check(list(s["licenses"]) + list(declared or []), policy)
    c.update({"uncovered": s["uncovered"], "files": s["files"], "records": s["records"]})
    if s["uncovered"] and not POLICIES[policy]["allow_unknown"]:
        c["blocked"].append({"license": "LicenseRef-Unknown",
                             "reason": f"{len(s['uncovered'])} asset file(s) have no license record: "
                             + ", ".join(s["uncovered"][:3]) + (" ..." if len(s["uncovered"]) > 3 else "")})
    for r in s["records"]:
        if LICENSES[r["license"]]["attribution"]:
            who = (r.get("attribution") or "").strip()
            if not who or re.match(r"^(unknown|n/?a|none|artistname)\b", who, re.I):
                c["blocked"].append({"license": r["license"], "reason": f"{r.get('path') or r.get('pack')}: attribution is "
                                     f"required but the author is not named ({who or 'empty'!r})"})
        if r.get("confidence") == "inferred":
            c["warnings"].append(f"{r.get('path')}: license {r['license']} is inferred, not proven ({r.get('evidence', '')[:120]})")
        if r.get("matched") is False:
            c["warnings"].append(f"licenses.json record matches no file: {r.get('path')}")
    c["ok"] = not c["blocked"]
    return c


def attribution_markdown(records: List[Dict[str, str]], title: str = "Credits") -> str:
    """The ATTRIBUTIONS.md a shipped game carries: one block per license, grouped by source pack."""
    by_lic: Dict[str, Dict[str, set]] = defaultdict(lambda: defaultdict(set))
    for r in records:
        by_lic[r["license"]][(r.get("pack") or r.get("source") or "unnamed")].add(r.get("attribution") or "")
    out = [f"# {title}", ""]
    for spdx in sorted(by_lic):
        p = LICENSES.get(spdx, LICENSES["LicenseRef-Unknown"])
        note = "attribution required" if p["attribution"] else "no attribution required; listed for transparency"
        out += [f"## {p['name']} ({spdx}) — {note}", ""]
        for pack in sorted(by_lic[spdx]):
            credit = "; ".join(sorted(a for a in by_lic[spdx][pack] if a))
            out.append(f"- {pack}" + (f" — {credit}" if credit else ""))
        out.append("")
    return "\n".join(out).rstrip() + "\n"
