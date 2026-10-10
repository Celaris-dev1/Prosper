"""Brief-match lint: does a finished build show THIS spec's game, or leftovers from another project?

A build can boot, reach a playing scene and pass every play gate while its menu says "Bench Breakout Plus" and the game is a space
shooter (the spec asked for a desert zombie shooter). These checks are deterministic and cheap:

  foreign-title   a string in the build's own source equals or contains another project's/template's title
  title-missing   none of the spec's title appears in the build's source strings
  bad-text        NaN / undefined / [object Object] in a literal that is shown to the player
  runtime-*       the same checks on the text the game actually displays (a probe collects it)

    python -m conductor.brief_lint <units_dir> --title "Swarm 029 Cooking Quiz" [--known titles.json]

Switches (all off by default):
  PROSPER_BRIEF_GUARD=1        lint after the play gate; a copied title is swapped for the spec title (fix_titles) and the lint run
                               again, anything left fails the build into the repair loop; builder memory snippets that name another
                               project are dropped (isolate_crystals). PROSPER_BRIEF_LINT=1 is the older name for the same switch.
  PROSPER_RETRIEVAL_ISOLATE=1  only the memory snippet filter, without the lint.
  PROSPER_BRIEF_VISION=1       conductor.brief_vision: screenshots of the built game judged against the brief by a vision model.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Set

SKIP_DIRS = {"node_modules", "prosper", "runtime", "asset_manifest", "contracts", "debug", "repair", "judge_frames", "addons",
             "_stale_units", "dist", "vendor", ".git"}
SKIP_FILES = {"main.js", "phaser.min.js", "phaser-shim.js", "ATTRIBUTIONS.md"}
EXTS = {".ts", ".js", ".json", ".html"}
# Strings that look like another run's name even when it is not in the known-titles list.
GENERIC_FOREIGN = [re.compile(p, re.I) for p in (r"\bswarm\s*0?\d{2,3}\b", r"\bbench\s+\w+", r"\bpipeline\s+test\b", r"\bt\d+\s+test\b")]
BAD_TEXT = re.compile(r"\bNaN\b|\bundefined\b|\[object Object\]")
_LIT = re.compile(r"""(?:'((?:[^'\\\n]|\\.){3,120})'|"((?:[^"\\\n]|\\.){3,120})"|`((?:[^`\\]|\\.){3,160})`)""")


