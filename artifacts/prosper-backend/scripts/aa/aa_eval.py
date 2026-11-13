"""The AA bar for a built 3D game, measured the same way every time, with no human in the loop.

    python scripts/aa/aa_eval.py <units_dir> --brief "..." [--out DIR] [--json]

What it does: plays the game headless with a fixed input script (aa_capture.cjs), saves three gameplay frames, and asks
two different open vision models (on River) to score the frames against a scale anchored on real commercial games.
Then it applies the bar:

    AA  =  plays (frames show a running game, no page errors)
       and the HUD covers at most 15% of the screen
       and both judges give an overall >= 7.5 on the anchored scale, and no category under 6.

The scale (told to the judges): 2 = greybox / programmer art, 4 = game-jam entry, 6 = decent indie,
7 = polished indie, 8 = AA (a small studio's Steam release: one coherent art style, detailed models, a dressed world
with depth, atmospheric lighting with shadows, fog or post-processing, a small clean HUD), 10 = AAA.

Keys come from RIVER_JULES_KEY_* in the environment (the backend .env). Nothing here prints or stores a key.
"""
from __future__ import annotations

import argparse
import base64
import json
import os
import random
import re
import statistics
import subprocess
import sys
import time
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional

HERE = Path(__file__).resolve().parent
JUDGES = ["moonshotai/Kimi-K3", "zai-org/GLM-5.3-Flash"]   # two model families; other listed vision models 404 on these keys
CATS = ("art_direction", "models", "world", "lighting", "hud", "camera")
HUD_MAX = 0.15
BAR_MEAN, BAR_MIN = 7.5, 6.0

SYSTEM = ("You are a strict art director at a game publisher. You rate screenshots of 3D games against commercial "
          "releases you know. You do not grade on a curve for small or generated games. Reply with one JSON object only.")
PROMPT = """These are three gameplay screenshots from one 3D browser game. Brief: {brief}

Rate each category 0-10 on this fixed scale, anchored on real games:
 2 = greybox / programmer art (primitive shapes, default materials, empty plane)
 4 = game-jam entry (some style, sparse world, flat light)
 6 = decent indie (consistent style, simple models, partly dressed world)
 7 = polished indie (good models, dressed world, nice light, minor rough edges)
 8 = AA (a small studio's Steam release: one coherent art style, detailed models with silhouettes and materials,
     a dressed world with depth and landmarks, atmospheric lighting with shadows, fog or post-processing, small clean HUD)
10 = AAA

Categories:
- art_direction: one coherent style and palette across everything on screen
- models: the player, enemies, props: shape detail, silhouettes, materials (boxes and capsules score 2)
- world: the environment is dressed, has depth, ground variation, landmarks, a sky (an empty plane scores 2)
- lighting: shadows, contrast, mood, fog/post-processing (flat or black scores 2)
- hud: small, legible, styled, does not cover the action (a HUD over a large part of the screen scores 3 or less)
- camera: framing shows the player and what matters, nothing blocks the view

Also give "overall" (0-10, same scale, your judgement of the whole), and "fixes": the 3 changes that would raise it most,
each concrete enough for a three.js developer.
JSON: {{"art_direction":n,"models":n,"world":n,"lighting":n,"hud":n,"camera":n,"overall":n,"fixes":["...","...","..."]}}"""


def _keys() -> List[str]:
    ks = [v for k, v in sorted(os.environ.items()) if k.startswith("RIVER_JULES_KEY_") and v]
    if not ks:
        env = HERE.parents[1] / ".env"
        if env.is_file():
            for line in env.read_text().splitlines():
                m = re.match(r"RIVER_JULES_KEY_\d+=(.+)", line.strip())
                if m:
                    ks.append(m.group(1).strip().strip('"'))
    return ks


def _b64(p: Path) -> str:
    return "data:image/png;base64," + base64.b64encode(p.read_bytes()).decode()


