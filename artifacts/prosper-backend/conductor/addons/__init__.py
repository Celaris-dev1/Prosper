"""Scale-up add-ons for Phaser builds.

A build's size (small / medium / large) is met by the family's proven
template plus add-ons: finished TypeScript modules (a boss, powerups, extra
levels/waves/fights, ...) that the pipeline copies into the build verbatim
and installs from the generated GameScene. The model never rewrites them; the
glue only provides the capabilities they need (``ctx.host.provide``) and
emits the family's events (``ctx.host.emit``), per ``<family>/CAPS.md``.

Layout::

    conductor/addons/runtime/host.ts          AddonHost + AddonRunner (every build)
    conductor/addons/<family>/CAPS.md         capability + event vocabulary
    conductor/addons/<family>/<id>/addon.json {id, title, summary, scales, keywords, needs, options}
    conductor/addons/<family>/<id>/index.ts   export const addon: AddonModule

Selection: small builds get none unless the request names one (keywords);
medium gets the add-ons listing "medium"; large gets every add-on of the family.
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Dict, List, Optional

_LOADED_MTIME = __import__('os').path.getmtime(__file__)

ROOT = Path(__file__).resolve().parent
RUNTIME = ROOT / "runtime" / "host.ts"
RUNTIME_3D = ROOT / "runtime3d" / "host.js"
OUT_DIR = "integration_pass/addons"          # unit-relative, next to systems.ts
OUT_DIR_3D = "addons"                        # three.js builds keep add-ons at the unit root, next to runtime/
COMMON_PHASER = "common_phaser"              # add-ons that fit any Phaser seed wired with addons_glue.ts (listed per template in addon.json)
COMMON_3D = "common_3d"                      # add-ons that fit every three.js template (capabilities from Game.addonCaps())
RUNTIME_DIRS = ("runtime", "runtime3d", "__pycache__")


def entry_of(d: Path) -> Optional[Path]:
    """index.ts (Phaser add-ons) or index.js (three.js add-ons)."""
    for n in ("index.ts", "index.js"):
        if (d / n).is_file():
            return d / n
    return None


def is_3d(chosen_or_dir: Any) -> bool:
    """A three.js add-on is plain JS (index.js); Phaser add-ons are TypeScript."""
    d = chosen_or_dir.get("dir") if isinstance(chosen_or_dir, dict) else chosen_or_dir
    e = entry_of(Path(d)) if d else None
    return bool(e and e.suffix == ".js")


def catalog(family: str) -> List[Dict[str, Any]]:
    """Every add-on of a family (a directory with addon.json + index.ts)."""
    fdir = ROOT / (family or "")
    out: List[Dict[str, Any]] = []
    if not family or not fdir.is_dir():
        return out
    for d in sorted(fdir.iterdir()):
        meta_p, entry = d / "addon.json", entry_of(d)
        if not (meta_p.is_file() and entry):
            continue
        try:
            meta = json.loads(meta_p.read_text(encoding="utf-8"))
        except Exception as e:
            print(f"[addons] bad {meta_p}: {e}")
            continue
        meta.setdefault("id", d.name)
        meta["dir"] = d
        # index.ts is what the runtime enforces (AddonRunner.installAll), so it
        # is the one source of truth; addon.json's copy drifted and the glue was
        # told to provide a different list than the add-on required.
        ts_needs = ts_needs_of(entry)
        if ts_needs is not None:
            meta["needs"] = ts_needs
        out.append(meta)
    return out


def ts_needs_of(entry: Path) -> Optional[List[str]]:
    try:
        m = re.search(r"\bneeds\s*:\s*\[([^\]]*)\]", entry.read_text(encoding="utf-8"))
    except OSError:
        return None
    return re.findall(r"""['"]([\w$]+)['"]""", m.group(1)) if m else None


