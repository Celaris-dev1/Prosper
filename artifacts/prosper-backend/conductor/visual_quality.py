"""Cheap, deterministic look checks on gate screenshots (no model call).

Catches the usual ugly-3D failures: a near-black or washed-out frame, one flat colour covering most of the screen,
no contrast, no edges (nothing readable on screen). Each check returns a human-readable note so a repair pass can
act on it. Scores are 0-100; ``ok`` is the gate verdict (advisory unless a caller makes it blocking).

    python -m conductor.visual_quality <dir with png files>
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List

import numpy as np
from PIL import Image

SIZE = (192, 108)

# (name, weight): each metric contributes weight points when it passes, a share when it is close
_CHECKS = (("exposure", 25), ("contrast", 25), ("dominance", 20), ("detail", 20), ("palette", 10))


def frame_metrics(path: Path) -> Dict[str, float]:
    im = Image.open(path).convert("RGB").resize(SIZE)
    a = np.asarray(im, dtype=np.float32) / 255.0
    lum = 0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]
    q = (a * 7).astype(np.int32)                                        # 8 levels per channel
    codes = q[..., 0] * 64 + q[..., 1] * 8 + q[..., 2]
    counts = np.bincount(codes.ravel(), minlength=512)
    gx = np.abs(np.diff(lum, axis=1)).mean()
    gy = np.abs(np.diff(lum, axis=0)).mean()
    return {
        "mean_lum": float(lum.mean()),
        "contrast": float(lum.std()),
        "dark_frac": float((lum < 0.04).mean()),
        "bright_frac": float((lum > 0.96).mean()),
        "dominant_frac": float(counts.max() / counts.sum()),
        "palette": float((counts > counts.sum() * 0.004).sum()),
        "edges": float(gx + gy),
    }


def score_frame(m: Dict[str, float]) -> Dict[str, Any]:
    notes: List[str] = []
    pts = 0.0
    # exposure: not crushed to black, not blown out
    if m["dark_frac"] > 0.85 or m["mean_lum"] < 0.05:
        notes.append("frame is almost black: raise ambient/hemisphere light, tone-mapping exposure or the background colour")
        e = 0.0
    elif m["bright_frac"] > 0.6 or m["mean_lum"] > 0.9:
        notes.append("frame is washed out: lower light intensity or exposure")
        e = 0.0
    else:
        e = 1.0
    pts += e * 25
    # contrast: lit and shaded areas must separate
    c = min(1.0, m["contrast"] / 0.12)
    if c < 0.6:
        notes.append("flat lighting: add a directional sun with shadows and vary material colours")
    pts += c * 25
    # one colour covering the screen means an empty scene or a single huge flat plane
    d = 1.0 if m["dominant_frac"] < 0.55 else max(0.0, (0.85 - m["dominant_frac"]) / 0.30)
    if d < 1.0:
        notes.append(f"one colour covers {m['dominant_frac']:.0%} of the screen: fill the scene with props, terrain variation or a skybox")
    pts += d * 20
    # detail: edges between objects
    g = min(1.0, m["edges"] / 0.04)
    if g < 0.5:
        notes.append("very little visible detail: add models/props, textures or outlines")
    pts += g * 20
    # palette richness
    p = min(1.0, m["palette"] / 14)
    if p < 0.5:
        notes.append("very few distinct colours: use a theme palette with an accent colour")
    pts += p * 10
    return {"score": round(pts), "notes": notes}


def score_dir(shots: Path, threshold: int = 55) -> Dict[str, Any]:
    files = sorted(Path(shots).glob("*.png"))
    frames = []
    for f in files:
        try:
            r = score_frame(frame_metrics(f))
        except Exception as e:  # unreadable image: report, never crash a gate
            r = {"score": 0, "notes": [f"unreadable screenshot: {e}"]}
        r["name"] = f.stem
        frames.append(r)
    # the menu/loading shots are judged by the same rule but weigh less than frames taken during play
    play = [f for f in frames if "menu" not in f["name"] and "load" not in f["name"]] or frames
    score = round(sum(f["score"] for f in play) / len(play)) if play else 0
    notes: List[str] = []
    for f in play:
        for n in f["notes"]:
            if n not in notes:
                notes.append(n)
    return {"score": score, "ok": bool(play) and score >= threshold, "notes": notes, "frames": frames}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("shots")
    ap.add_argument("--threshold", type=int, default=55)
    a = ap.parse_args()
    r = score_dir(Path(a.shots), a.threshold)
    print(json.dumps({k: r[k] for k in ("score", "ok", "notes")}, indent=1))
    return 0 if r["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