def judge(model: str, frames: List[Path], brief: str, tries: int = 4) -> Optional[Dict[str, Any]]:
    keys = _keys()
    if not keys:
        return None
    content: List[Dict[str, Any]] = [{"type": "text", "text": PROMPT.format(brief=brief)}]
    content += [{"type": "image_url", "image_url": {"url": _b64(f)}} for f in frames]
    body = {"model": model, "messages": [{"role": "system", "content": SYSTEM}, {"role": "user", "content": content}],
            "max_tokens": 3000, "temperature": 0.2}
    if "GLM" in model:
        body.update(reasoning_effort="low", max_tokens=8000)   # it always reasons; without this it spends every token thinking
    for i in range(tries):
        req = urllib.request.Request("https://api.river.ai/v1/chat/completions", json.dumps(body).encode(),
                                     {"Authorization": "Bearer " + random.choice(keys), "Content-Type": "application/json"})
        try:
            d = json.load(urllib.request.urlopen(req, timeout=300))
            text = d["choices"][0]["message"].get("content") or ""
            for cand in reversed(re.findall(r"\{.*\}", text, re.S)):
                try:
                    v = json.loads(cand)
                    out = {c: max(0.0, min(10.0, float(v[c]))) for c in CATS + ("overall",)}
                    out["fixes"] = [str(x) for x in (v.get("fixes") or [])][:3]
                    return out
                except (ValueError, KeyError, TypeError):
                    continue
        except Exception:
            time.sleep(3 + 3 * i)
    return None


def capture(units: Path, out: Path) -> Dict[str, Any]:
    out.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ)
    try:
        env.setdefault("NODE_PATH", subprocess.run(["npm", "root", "-g"], capture_output=True, text=True).stdout.strip())
    except OSError:
        pass
    subprocess.run(["node", str(HERE / "aa_capture.cjs"), str(units), str(out)], env=env, timeout=240, capture_output=True)
    try:
        return json.loads((out / "capture.json").read_text())
    except (OSError, ValueError):
        return {"fatal": "no capture"}


def evaluate(units: Path, brief: str, out: Path) -> Dict[str, Any]:
    cap = capture(units, out)
    frames = [out / f"{i}-play.png" for i in (1, 2, 3) if (out / f"{i}-play.png").is_file()]
    res: Dict[str, Any] = {"units": str(units), "brief": brief, "capture": cap, "judges": {}}
    if cap.get("fatal") or not frames:
        res.update(aa=False, why="no gameplay frames")
        return res
    for m in JUDGES:
        res["judges"][m] = judge(m, frames, brief)
    js = [j for j in res["judges"].values() if j]
    page_errors = [e for e in cap.get("errors") or [] if e.startswith("pageerror")]
    hud = cap.get("hud")
    why = []
    if len(js) < len(JUDGES):
        why.append("a judge did not answer")
    if page_errors:
        why.append(f"{len(page_errors)} page error(s)")
    if hud is not None and hud > HUD_MAX:
        why.append(f"HUD covers {hud:.0%} (max {HUD_MAX:.0%})")
    for m, j in res["judges"].items():
        if not j:
            continue
        if j["overall"] < BAR_MEAN:
            why.append(f"{m.split('/')[-1]} overall {j['overall']}")
        low = [c for c in CATS if j[c] < BAR_MIN]
        if low:
            why.append(f"{m.split('/')[-1]} low: " + ", ".join(f"{c} {j[c]:g}" for c in low))
    res["score"] = round(statistics.mean(j["overall"] for j in js), 2) if js else None
    res["cats"] = {c: round(statistics.mean(j[c] for j in js), 2) for c in CATS} if js else {}
    res["fixes"] = [f for j in js for f in j["fixes"]]
    res["aa"] = not why
    res["why"] = "; ".join(why)
    (out / "aa.json").write_text(json.dumps(res, indent=1))
    return res


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("units")
    ap.add_argument("--brief", default="a 3D game")
    ap.add_argument("--out", default="")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    units = Path(a.units).resolve()
    out = Path(a.out) if a.out else units.parent / "aa_eval"
    r = evaluate(units, a.brief, out)
    if a.json:
        print(json.dumps(r))
    else:
        print(f"AA={r['aa']} score={r.get('score')} hud={r['capture'].get('hud')} cats={r.get('cats')}")
        print("why:", r.get("why"))
        for f in r.get("fixes", [])[:6]:
            print(" -", f[:200])
    return 0 if r["aa"] else 1


if __name__ == "__main__":
    sys.exit(main())