def provide_defect(glue_src: str, chosen: List[Dict[str, Any]]) -> str:
    """Fail-fast (seconds, at integration) instead of at the play gate (an hour
    later): every capability an installed add-on needs must be named in the
    glue's `ctx.host.provide({ ... })`."""
    # scene/width/height/state are pre-provided by AddonHost itself (runtime/host.ts).
    needs = sorted({c for a in chosen for c in a.get("needs", [])} - {"scene", "width", "height", "state"})
    if not needs:
        return ""
    named, dynamic = set(), False
    glue_src = re.sub(r"/\*.*?\*/|(?<![:'\"])//[^\n]*", " ", glue_src, flags=re.S)
    calls = list(re.finditer(r"\.provide\s*\(\s*(\{)?", glue_src))
    if not calls:
        return ("UNWIRED_INTEGRATION: the glue never calls ctx.host.provide({...}); the installed add-ons ("
                + ", ".join(a["id"] for a in chosen) + ") need: " + ", ".join(needs))
    for m in calls:
        if not m.group(1):
            dynamic = True      # provide(caps): keys built elsewhere, cannot judge statically
            continue
        depth, i = 1, m.end()
        while i < len(glue_src) and depth:
            depth += {"{": 1, "}": -1}.get(glue_src[i], 0)
            i += 1
        flat, d = [], 0
        for ch in glue_src[m.end():i - 1]:
            if ch in "({[":
                flat.append("(" if d == 0 else " ")
                d += 1
            elif ch in ")}]":
                d -= 1
                flat.append(" ")
            else:
                flat.append(ch if d == 0 else " ")
        named |= set(re.findall(r"""(?:^|,)\s*['"]?([A-Za-z_$][\w$]*)['"]?\s*(?=[,:(]|$)""", "".join(flat)))
    if dynamic:
        return ""
    missing = [n for n in needs if n not in named]
    if missing:
        return ("UNWIRED_INTEGRATION: ctx.host.provide({...}) must also provide " + ", ".join(missing)
                + " (each is required by an installed add-on: "
                + ", ".join(a["id"] for a in chosen if set(a.get("needs", [])) & set(missing)) + ")")
    return ""


_PIPELINE_CAPS = {"scene", "width", "height", "state"}


