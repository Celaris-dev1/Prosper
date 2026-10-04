"""Quick fix for a play-gate crash: patch the one file the stack trace names before the repair agent starts.

The play gate reports the real browser error (`ReferenceError: SPAWN_RING_MAX is not defined`, `TypeError: Cannot read properties of undefined`)
with a stack into the merged bundle. The bundle carries a `// <path>` comment before each source file, so a frame maps back to a unit and a file.
One short patch call on that file takes seconds; the repair agent takes 17-25 minutes. This module finds the file and builds the facts the patch
needs; `conductor/patcher.py` writes it and the caller re-runs the gate, falling back to the agent when it still fails.
"""
from __future__ import annotations

import posixpath
import re
from pathlib import Path
from typing import Any, Dict, List, Optional

_FRAME = re.compile(r"(?:main|bundle)\.js:(\d+):\d+")
_BOUNDARY = re.compile(r"^//\s+(\S+\.(?:ts|tsx|js|jsx|mjs))\s*$")
_LEAD = re.compile(r"^\s*(?:PAGEERROR\s*)?(?:\[(?:game|systems)\][^A-Za-z]*)?")
_REF = re.compile(r"ReferenceError:\s*([A-Za-z_$][\w$]*) is not defined")
_SRC_EXT = (".ts", ".tsx", ".js", ".jsx", ".mjs")


def _message(entry: str) -> str:
    """The error text without the tag, cut at the stack."""
    text = entry.split("\n    at ")[0]
    return re.sub(r"\s+", " ", text).strip()[:400]


def _file_for_line(units_dir: Path, bundle_lines: List[str], line_no: int) -> Optional[tuple]:
    """(unit, path inside the unit) of the source the bundle line belongs to."""
    units = {d.name for d in units_dir.iterdir() if d.is_dir()}
    for i in range(min(line_no, len(bundle_lines)) - 1, -1, -1):
        m = _BOUNDARY.match(bundle_lines[i].strip())
        if not m:
            continue
        parts = m.group(1).split("/")
        for k, seg in enumerate(parts):
            if seg in units and (units_dir / seg / "/".join(parts[k + 1:])).is_file():
                return seg, "/".join(parts[k + 1:])
        return None
    return None


def locate(units_dir: Path, console_errors: List[str], limit: int = 2) -> List[Dict[str, Any]]:
    """[{unit, file, error, stack_line}] for the game's own errors that map to a source file; at most `limit` distinct files."""
    units_dir = Path(units_dir)
    bundle = units_dir / "main.js"
    lines = bundle.read_text(encoding="utf-8", errors="replace").splitlines() if bundle.is_file() else []
    found: List[Dict[str, Any]] = []
    seen = set()
    for entry in console_errors or []:
        if not isinstance(entry, str) or not (("PAGEERROR" in entry) or re.match(r"\s*\[(game|systems)\]", entry)):
            continue
        err = _message(entry)
        hit = None
        m = _FRAME.search(entry)
        if m and lines:
            hit = _file_for_line(units_dir, lines, int(m.group(1)))
        if hit is None:
            r = _REF.search(entry)
            if r:                                   # no usable frame: the files that use the missing name
                hit = _users_of(units_dir, r.group(1))
        if hit and hit not in seen:
            seen.add(hit)
            found.append({"unit": hit[0], "file": hit[1], "error": err, "stack": "\n".join(entry.splitlines()[1:6])})
        if len(found) >= limit:
            break
    return found


def _users_of(units_dir: Path, name: str) -> Optional[tuple]:
    pat = re.compile(r"(?<![\w$])" + re.escape(name) + r"(?![\w$])")
    best = None
    for p in sorted(units_dir.glob("*/**/*")):
        if p.suffix not in _SRC_EXT or not p.is_file() or "node_modules" in p.parts:
            continue
        try:
            text = p.read_text(encoding="utf-8", errors="replace")
        except Exception:
            continue
        if pat.search(text) and not re.search(r"(?:const|let|var|function|class|enum)\s+" + re.escape(name) + r"\b", text):
            rel = p.relative_to(units_dir).as_posix()
            unit, inner = rel.split("/", 1)
            best = best or (unit, inner)
    return best


def definitions_of(units_dir: Path, name: str, importer: str) -> List[str]:
    """Lines saying where `name` is defined or exported in the project, with the import path as seen from `importer` (unit/path)."""
    units_dir = Path(units_dir)
    pat = re.compile(r"export\s+(?:default\s+)?(?:async\s+)?(?:const|let|var|function|class|enum|type|interface)\s+" + re.escape(name) + r"\b")
    out: List[str] = []
    for p in sorted(units_dir.glob("*/**/*")):
        if p.suffix not in _SRC_EXT or not p.is_file():
            continue
        try:
            if pat.search(p.read_text(encoding="utf-8", errors="replace")):
                rel = p.relative_to(units_dir).as_posix()
                spec = posixpath.relpath(rel.rsplit(".", 1)[0], posixpath.dirname(importer))
                out.append(f"`{name}` is exported by {rel}; import it from '{spec if spec.startswith('.') else './' + spec}'")
        except Exception:
            continue
    return out[:4]


