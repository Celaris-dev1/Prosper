#!/usr/bin/env python3
"""Merge the 2B training set v2: good rows of the old clean set + passed-build rows from the swarm workers + the verified
integration rows (weighted up). Held-out games never appear in train.
  python scripts/build_train_v2.py --out /workspace/training/v2
"""
from __future__ import annotations
import argparse, collections, glob, gzip, json, random
from pathlib import Path

import os
ALL = Path(os.environ.get("TRAIN_ALL", "/workspace/training/all"))     # TRAIN_ALL=/workspace/training/all2 for a fresh export_all_builds run
INTSYNTH = Path("/workspace/training/intsynth")
WORKERS = Path(__file__).resolve().parents[1] / "swarm" / "results"
GOOD = {"good", "verified"}
PACK_CAP = 100          # pack_regression rows are about the pack tooling, not game writing
PICKS = Path(os.environ.get("TRAIN_PICKS", "/workspace/training/picks/prosper-picks.jsonl"))   # export_template_picks.py output: brief -> template/size/add-ons
PICK_WEIGHT = 2
LIBRARY_WEIGHT = {"template_skill": 3, "asset_kit": 3, "pack_module": 3, "addon": 3, "scaffold": 3, "seed_part": 2, "doc": 2}   # templates, skills, packs, assets: the pipeline leans on these first, so the model sees them more often
CLEAN = os.environ.get("TRAIN_CLEAN", "1") != "0"     # TRAIN_CLEAN=0 reads prosper-all.* (everything, including rows touched by models the provider filter would drop)
PFX = "prosper-all.clean" if CLEAN else "prosper-all"
INT_WEIGHT = 1          # verified integration rows once each: about a third of the mix, enough to teach the skill without starving unit writing


def rows(path):
    op = gzip.open if str(path).endswith("gz") else open
    with op(path, "rt") as f:
        for line in f:
            try:
                yield json.loads(line)
            except Exception:
                pass


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--out", default="/workspace/training/v2"); ap.add_argument("--seed", type=int, default=7)
    a = ap.parse_args(); rnd = random.Random(a.seed)
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    seen, train, val, drop = set(), [], [], collections.Counter()

    def take(r, dest, tag):
        m = r.get("meta") or {}
        rid = m.get("id") or hash(json.dumps(r["messages"], sort_keys=True))
        fixed_repair = m.get("type") == "repair" and m.get("outcome") == "fixed"      # the fix made the gate pass; the project may still be weak overall
        if m.get("quality") not in GOOD and not fixed_repair: drop[f"{tag}:not good"] += 1; return
        if m.get("type") == "gate_failure": drop[f"{tag}:gate_failure"] += 1; return   # gate_failure answers are mostly "no repair recorded"; repair rows only pass the quality check when the fix worked
        if rid in seen: drop[f"{tag}:duplicate"] += 1; return
        seen.add(rid); r["meta"]["set"] = tag; dest.append(r)

    for r in rows(ALL / f"{PFX}.val.jsonl"): take(r, val, "old")
    for r in rows(ALL / f"{PFX}.train.jsonl"): take(r, train, "old")
    for w in sorted(glob.glob(str(WORKERS / "w*"))):
        tr = Path(w) / "training"
        for r in rows(tr / "prosper-2b.val.jsonl.gz"): take(r, val, "worker")
        for r in rows(tr / "prosper-2b.train.jsonl.gz"): take(r, train, "worker")
    int_train = list(rows(INTSYNTH / "prosper-intsynth.train.jsonl"))
    for r in rows(INTSYNTH / "prosper-intsynth.val.jsonl"): take(r, val, "intsynth")
    # cap the pack rows
    packs = [r for r in train if r["meta"].get("type") == "pack_regression"]
    rnd.shuffle(packs)
    for r in packs[PACK_CAP:]: train.remove(r); drop["old:pack cap"] += 1
    # held-out games never in train
    held = {r["meta"].get("project") for r in val if r["meta"].get("project")}
    before = len(train); train = [r for r in train if r["meta"].get("project") not in held]; drop["leak:held-out game"] += before - len(train)
    int_train = [r for r in int_train if r["meta"].get("project") not in held]
    for pk in (PICKS, PICKS.with_name("prosper-asset-picks.jsonl")):
        if not pk.is_file(): continue                                # template-picking rows: held-out games go to val, the rest to train (weighted)
        for r in rows(pk):
            (val if r["meta"].get("project") in held else train).extend([r] if r["meta"].get("project") in held else [dict(r, meta=dict(r["meta"], set="picks", copy=k)) for k in range(PICK_WEIGHT)])
    for r in int_train:
        for k in range(INT_WEIGHT): train.append(dict(r, meta=dict(r["meta"], set="intsynth", copy=k)))
    extra = []
    for r in train:                                    # library rows (templates, skills, packs, assets) are repeated, see LIBRARY_WEIGHT
        for k in range(1, LIBRARY_WEIGHT.get(r["meta"].get("type"), 1)): extra.append(dict(r, meta=dict(r["meta"], copy=k)))
    train += extra
    rnd.shuffle(train)
    for name, data in (("prosper-v2.train.jsonl", train), ("prosper-v2.val.jsonl", val)):
        with open(out / name, "w") as f:
            for r in data: f.write(json.dumps(r) + "\n")
    summ = {"train": len(train), "val": len(val), "train_by_set": dict(collections.Counter(r["meta"].get("set") for r in train)),
            "train_by_type": dict(collections.Counter(r["meta"].get("type") for r in train)),
            "val_by_type": dict(collections.Counter(r["meta"].get("type") for r in val)), "dropped": dict(drop),
            "held_out_games": len(held), "integration_weight": INT_WEIGHT, "library_weight": LIBRARY_WEIGHT, "clean_only": CLEAN, "pack_cap": PACK_CAP}
    (out / "manifest.json").write_text(json.dumps(summ, indent=1)); print(json.dumps(summ, indent=1))


if __name__ == "__main__":
    main()