def _norm(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", s.lower()).strip()


def source_strings(units: Path) -> List[Dict[str, str]]:
    out: List[Dict[str, str]] = []
    for p in sorted(Path(units).rglob("*")):
        if not p.is_file() or p.suffix not in EXTS or p.name in SKIP_FILES:
            continue
        if any(part in SKIP_DIRS for part in p.relative_to(units).parts[:-1]):
            continue
        try:
            txt = p.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        if len(txt) > 400_000:
            continue
        for m in _LIT.finditer(txt):
            s = next(g for g in m.groups() if g is not None)
            out.append({"file": str(p.relative_to(units)), "text": s})
    return out


def known_titles(extra: Iterable[str] = (), db: Optional[str] = "/workspace/conductor/state.db") -> Set[str]:
    """Titles of every other project/template this tree has seen: conductor projects, seed names, bench specs."""
    titles: Set[str] = set(t for t in extra if t)
    if db and Path(db).is_file():
        try:
            import sqlite3
            con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
            titles.update(r[0] for r in con.execute("select title from projects") if r[0])
        except Exception:
            pass
    root = Path(__file__).resolve().parents[1]
    for f in (root / "scripts" / "bench_specs.json",):
        try:
            d = json.loads(f.read_text(encoding="utf-8"))
            titles.update(x.get("title", "") for x in (d if isinstance(d, list) else d.get("specs", [])) if isinstance(x, dict))
        except Exception:
            pass
    from core.protected_assets import seeds_dir
    for sk in seeds_dir().glob("*/SKILL.json"):
        try:
            titles.add(json.loads(sk.read_text(encoding="utf-8")).get("name", ""))
        except Exception:
            pass
    return {t for t in titles if t and len(_norm(t)) >= 6}


def lint_texts(texts: List[Dict[str, str]], title: str, known: Set[str], runtime: bool = False) -> List[Dict[str, Any]]:
    mine = _norm(title)
    others = {_norm(t): t for t in known if _norm(t) and _norm(t) != mine and _norm(t) not in mine and mine not in _norm(t)}
    findings: List[Dict[str, Any]] = []
    seen: Set[str] = set()
    pre = "runtime-" if runtime else ""
    for t in texts:
        s, n = t["text"], _norm(t["text"])
        if not n:
            continue
        hit = next((orig for key, orig in others.items() if key and key in n), None)
        if hit is None:
            hit = next((m.group(0) for rx in GENERIC_FOREIGN for m in [rx.search(s)] if m and _norm(m.group(0)) not in mine), None)
        if hit and ("F", n) and (pre + "foreign-title", s) not in seen:
            seen.add((pre + "foreign-title", s))
            findings.append({"check": pre + "foreign-title", "file": t.get("file", ""), "text": s[:100], "matches": str(hit)[:80]})
        if BAD_TEXT.search(s) and s.strip() not in {"undefined", "NaN", "null"} and not re.search(r"typeof|===|!==|\?\?|\|\||&&|if\s*\(|=>", s):
            if (pre + "bad-text", s) not in seen:
                seen.add((pre + "bad-text", s))
                findings.append({"check": pre + "bad-text", "file": t.get("file", ""), "text": s[:100]})
    if not runtime and mine:
        words = [w for w in mine.split() if len(w) > 3 and not w.isdigit() and w != "swarm"]
        blob = " ".join(_norm(t["text"]) for t in texts)
        if words and not any(w in blob for w in words):
            findings.append({"check": "title-missing", "text": title, "detail": "no word of the spec title appears in the build's own strings"})
    return findings


def lint(units: Path, title: str, known: Optional[Set[str]] = None, runtime_texts: Optional[List[str]] = None) -> Dict[str, Any]:
    known = known if known is not None else known_titles()
    f = lint_texts(source_strings(Path(units)), title, known)
    if runtime_texts:
        f += lint_texts([{"text": t} for t in runtime_texts], title, known, runtime=True)
    return {"ok": not f, "findings": f}


def guard_enabled() -> bool:
    """PROSPER_BRIEF_GUARD=1 (or the older PROSPER_BRIEF_LINT=1) turns on the lint, the title fix and retrieval isolation."""
    return os.environ.get("PROSPER_BRIEF_GUARD", "0") == "1" or os.environ.get("PROSPER_BRIEF_LINT", "0") == "1"


def fix_titles(units: Path, title: str, known: Optional[Set[str]] = None) -> List[Dict[str, str]]:
    """Put this spec's own title where another project's title was copied in.

    Works on the foreign-title findings only: a known title found inside a string is swapped for the spec title; a generic leftover
    ('Swarm 012') that is the whole string is replaced entirely. The built bundle (units/main.js) gets the same swap so the game
    shows it without a rebuild. Returns the edits made."""
    units = Path(units)
    known = known if known is not None else known_titles()
    esc = json.dumps(title)[1:-1]
    edits: List[Dict[str, str]] = []
    for f in lint(units, title, known)["findings"]:
        if f["check"] != "foreign-title" or not f.get("file"):
            continue
        hit, text = f.get("matches", ""), f.get("text", "")
        if not hit:
            continue
        whole = hit in known
        old = hit if whole else (text if len(text) < len(hit) + 12 else "")
        if not old:
            continue
        for rel in {f["file"], "main.js"}:
            p = units / rel
            if not p.is_file():
                continue
            try:
                src = p.read_text(encoding="utf-8")
            except OSError:
                continue
            new_src = re.sub(re.escape(old), lambda _m: esc, src, flags=re.I)
            if new_src != src:
                p.write_text(new_src, encoding="utf-8")
                edits.append({"file": rel, "old": old, "new": title})
    return edits


def isolate_crystals(crystals: List[Dict[str, Any]], project_title: str, known: Optional[Set[str]] = None) -> List[Dict[str, Any]]:
    """Drop remembered build snippets that name another project (their menu titles leak into the new build)."""
    known = known if known is not None else known_titles()
    mine = _norm(project_title)
    others = [n for n in (_norm(t) for t in known) if n and n != mine and n not in mine and mine not in n]
    kept = []
    for c in crystals:
        blob = _norm(" ".join(str(c.get(k) or "") for k in ("title", "text", "summary", "content")))
        if any(o in blob for o in others) or any(rx.search(blob) for rx in GENERIC_FOREIGN):
            continue
        kept.append(c)
    return kept


def summarize(res: Dict[str, Any], limit: int = 6) -> str:
    lines = []
    for x in res["findings"][:limit]:
        where = f" in {x['file']}" if x.get("file") else ""
        lines.append(f"{x['check']}: \"{x['text']}\"{where}")
    return "BRIEF MISMATCH (this build shows another project's content or broken text; replace it with this spec's own title/theme):\n" + "\n".join(lines)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("units")
    ap.add_argument("--title", required=True)
    a = ap.parse_args()
    r = lint(Path(a.units), a.title)
    print("BRIEF_LINT:", "ok" if r["ok"] else "FAIL")
    if not r["ok"]:
        print(summarize(r))
    return 0 if r["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