def problems_and_facts(units_dir: Path, hit: Dict[str, Any]) -> tuple:
    """(problem lines for the patcher, facts text) for one located error."""
    error = hit["error"]
    prob = [f"{hit['file']}: runtime error in the browser: {error}"]
    facts = [f"Browser error: {error}"]
    if hit.get("stack"):
        facts.append("Stack:\n" + hit["stack"])
    r = _REF.search(error)
    if r:
        defs = definitions_of(units_dir, r.group(1), f"{hit['unit']}/{hit['file']}")
        facts += defs or [f"`{r.group(1)}` is not defined anywhere in the project: define it in this file with a sensible value"]
    return prob, "\n".join(facts)


async def quick_fix(units_dir: Path, console_errors: List[str], llm, patch_files) -> List[Dict[str, Any]]:
    """Patch the files the errors point at. Returns [{unit, file, before}] for each file written, `before` being its old text so the
    caller can restore it when the gate still fails."""
    done: List[Dict[str, Any]] = []
    for hit in locate(units_dir, console_errors):
        path = Path(units_dir) / hit["unit"] / hit["file"]
        try:
            before = path.read_text(encoding="utf-8")
        except Exception:
            continue
        prob, facts = problems_and_facts(units_dir, hit)
        wrote = await patch_files(units_dir, hit["unit"], prob, llm, context=facts, max_files=1)
        if wrote:
            done.append({"unit": hit["unit"], "file": hit["file"], "before": before, "error": hit["error"]})
    return done


def restore(units_dir: Path, patched: List[Dict[str, Any]]) -> None:
    for p in patched:
        (Path(units_dir) / p["unit"] / p["file"]).write_text(p["before"], encoding="utf-8")


def _errors_of(play_v: Dict[str, Any]) -> List[str]:
    return list(play_v.get("console_errors_detail") or play_v.get("console_errors") or [])


def _signature(play_v: Dict[str, Any]) -> tuple:
    mine = [e for e in _errors_of(play_v) if isinstance(e, str) and ("PAGEERROR" in e or re.match(r"\s*\[(game|systems)\]", e))]
    return tuple(sorted({_message(e) for e in mine}))[:4]


async def iterate(units_dir: Path, play_v: Dict[str, Any], regate, llm, patch_files, max_rounds: int = 4,
                  log=lambda *_: None) -> Dict[str, Any]:
    """Fix, re-gate, and fix the next error while the gate keeps showing a different one (one crash often hides the next).

    `regate()` merges and re-runs the real gate and returns its verdict dict. Stops when the game is playable, when nothing could be
    patched, or when the same errors come back. A run that does not end playable restores every file it touched.
    Returns {"verdict", "play", "files", "rounds", "errors"}."""
    first: Dict[tuple, str] = {}
    cur, seen, rounds, errors = play_v, {_signature(play_v)}, 0, []
    for _ in range(max_rounds):
        done = await quick_fix(units_dir, _errors_of(cur), llm, patch_files)
        if not done:
            break
        rounds += 1
        for d in done:
            first.setdefault((d["unit"], d["file"]), d["before"])
            errors.append(d["error"])
        cur = regate() or {}
        log(rounds, [d["unit"] + "/" + d["file"] for d in done], cur.get("verdict"))
        if cur.get("verdict") == "playable":
            return {"verdict": "playable", "play": cur, "files": [f"{u}/{f}" for u, f in first], "rounds": rounds, "errors": errors}
        sig = _signature(cur)
        if sig in seen:
            break
        seen.add(sig)
    # Progress is kept: when every error the gate first showed is gone and a different one remains, the patches did their job (the
    # Survivors constant fix exposed an instant-victory bug). The next stage starts from the better copy with the new evidence.
    original = set(_signature(play_v))
    if first and original and not (original & set(_signature(cur))) and cur.get("verdict") not in ("not-run", "no-run", "merge-failed", "no-boot"):
        return {"verdict": cur.get("verdict"), "play": cur, "files": [f"{u}/{f}" for u, f in first], "rounds": rounds, "errors": errors,
                "improved": True}
    if first:
        restore(units_dir, [{"unit": u, "file": f, "before": b} for (u, f), b in first.items()])
    return {"verdict": cur.get("verdict"), "play": cur, "files": [], "rounds": rounds, "errors": errors}
