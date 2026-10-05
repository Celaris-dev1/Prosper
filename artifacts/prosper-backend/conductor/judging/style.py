"""Resemblance to a reference still as a number, 0 (identical) to 1 (ported from Genex loop/style.ts).

Compares luma histogram, colour (hue) histogram, saturation and contrast between a build frame and a
reference image. Deterministic, no model: the check that stops "looks like the reference" being
asserted for untextured boxes.
"""
from __future__ import annotations

from typing import Dict, Optional

import numpy as np
from PIL import Image

WEIGHTS = {"luma": 0.35, "hue": 0.3, "saturation": 0.2, "contrast": 0.15}
BINS = 32


def _stats(path) -> Dict[str, object]:
    im = Image.open(path).convert("RGB").resize((160, 160))
    hsv = np.asarray(im.convert("HSV"), dtype=float) / 255.0
    luma = np.asarray(im.convert("L"), dtype=float) / 255.0
    sat = hsv[..., 1]
    lh = np.histogram(luma, bins=BINS, range=(0, 1))[0].astype(float)
    colourful = sat > 0.15
    hh = np.histogram(hsv[..., 0][colourful], bins=BINS, range=(0, 1))[0].astype(float)
    return {"luma": lh / lh.sum(), "hue": hh / hh.sum() if hh.sum() else None,
            "saturation": float(sat.mean()), "contrast": float(luma.std())}


def _emd(a, b) -> float:
    return float(np.abs(np.cumsum(a - b)).sum() / (len(a) - 1))


def _circular_emd(a, b) -> float:
    """Cheapest rotation of mass around the colour wheel, normalised by half a turn."""
    c = np.cumsum(a - b)
    return float(min(1.0, np.abs(c - np.median(c)).sum() / (len(a) / 2)))


def distance(frame, reference) -> Optional[float]:
    """Weighted distance in [0, 1]; None when either image cannot be read."""
    try:
        a, b = _stats(frame), _stats(reference)
    except Exception:
        return None
    parts = {"luma": _emd(a["luma"], b["luma"]),
             "saturation": min(1.0, abs(a["saturation"] - b["saturation"]) * 2),
             "contrast": min(1.0, abs(a["contrast"] - b["contrast"]) * 3)}
    if a["hue"] is not None and b["hue"] is not None:
        parts["hue"] = _circular_emd(a["hue"], b["hue"])
    w = {k: WEIGHTS[k] for k in parts}
    return min(1.0, sum(parts[k] * w[k] for k in parts) / sum(w.values()))


def best_of(frames, reference) -> Optional[float]:
    """Smallest distance across a build's frames: a game need only resemble the reference somewhere."""
    ds = [d for d in (distance(f, reference) for f in frames) if d is not None]
    return min(ds) if ds else None