def unmet_addons(glue_src: str, chosen: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Add-ons the glue's ctx.host.provide({...}) does not satisfy. Empty when the keys are built
    dynamically (cannot judge). An add-on is optional polish, so the pipeline may drop these after
    the glue has had its chances instead of failing the whole build over them."""
    miss = provide_defect(glue_src, chosen)
    if not miss:
        return []
    if "never calls" in miss:
        absent = {c for a in chosen for c in a.get("needs", [])}
    else:
        absent = set(re.findall(r"[A-Za-z_$][\w$]*", miss.split("must also provide", 1)[1].split("(each", 1)[0]))
    return [a for a in chosen if (set(a.get("needs", [])) & absent) - _PIPELINE_CAPS]


def drop_addons(addons_dir: Path, chosen: List[Dict[str, Any]], dropped: List[Dict[str, Any]]) -> None:
    """Remove dropped add-ons from a generated Phaser build: their sources and their line in addons/index.ts."""
    import shutil
    ids = {a["id"] for a in dropped}
    for i in ids:
        shutil.rmtree(addons_dir / i, ignore_errors=True)
    (addons_dir / "index.ts").write_text(index_ts([a for a in chosen if a["id"] not in ids]), encoding="utf-8")


def lint(families: Optional[List[str]] = None) -> List[str]:
    """Static contract check of every add-on package; run in CI / before a launch.
    Problems: a capability read with host.cap() but missing from `needs` (throws
    at install if the glue omits it), a need that CAPS.md never documents (the glue
    model cannot know to provide it), addon.json drifting from index.ts."""
    problems: List[str] = []
    for fdir in sorted(x for x in ROOT.iterdir() if x.is_dir() and x.name not in RUNTIME_DIRS):
        if families and fdir.name not in families:
            continue
        caps_doc = (fdir / "CAPS.md").read_text(encoding="utf-8") if (fdir / "CAPS.md").is_file() else ""
        for d in sorted(fdir.iterdir()):
            if not (d / "addon.json").is_file():
                continue
            tag = f"{fdir.name}/{d.name}"
            entry = entry_of(d)
            if entry is None:
                problems.append(f"{tag}: has addon.json but no index.ts / index.js")
                continue
            src = entry.read_text(encoding="utf-8")
            ts = set(ts_needs_of(entry) or [])
            try:
                js = set(json.loads((d / "addon.json").read_text(encoding="utf-8")).get("needs", []))
            except Exception as e:
                problems.append(f"{tag}: addon.json unreadable ({e})")
                continue
            if ts != js:
                problems.append(f"{tag}: addon.json needs differ from index.ts ({sorted(ts ^ js)})")
            guarded = set(re.findall(r"host\.has\(\s*['\"](\w+)['\"]", src))
            hard = set(re.findall(r"host\.cap(?:<[^>]*>)?\(\s*['\"](\w+)['\"]", src)) - guarded
            for c in sorted(hard - ts):
                problems.append(f"{tag}: reads host.cap('{c}') but it is not in needs")
            for c in sorted(ts):
                if not re.search(r"(^|[^\w])" + re.escape(c) + r"([^\w]|$)", caps_doc):
                    problems.append(f"{tag}: need '{c}' is not documented in {fdir.name}/CAPS.md")
    return problems


def select(family: str, scale: str, description: str = "", template: str = "") -> List[Dict[str, Any]]:
    """Add-ons for a build of this family and size, with per-size options. An add-on that lists `templates`
    in addon.json only fits those templates (three.js add-ons are written against one template's capabilities)."""
    scale = (scale or "small").lower()
    text = (description or "").lower()
    chosen = []
    pool = catalog(family) + (catalog(COMMON_3D) if str(template).startswith("threejs.") else []) + (catalog(COMMON_PHASER) if str(template).startswith("phaser.") else [])
    for a in pool:
        if a.get("templates") and template and template not in a["templates"]:
            continue
        scales = [s.lower() for s in a.get("scales", ["medium", "large"])]
        asked = any(re.search(rf"\b{re.escape(k.lower())}", text) for k in a.get("keywords", []))
        if scale in scales or scale == "large" or scale == "mmo" or asked:
            opts = dict((a.get("options") or {}).get("default", {}))
            opts.update((a.get("options") or {}).get(scale, {}))
            chosen.append({**a, "opts": opts})
    return chosen


def for_plan(plan: Any) -> tuple:
    """(family, chosen add-ons) for a conductor plan: the scene generator and
    the glue prompt must agree on the same list."""
    try:
        from conductor.build_skills import plan_scale
        from conductor.game_families import family_of
        spec = plan.spec
        desc = getattr(spec, "description", "") or ""
        family = family_of(getattr(spec, "genre", "") or "", desc)
        return family, select(family, plan_scale(plan), desc)
    except Exception as e:
        print(f"[addons] selection skipped: {e}")
        return "", []


def _var(aid: str) -> str:
    return "a_" + re.sub(r"\W", "_", aid)


def index_js(chosen: List[Dict[str, Any]]) -> str:
    lines = ["// GENERATED by the pipeline: the add-ons this build installs (conductor/addons)."]
    lines += [f"import {{ addon as {_var(a['id'])} }} from './{a['id']}/index.js';" for a in chosen]
    lines += ["", "export const ADDONS = ["]
    lines += [f"  [{_var(a['id'])}, {json.dumps(a.get('opts') or {})}]," for a in chosen]
    lines += ["];", ""]
    return "\n".join(lines)


def files_3d(chosen: List[Dict[str, Any]]) -> List[tuple]:
    """(unit-relative path, content) for a three.js build: addons/host.js, addons/index.js and each add-on's sources."""
    out = [(f"{OUT_DIR_3D}/host.js", RUNTIME_3D.read_text(encoding="utf-8")), (f"{OUT_DIR_3D}/index.js", index_js(chosen))]
    for a in chosen:
        d: Path = a["dir"]
        for f in sorted(d.rglob("*.js")):
            out.append((f"{OUT_DIR_3D}/{a['id']}/{f.relative_to(d).as_posix()}", f.read_text(encoding="utf-8")))
    return out


def index_ts(chosen: List[Dict[str, Any]]) -> str:
    lines = ["// GENERATED by the pipeline: the add-ons this build installs (conductor/addons).",
             "import type { AddonModule } from './host';"]
    lines += [f"import {{ addon as {_var(a['id'])} }} from './{a['id']}/index';" for a in chosen]
    lines += ["", "export const ADDONS: Array<[AddonModule, Record<string, any>]> = ["]
    lines += [f"  [{_var(a['id'])}, {json.dumps(a.get('opts') or {})}]," for a in chosen]
    lines += ["];", ""]
    return "\n".join(lines)


def files(chosen: List[Dict[str, Any]]) -> List[tuple]:
    """(unit-relative path, content) for host.ts, index.ts and each add-on's sources."""
    if chosen and all(is_3d(a) for a in chosen):
        return files_3d(chosen)
    out = [(f"{OUT_DIR}/host.ts", RUNTIME.read_text(encoding="utf-8")),
           (f"{OUT_DIR}/index.ts", index_ts(chosen))]
    for a in chosen:
        d: Path = a["dir"]
        for f in sorted(d.rglob("*.ts")):
            out.append((f"{OUT_DIR}/{a['id']}/{f.relative_to(d).as_posix()}", f.read_text(encoding="utf-8")))
    return out


def glue_block(family: str, chosen: List[Dict[str, Any]]) -> str:
    """What the glue must do for the chosen add-ons (appended to the glue prompt)."""
    if not chosen:
        return ""
    caps_p = ROOT / family / "CAPS.md"
    needs = sorted({c for a in chosen for c in a.get("needs", [])})
    parts = [
        "",
        "ADD-ONS (already written and installed for you after setup(); do NOT implement these features yourself):",
    ]
    parts += [f"- {a['id']}: {a.get('summary', a.get('title', ''))}" for a in chosen]
    parts += [
        "They reach the game only through ctx.host. In setup(), once the objects exist, call",
        "  ctx.host.provide({ " + ", ".join(needs) + " })",
        "with the real objects/functions (every one is REQUIRED — a missing capability fails the build),",
        "and call ctx.host.emit(event, ...) when these things happen in your code, as listed below.",
    ]
    if caps_p.is_file():
        parts += ["", caps_p.read_text(encoding="utf-8").strip()]
    return "\n".join(parts) + "\n"
