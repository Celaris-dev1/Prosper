#!/usr/bin/env python3
"""Asset-picking training rows: asset request (type, keywords) -> the asset pack the pipeline sources it from.

    python scripts/export_asset_picks.py --out /workspace/training/picks

Source: every build's units/asset_manifest/assets/manifest.json. The label is conductor.asset_fetcher.kenney_fetcher.find_pack_slug, the
harness's own lookup, and a row is kept only when (a) the asset was really sourced from that pack in the build (not a fallback, not
rejected by the asset gate) and (b) the pack slug found in the build's source URL equals what find_pack_slug returns today. Rows where
the two disagree are left out, so the model is never taught a pick that did not work.
"""
from __future__ import annotations
import argparse, glob, json, re, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from conductor.asset_fetcher.kenney_fetcher import find_pack_slug      # noqa: E402

SYSTEM = ("You are Prosper's asset picker. Given one asset request from a game build (its type and search keywords), name the asset pack to source it "
          "from. Answer with JSON only.")


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--roots", nargs="*", default=["/workspace/projects"]); ap.add_argument("--out", default="/workspace/training/picks")
    a = ap.parse_args(); out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    CAP = 12; per_pack = {}
    rows, seen, c = [], set(), {"requests": 0, "not_sourced": 0, "no_url": 0, "disagree": 0, "dup": 0}
    for root in a.roots:
        for p in glob.glob(f"{root}/*/units/asset_manifest/assets/manifest.json"):
            pid = p.split("/")[-5]
            try: m = json.load(open(p))
            except Exception: continue
            game = m.get("game") or {}
            if isinstance(game, str):
                try: game = eval(game, {"__builtins__": {}})
                except Exception: game = {}
            sourced = {s["entity_id"]: s for s in m.get("sourced") or [] if isinstance(s, dict)}
            bad = set(m.get("fallbacks") or []) | {g["entity_id"] for g in m.get("gate_rejected") or [] if isinstance(g, dict)}
            for req in m.get("manifest") or []:
                c["requests"] += 1
                eid, typ, kws = req.get("entity_id"), req.get("type") or "", [str(k) for k in (req.get("keywords") or [])]
                s = sourced.get(eid)
                if not s or eid in bad: c["not_sourced"] += 1; continue
                src = s.get("meta_source") or ""; at = "3d model" if req.get("format") in ("glb", "gltf", "obj") or typ == "model" else typ
                if src.startswith("kenney:"): slug = src.split(":", 1)[1]; kind = "template_kit"      # the build's template ships this pack
                elif src == "tier_1" and (mm := re.search(r"kenney\.nl/assets/([\w-]+)", s.get("meta_source_url") or "")):
                    slug = mm.group(1); kind = "keyword_lookup"
                    if find_pack_slug(kws, asset_type=at) != slug: c["disagree"] += 1; continue       # today's lookup must agree with what worked
                else: c["no_url"] += 1; continue
                key = (tuple(k.lower() for k in kws), at, slug)
                if key in seen: c["dup"] += 1; continue
                if per_pack.get(slug, 0) >= CAP: c["capped"] = c.get("capped", 0) + 1; continue
                per_pack[slug] = per_pack.get(slug, 0) + 1; seen.add(key)
                user = (f"Game: {game.get('title', '')}\nGenre: {game.get('genre', '')}\nEngine: {game.get('platform', '')}\n"
                        f"Asset request: {eid}\nType: {at}\nKeywords: {json.dumps(kws)[:400]}")
                ans = {"source": "kenney", "pack": slug, "license": "CC0-1.0", "how": kind}
                rows.append({"messages": [{"role": "system", "content": SYSTEM}, {"role": "user", "content": user}, {"role": "assistant", "content": json.dumps(ans)}],
                             "meta": {"type": "asset_pick", "source": "harness_selection", "quality": "verified", "project": pid, "genre": game.get("genre"), "platform": game.get("platform"),
                                      "id": f"apick-{pid}-{eid}"}})
    with open(out / "prosper-asset-picks.jsonl", "w") as f:
        for r in rows: f.write(json.dumps(r) + "\n")
    print(c, "->", len(rows), "rows,", len({json.loads(r['messages'][-1]['content'])['pack'] for r in rows}), "distinct packs")


if __name__ == "__main__":
    main()
