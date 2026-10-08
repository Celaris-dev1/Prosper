"""Does the finished game look like what was asked for? A vision model compares gameplay screenshots with the brief.

The play gate only proves a game boots and reaches a playing state. C's playthrough found passes that showed another project's
title, garbled art or NaN text. This check takes its own screenshots of the built game (menu, start, two moments of play) and asks
a vision model to judge them against the spec. Opt-in: PROSPER_BRIEF_VISION=1. No vision answer means "unmeasured" (ok is None),
never a pass and never a fail.

    python -m conductor.brief_vision <units_dir> --title "..." --brief "..."
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Optional

from conductor.judging import vision

SYSTEM = ("You check whether a finished browser game matches the brief it was built from. Be strict and concrete. "
          "Reply with one JSON object only.")
PROMPT = ("Brief: {brief}\nThe game's intended title: {title}\n\nThe images are screenshots of the built game: its first screen, "
          "after starting, and two moments of play. Answer: does this look like the game the brief describes? Check the title shown "
          "on screen (is it this title, or another game's name?), the genre and theme, the art (is it garbled, missing or placeholder "
          "boxes?), and any broken text such as NaN, undefined or [object Object]. JSON: "
          '{{"match":"yes|partial|no","shown_title":"text of the title on screen or empty","wrong_title":true|false,'
          '"genre_seen":"...","garbled_art":true|false,"broken_text":true|false,"problems":["up to 3 concrete problems"],'
          '"fixes":["up to 3 concrete fixes"]}}')
# gemini answered the screenshot questions in testing; the judges' default providers (nara-1, modelrouter-1) returned nothing
PROVIDERS = tuple(n.strip() for n in os.environ.get("PROSPER_BRIEF_VISION_PROVIDERS", "google-1,nara-1,modelrouter-1").split(",") if n.strip())
SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "brief-shots.cjs"


def enabled() -> bool:
    return os.environ.get("PROSPER_BRIEF_VISION", "0") == "1"


def capture(units: Path, out_dir: Optional[Path] = None) -> List[str]:
    """Serve the built game and take the screenshots. Returns the PNG paths (empty if the browser run failed)."""
    from conductor import godot_play as _gp
    units = Path(units)
    if not (units / "index.html").is_file():
        return []
    out = Path(out_dir) if out_dir else Path(tempfile.mkdtemp(prefix="brief_shots_"))
    out.mkdir(parents=True, exist_ok=True)
    srv = _gp._serve(units)
    try:
        base = f"http://127.0.0.1:{srv.server_address[1]}"
        subprocess.run(["node", str(SCRIPT), base, str(out)], capture_output=True, text=True, timeout=180, env=_gp._node_env())
    except (subprocess.TimeoutExpired, OSError):
        pass
    finally:
        srv.shutdown()
    return [str(p) for p in sorted(out.glob("*.png"))]


def ask(images: List[str], title: str, brief: str) -> Optional[Dict[str, Any]]:
    """The vision model's verdict on the screenshots, or None when no provider answered."""
    if not images:
        return None
    d = vision.parse_json(vision.ask(SYSTEM, PROMPT.format(brief=brief or title, title=title), images[:4], providers=PROVIDERS))
    if not isinstance(d, dict) or str(d.get("match", "")).lower() not in ("yes", "partial", "no"):
        return None
    return {
        "match": str(d["match"]).lower(),
        "shown_title": str(d.get("shown_title") or "")[:120],
        "wrong_title": bool(d.get("wrong_title")),
        "genre_seen": str(d.get("genre_seen") or "")[:80],
        "garbled_art": bool(d.get("garbled_art")),
        "broken_text": bool(d.get("broken_text")),
        "problems": [str(x)[:160] for x in (d.get("problems") or [])][:3],
        "fixes": [str(x)[:160] for x in (d.get("fixes") or [])][:3],
    }


def decide(v: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    """ok False on a clear mismatch: match 'no', another game's title, broken text, or garbled art in a game that only partly
    matches. 'partial' alone passes with notes."""
    if v is None:
        return {"ok": None, "notes": ["brief-match unmeasured: no vision answer"]}
    bad = v["match"] == "no" or v["wrong_title"] or v["broken_text"] or (v["garbled_art"] and v["match"] != "yes")
    return {"ok": not bad, "match": v["match"], "notes": v["problems"] + v["fixes"], "detail": v}


def all_blank(images: List[str]) -> bool:
    """Every frame is one flat colour. A capture like that (a slow start under load) says nothing about the brief; the play
    gate's own blank-render verdict covers a game that really renders nothing."""
    try:
        from conductor import visual_quality
        ms = [visual_quality.frame_metrics(Path(i)) for i in images]
    except Exception:
        return False
    return bool(ms) and all(m["dominant_frac"] >= 0.995 and m["edges"] < 0.001 for m in ms)


def runtime_findings(images: List[str], title: str) -> List[Dict[str, Any]]:
    """Deterministic lint of the text the game showed while it was captured (texts.json beside the frames)."""
    if not images:
        return []
    f = Path(images[0]).parent / "texts.json"
    try:
        texts = json.loads(f.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    from conductor import brief_lint
    return brief_lint.lint_texts([{"text": t, "file": "runtime"} for t in texts if isinstance(t, str)], title, brief_lint.known_titles(), runtime=True)


def check(units: Path, title: str, brief: str = "", keep: Optional[Path] = None) -> Dict[str, Any]:
    images = capture(units, keep)
    rt = runtime_findings(images, title)
    if rt:   # the game itself displayed another project's name or broken text: no model needed
        why = "; ".join(f"{x['check']}: '{x.get('text', '')}'" for x in rt[:3])
        return {"ok": False, "match": "no", "notes": [f"on-screen text: {why}"],
                "detail": {"match": "no", "wrong_title": any("foreign-title" in x["check"] for x in rt), "broken_text": any("bad-text" in x["check"] for x in rt),
                           "shown_title": rt[0].get("text", ""), "genre_seen": "", "garbled_art": False, "problems": [], "fixes": []}}
    if images and all_blank(images):
        return {"ok": None, "notes": ["brief-match unmeasured: every captured frame is one flat colour"]}
    return decide(ask(images, title, brief))


def summarize(res: Dict[str, Any]) -> str:
    d = res.get("detail") or {}
    why = []
    if d.get("wrong_title"):
        why.append(f"the screen shows the title '{d.get('shown_title', '')}', not this game's")
    if d.get("match") == "no":
        why.append(f"it looks like {d.get('genre_seen') or 'a different game'}, not what the brief describes")
    if d.get("broken_text"):
        why.append("some text is broken (NaN, undefined or [object Object])")
    lines = ["BRIEF MISMATCH (a vision check of the built game against the spec failed): " + "; ".join(why or ["does not match the brief"])]
    lines += [f"- {n}" for n in res.get("notes", [])[:4]]
    return "\n".join(lines)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("units")
    ap.add_argument("--title", required=True)
    ap.add_argument("--brief", default="")
    ap.add_argument("--keep")
    a = ap.parse_args()
    r = check(Path(a.units), a.title, a.brief, Path(a.keep) if a.keep else None)
    print("BRIEF_VISION:", {None: "unmeasured", True: "ok", False: "FAIL"}[r["ok"]])
    if r["ok"] is False:
        print(summarize(r))
    return 0 if r["ok"] is not False else 1


if __name__ == "__main__":
    sys.exit(main())
