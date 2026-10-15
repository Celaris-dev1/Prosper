#!/usr/bin/env python3
"""Write integration units with an LLM (River, OpenAI-compatible), keep only what the import gate accepts, and record the rest as repairs.

  RIVER_KEYS=rv_...,rv_... python scripts/intsynth_gen.py --shard 0 --of 3 --samples 12 --out swarm/intsynth/out/s0

Per context (a real game's spec plus the real files and exports of its dependency units) it samples K integration units at different
temperatures and styles. Each candidate goes through intsynth_lib.gate(). Accepted -> an `integration_unit` training row. Rejected ->
one repair round (model sees its code and the exact gate problems); if the repair passes -> an `integration_fix` row (failing code, problems,
fixed code). Resume-safe: re-running skips work already counted in the output files. Never prints or stores keys.
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import os
import random
import re
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import httpx

sys.path.insert(0, str(Path(__file__).resolve().parent))
from intsynth_lib import gate, parse_blocks

BASE, MODEL = "https://api.river.ai/v1", "deepseek-ai/DeepSeek-V4.1-Flash"
RULES = """Layout rules (the build fails if you break them):
- Every unit lives in its own folder: units/<unit>/. Your unit is integration_pass. Each file block path below is relative to YOUR unit's folder
  and must start with integration_pass/ (for example integration_pass/main.ts, integration_pass/scenes/GameScene.ts).
- Other units are siblings of your folder. From integration_pass/main.ts, a dependency file systems/x/Y.ts in unit core_gameplay is imported as
  '../../core_gameplay/systems/x/Y' (one '../' leaves integration_pass/, one more leaves your unit folder). A file one folder deeper needs one more '../'.
- Import ONLY names that appear in the export lists below, from the file that exports them. Never invent a module, class or function. If something
  you need does not exist, write it yourself inside integration_pass/ instead of importing it.
