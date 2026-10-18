#!/usr/bin/env python3
"""Pixel statistics for the screenshots visual_capture.cjs wrote. No model call: the numbers are deterministic, so a look change can be scored the same way every time.

    python scripts/visual_score.py <captureDir> [--out baseline.json] [--compare baseline.json]

Per picture: blank (almost one colour), luminance entropy, edge density (Sobel), contrast (p95 - p5 luminance), colourfulness (Hasler-Suesstrunk),
distinct colours. `richness` is a 0-100 blend of them. It says "this frame has structure, contrast and colour", not "this frame is good": use it to catch
regressions and flat/blank frames, and keep the judge and human review for taste.
"""
import argparse, json, math, sys
from pathlib import Path
import numpy as np
from PIL import Image


def stats(path: Path) -> dict:
    im = Image.open(path).convert("RGB")
    a = np.asarray(im, dtype=np.float32)
    lum = 0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]
    hist, _ = np.histogram(lum, bins=64, range=(0, 255)); p = hist / max(1, hist.sum()); p = p[p > 0]
    entropy = float(-(p * np.log2(p)).sum())                                 # 0..6 bits
    gx = np.abs(np.diff(lum, axis=1))[:-1]; gy = np.abs(np.diff(lum, axis=0))[:, :-1]
    edge = float(((gx + gy) > 40).mean())                                    # share of pixels on an edge
    contrast = float(np.percentile(lum, 95) - np.percentile(lum, 5))         # 0..255
    rg = a[..., 0] - a[..., 1]; yb = 0.5 * (a[..., 0] + a[..., 1]) - a[..., 2]
    colourful = float(math.sqrt(rg.std() ** 2 + yb.std() ** 2) + 0.3 * math.sqrt(rg.mean() ** 2 + yb.mean() ** 2))
    q = (a[::4, ::4] // 16).astype(np.int32); colours = int(len({(r, g, b) for r, g, b in q.reshape(-1, 3)}))
    blank = bool(colours <= 3 or lum.std() < 4)
    rich = 0.0 if blank else 100 * (0.3 * min(entropy / 5, 1) + 0.25 * min(edge / 0.08, 1) + 0.25 * min(contrast / 160, 1) + 0.2 * min(colourful / 60, 1))
    return {"blank": blank, "entropy": round(entropy, 2), "edge": round(edge, 4), "contrast": round(contrast, 1), "colourful": round(colourful, 1), "colours": colours, "richness": round(rich, 1)}


def main() -> int:
    ap = argparse.ArgumentParser(); ap.add_argument("capture"); ap.add_argument("--out"); ap.add_argument("--compare")
    args = ap.parse_args(); root = Path(args.capture)
    cap = json.loads((root / "capture.json").read_text()) if (root / "capture.json").is_file() else {}
    res = {}
    for d in sorted(p for p in root.iterdir() if p.is_dir()):
        res[d.name] = {}
        for png in sorted(d.glob("*.png")):
            res[d.name][png.stem] = stats(png)
        res[d.name]["errors_on"] = len((cap.get(d.name, {}).get("on") or {}).get("errors", []))
        res[d.name]["errors_off"] = len((cap.get(d.name, {}).get("base") or {}).get("errors", []))   # errors_off = the fx-off run: any more errors with fx on is a regression
    def mean(mode, frame="play"):
        v = [r[f"{mode}_{frame}"]["richness"] for r in res.values() if f"{mode}_{frame}" in r]
        return round(sum(v) / len(v), 1) if v else None
    blank = {m: sum(1 for r in res.values() for k, s in r.items() if k.startswith(m + "_") and isinstance(s, dict) and s.get("blank")) for m in ("on", "base", "off")}
    summary = {"seeds": len(res), "richness_play_on": mean("on"), "richness_play_base": mean("base"), "richness_play_off": mean("off"), "richness_title_on": mean("on", "title"), "richness_title_base": mean("base", "title"), "richness_title_off": mean("off", "title"), "blank_frames": blank,
               "seeds_with_new_errors": sorted(k for k, r in res.items() if r["errors_on"] > r["errors_off"])}
    out = {"summary": summary, "seeds": res}
    if args.compare:
        base = json.loads(Path(args.compare).read_text())
        worse = sorted((k, base["seeds"][k]["on_play"]["richness"], r["on_play"]["richness"]) for k, r in res.items()
                       if k in base["seeds"] and "on_play" in r and "on_play" in base["seeds"][k] and r["on_play"]["richness"] < base["seeds"][k]["on_play"]["richness"] - 5)
        out["summary"]["vs_baseline"] = {"baseline_richness_play_on": base["summary"]["richness_play_on"], "worse_by_5_or_more": worse}
    text = json.dumps(out, indent=1)
    if args.out: Path(args.out).write_text(text)
    print(json.dumps(out["summary"], indent=1)); return 0


if __name__ == "__main__":
    sys.exit(main())