- Write a working entry point (integration_pass/main.ts or integration_pass/index.html) that boots the game, and the glue that wires every dependency unit.
- Output each file as a block starting with a line `=== <path> ===`, then the file content. Output the blocks and nothing else."""
STYLES = [
    "Keep it small: one glue file and the entry point.",
    "Split the wiring by concern: an entry point, a scenes folder, and one wiring file.",
    "Add a short README.md in integration_pass/ that lists the dependency units and how they connect, in addition to the code.",
    "Make the entry point defensive: guard every optional system with a clear error message instead of crashing.",
    "Wire the systems through a single typed registry object in integration_pass/systems.ts and keep main.ts minimal.",
    "Write the wiring so each dependency unit is created in a function of its own and started in a fixed order.",
]
_lock = threading.Lock()


def render_deps(ctx: dict) -> str:
    out = []
    for u in ctx["deps"]:
        out.append(f"Unit {u['unit']}:")
        for path, lines in u["files"].items():
            out.append(f"  file {u['unit']}/{path}")
            out.extend(f"    {l}" for l in lines[:25])
    return "\n".join(out)


def build_prompt(ctx: dict, style: str) -> tuple[str, str]:
    system = ctx["system"].rstrip() + "\n\n" + RULES
    user = ctx["spec"].rstrip() + "\n\nDependency units (real files and their exports):\n" + render_deps(ctx) + f"\n\nStyle for this attempt: {style}"
    return system, user


def chat(key: str, messages: list[dict], temperature: float, max_tokens: int = 7000) -> str | None:
    for attempt in range(3):
        try:
            r = httpx.post(f"{BASE}/chat/completions", headers={"Authorization": f"Bearer {key}"}, timeout=420,
                           json={"model": MODEL, "messages": messages, "temperature": temperature, "max_tokens": max_tokens})
            if r.status_code == 200:
                ch = r.json()["choices"][0]
                if ch.get("finish_reason") == "length":
                    return None
                return ch["message"]["content"]
            if r.status_code in (429, 500, 502, 503):
                time.sleep(5 * (attempt + 1))
                continue
            return None
        except Exception:
            time.sleep(3 * (attempt + 1))
    return None


def strip_fences(text: str) -> str:
    t = text.strip()
    if t.startswith("```"):
        t = re.sub(r"^```[a-z]*\n|\n```$", "", t)
    return t


def work(job, keys, out_ok, out_fix, seen, stats, key_i):
    ctx, k = job
    rnd = random.Random(f"{ctx['project']}:{k}")
    style = STYLES[k % len(STYLES)]
    temp = round(0.3 + rnd.random() * 0.7, 2)
    system, user = build_prompt(ctx, style)
    key = keys[(key_i + k) % len(keys)]
    gen = chat(key, [{"role": "system", "content": system}, {"role": "user", "content": user}], temp)
    with _lock:
        stats["calls"] += 1
    if gen is None:
        with _lock:
            stats["failed_calls"] += 1
        return
    gen = strip_fences(gen)
    units = [u["unit"] for u in ctx["deps"]]
    ok, problems = gate(gen, ctx["dep_files"], units=units)
    meta = {"type": "integration_unit", "source": "intsynth", "project": ctx["project"], "unit": "integration_pass", "genre": ctx.get("genre"),
            "platform": ctx.get("platform"), "quality": "verified", "style": style, "temperature": temp, "model": MODEL}
    h = hashlib.sha1(re.sub(r"\s+", " ", gen).encode()).hexdigest()
    if ok:
        with _lock:
            if h in seen:
                stats["duplicates"] += 1
                return
            seen.add(h)
            stats["accepted"] += 1
            out_ok.write(json.dumps({"messages": [{"role": "system", "content": system}, {"role": "user", "content": user}, {"role": "assistant", "content": gen}], "meta": meta}) + "\n")
            out_ok.flush()
        return
    with _lock:
        stats["rejected"] += 1
    fix_user = (user + "\n\nYour previous attempt is below. It FAILED the import check with these problems:\n" + "\n".join(f"- {p}" for p in problems[:12])
                + "\n\nPrevious attempt:\n" + gen + "\n\nWrite the corrected integration unit. Output the full set of file blocks again.")
    fixed = chat(key, [{"role": "system", "content": system}, {"role": "user", "content": fix_user}], 0.2)
    if fixed is None:
        return
    fixed = strip_fences(fixed)
    ok2, _ = gate(fixed, ctx["dep_files"], units=units)
    if ok2:
        with _lock:
            stats["repaired"] += 1
            out_fix.write(json.dumps({"messages": [{"role": "system", "content": system}, {"role": "user", "content": fix_user}, {"role": "assistant", "content": fixed}],
                                      "meta": {**meta, "type": "integration_fix", "problems": problems[:12]}}) + "\n")
            out_fix.flush()


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--contexts", default=str(Path(__file__).resolve().parent.parent / "swarm/intsynth/contexts.jsonl.gz"))
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--of", type=int, default=1)
    ap.add_argument("--samples", type=int, default=12, help="candidates per context")
    ap.add_argument("--k-start", type=int, default=0, help="first sample number (use different ranges in parallel runs)")
    ap.add_argument("--per-key", type=int, default=3, help="concurrent calls per key")
    ap.add_argument("--out", required=True)
    ap.add_argument("--limit", type=int, default=0, help="stop after this many contexts (testing)")
    a = ap.parse_args()
    keys = [k.strip() for k in re.split(r"[,\s]+", os.getenv("RIVER_KEYS", "")) if k.strip()]
    if not keys:
        sys.exit("set RIVER_KEYS (comma separated)")
    ctxs = [json.loads(l) for l in gzip.open(a.contexts, "rt")]
    ctxs = [c for i, c in enumerate(ctxs) if i % a.of == a.shard]
    if a.limit:
        ctxs = ctxs[:a.limit]
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    done: dict[str, int] = {}
    seen: set[str] = set()
    for f in ("integration_unit.jsonl", "integration_fix.jsonl", "tried.jsonl"):
        p = out / f
        if p.exists() and f == "tried.jsonl":
            for l in p.open():
                d = json.loads(l)
                done[d["project"]] = max(done.get(d["project"], 0), d["k"] + 1)
        if p.exists() and f == "integration_unit.jsonl":
            for l in p.open():
                seen.add(hashlib.sha1(re.sub(r"\s+", " ", json.loads(l)["messages"][-1]["content"]).encode()).hexdigest())
    jobs = [(c, k) for c in ctxs for k in range(max(a.k_start, done.get(c["project"], 0)), a.samples)]
    random.Random(7).shuffle(jobs)
    stats = {"jobs": len(jobs), "calls": 0, "failed_calls": 0, "accepted": 0, "rejected": 0, "repaired": 0, "duplicates": 0}
    print(f"shard {a.shard}/{a.of}: {len(ctxs)} contexts, {len(jobs)} jobs, {len(keys)} keys", flush=True)
    t0 = time.time()
    with open(out / "integration_unit.jsonl", "a") as ok_f, open(out / "integration_fix.jsonl", "a") as fix_f, open(out / "tried.jsonl", "a") as tried:
        def run(item):
            i, job = item
            work(job, keys, ok_f, fix_f, seen, stats, i)
            with _lock:
                tried.write(json.dumps({"project": job[0]["project"], "k": job[1]}) + "\n")
                tried.flush()
        with ThreadPoolExecutor(max_workers=max(1, len(keys) * a.per_key)) as ex:
            futs = [ex.submit(run, it) for it in enumerate(jobs)]
            n = 0
            for f in futs:
                f.result()
                n += 1
                if n % 25 == 0:
                    print(f"[{(time.time()-t0)/60:5.1f}m] {n}/{len(jobs)} {stats}", flush=True)
    (out / "stats.json").write_text(json.dumps({**stats, "minutes": (time.time() - t0) / 60}, indent=1))
    print("done", stats, flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
