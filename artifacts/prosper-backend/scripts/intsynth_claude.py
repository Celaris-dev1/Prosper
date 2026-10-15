#!/usr/bin/env python3
"""File-based version of intsynth_gen.py for agents that write the answers themselves (no API key, no shell calls to a model).

  python scripts/intsynth_claude.py prep    --contexts ctx.jsonl.gz --out DIR [--samples 5] [--limit 3] [--skip-done OTHER_DIR]
  python scripts/intsynth_claude.py check   DIR NAME          # gate one answer file; prints OK or the problems
  python scripts/intsynth_claude.py collect DIR --model claude-haiku-5-5

prep writes DIR/prompts/<project>__<k>.txt (the exact system+user prompt intsynth_gen would send) and DIR/ctx/<project>.json.
An agent reads a prompt, writes its answer to DIR/answers/<project>__<k>.txt (file blocks only), runs `check`, and if it fails writes ONE
corrected answer to DIR/answers/<project>__<k>.fixed.txt. collect runs the same gate over every answer and writes integration_unit.jsonl
(passed first time) and integration_fix.jsonl (failed, then fixed), tagged with meta.model, deduplicated by content hash.
"""
from __future__ import annotations
import argparse, gzip, hashlib, json, random, re, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from intsynth_lib import gate, parse_blocks, export_lines, CODE_EXT, SKIP_PATHS                       # noqa: E402
from intsynth_gen import STYLES, build_prompt, strip_fences   # noqa: E402


def load_ctx(d: Path, project: str) -> dict:
    return json.loads((d / "ctx" / f"{project}.json").read_text())


def cmd_prep(a):
    out = Path(a.out); (out / "prompts").mkdir(parents=True, exist_ok=True); (out / "answers").mkdir(exist_ok=True); (out / "ctx").mkdir(exist_ok=True)
    ctxs = [json.loads(l) for l in gzip.open(a.contexts, "rt")]
    if a.limit: ctxs = ctxs[a.skip: a.skip + a.limit]
    for c in ctxs:
        (out / "ctx" / f"{c['project']}.json").write_text(json.dumps(c))
        for k in range(a.samples):
            system, user = build_prompt(c, STYLES[(k + a.style_offset) % len(STYLES)])
            (out / "prompts" / f"{c['project']}__{k}.txt").write_text(f"{system}\n\n=====\n\n{user}\n")
    print(len(ctxs), "contexts,", len(ctxs) * a.samples, "prompts ->", out / "prompts")


def check_one(d: Path, name: str):
    project = name.split("__")[0]; c = load_ctx(d, project)
    txt = strip_fences((d / "answers" / f"{name}.txt").read_text())
    return gate(txt, c["dep_files"], units=[u["unit"] for u in c["deps"]])


def cmd_check(a):
    ok, problems = check_one(Path(a.dir), a.name)
    print("OK" if ok else "FAILED:\n" + "\n".join(f"- {p}" for p in problems[:12]))


def cmd_collect(a):
    d = Path(a.dir); seen, n_ok, n_fix, n_bad = set(), 0, 0, 0
    with open(d / "integration_unit.jsonl", "w") as fo, open(d / "integration_fix.jsonl", "w") as ff:
        for pf in sorted((d / "prompts").glob("*.txt")):
            name = pf.stem; project, k = name.split("__"); c = load_ctx(d, project); k = int(k)
            ans = d / "answers" / f"{name}.txt"
            if not ans.exists(): continue
            system, user = build_prompt(c, STYLES[k % len(STYLES)])      # same style the prompt file used (style_offset 0)
            ptxt = pf.read_text(); sysu = ptxt.split("\n\n=====\n\n", 1)
            system, user = sysu[0], sysu[1].rstrip("\n")
            units = [u["unit"] for u in c["deps"]]
            gen = strip_fences(ans.read_text()); ok, problems = gate(gen, c["dep_files"], units=units)
            meta = {"type": "integration_unit", "source": "intsynth_claude", "project": project, "unit": "integration_pass", "genre": c.get("genre"),
                    "platform": c.get("platform"), "quality": "verified", "model": a.model}
            h = hashlib.sha1(re.sub(r"\s+", " ", gen).encode()).hexdigest()
            if ok:
                if h in seen: continue
                seen.add(h); n_ok += 1
                fo.write(json.dumps({"messages": [{"role": "system", "content": system}, {"role": "user", "content": user}, {"role": "assistant", "content": gen}], "meta": meta}) + "\n")
                continue
            fx = d / "answers" / f"{name}.fixed.txt"
            if not fx.exists(): n_bad += 1; continue
            fixed = strip_fences(fx.read_text()); ok2, _ = gate(fixed, c["dep_files"], units=units)
            if not ok2: n_bad += 1; continue
            fix_user = (user + "\n\nYour previous attempt is below. It FAILED the import check with these problems:\n" + "\n".join(f"- {p}" for p in problems[:12])
                        + "\n\nPrevious attempt:\n" + gen + "\n\nWrite the corrected integration unit. Output the full set of file blocks again.")
            n_fix += 1
            ff.write(json.dumps({"messages": [{"role": "system", "content": system}, {"role": "user", "content": fix_user}, {"role": "assistant", "content": fixed}],
                                 "meta": {**meta, "type": "integration_fix", "problems": problems[:12]}}) + "\n")
    print(f"first-try verified {n_ok}, fixed {n_fix}, failed {n_bad}")


# ------------------------------------------------------------------ whole mini-games: an agent writes the dependency units too
SYSTEM_UNIT = "You are Prosper's unit builder. Given a game spec and one unit of its decomposition, write the unit's source files. Output each file as a block with its path."


def game_ctx(g: Path) -> dict:
    """Build an integration context from a game folder: spec.json plus units/<unit>/<files> written by the agent."""
    spec = json.loads((g / "spec.json").read_text()); dep_files, deps = {}, []
    for ud in sorted(p for p in (g / "units").iterdir() if p.is_dir() and p.name != "integration_pass"):
        files = {str(p.relative_to(ud)).replace("\\", "/"): p.read_text(errors="replace") for p in sorted(ud.rglob("*")) if p.is_file() and p.suffix in CODE_EXT + (".json", ".md")}
        files = {p: c for p, c in files.items() if p not in SKIP_PATHS}
        dep_files.update({f"{ud.name}/{p}": c for p, c in files.items()})
        deps.append({"unit": ud.name, "files": {p: export_lines(c) for p, c in files.items() if p.endswith(CODE_EXT)}})
    names = [d["unit"] for d in deps]
    head = (f"Game: {spec['title']}\nGenre: {spec['genre']}\nPlatform: {spec['platform']}\nOne line: {spec['description'].split('. ')[0][:200]}\n"
            f"Description: {spec['description']}\nConstraints: []\n\nUnit: integration_pass (service)\n"
            f"Summary: Injected automatically — wires all systems together, verifies scene transitions and runs the full game loop end to end.\n"
            f"Deliverables: ['src/main.js']\nDepends on: {names}\nNotes: ")
    return {"project": spec.get("id") or g.name, "platform": spec["platform"], "genre": spec["genre"], "system": SYSTEM_UNIT, "spec": head, "deps": deps, "dep_files": dep_files}


def cmd_game_prompts(a):
    g = Path(a.dir) / "games" / a.game; c = game_ctx(g); (g / "prompts").mkdir(exist_ok=True); (g / "answers").mkdir(exist_ok=True)
    (g / "ctx.json").write_text(json.dumps(c))
    for k in range(a.samples):
        system, user = build_prompt(c, STYLES[k % len(STYLES)])
        (g / "prompts" / f"{a.game}__{k}.txt").write_text(f"{system}\n\n=====\n\n{user}\n")
    print(len(c["deps"]), "dependency units:", [d["unit"] for d in c["deps"]], "->", a.samples, "prompts in", g / "prompts")


def norm_prefix(t: str) -> str:
    """Agents often start block paths with integration_pass/, but the gate adds that folder itself."""
    return re.sub(r"(?m)^(=== )(?:integration_pass/)+", r"\1", t)


def cmd_check_game(a):
    g = Path(a.dir) / "games" / a.game; c = json.loads((g / "ctx.json").read_text())
    txt = norm_prefix(strip_fences((g / "answers" / f"{a.game}__{a.k}{a.suffix}.txt").read_text()))
    ok, problems = gate(txt, c["dep_files"], units=[u["unit"] for u in c["deps"]])
    print("OK" if ok else "FAILED:\n" + "\n".join(f"- {p}" for p in problems[:12]))


def cmd_collect_games(a):
    d = Path(a.dir); n_ok = n_fix = n_bad = 0; seen = set()
    with open(d / "game_integration_unit.jsonl", "w") as fo, open(d / "game_integration_fix.jsonl", "w") as ff:
        for g in sorted((d / "games").iterdir()):
            if not (g / "ctx.json").exists(): continue
            c = json.loads((g / "ctx.json").read_text()); units = [u["unit"] for u in c["deps"]]
            for pf in sorted((g / "prompts").glob("*.txt")):
                name = pf.stem; ans = g / "answers" / f"{name}.txt"
                if not ans.exists(): continue
                system, user = pf.read_text().split("\n\n=====\n\n", 1); user = user.rstrip("\n")
                gen = norm_prefix(strip_fences(ans.read_text())); ok, problems = gate(gen, c["dep_files"], units=units)
                meta = {"type": "integration_unit", "source": "intsynth_claude_game", "project": c["project"], "unit": "integration_pass", "genre": c["genre"],
                        "platform": c["platform"], "quality": "verified", "model": a.model}
                h = hashlib.sha1(re.sub(r"\s+", " ", gen).encode()).hexdigest()
                if ok:
                    if h in seen: continue
                    seen.add(h); n_ok += 1
                    fo.write(json.dumps({"messages": [{"role": "system", "content": system}, {"role": "user", "content": user}, {"role": "assistant", "content": gen}], "meta": meta}) + "\n"); continue
                fx = g / "answers" / f"{name}.fixed.txt"
                if not fx.exists(): n_bad += 1; continue
                fixed = norm_prefix(strip_fences(fx.read_text())); ok2, _ = gate(fixed, c["dep_files"], units=units)
                if not ok2: n_bad += 1; continue
                fix_user = (user + "\n\nYour previous attempt is below. It FAILED the import check with these problems:\n" + "\n".join(f"- {p}" for p in problems[:12])
                            + "\n\nPrevious attempt:\n" + gen + "\n\nWrite the corrected integration unit. Output the full set of file blocks again.")
                n_fix += 1
                ff.write(json.dumps({"messages": [{"role": "system", "content": system}, {"role": "user", "content": fix_user}, {"role": "assistant", "content": fixed}],
                                     "meta": {**meta, "type": "integration_fix", "problems": problems[:12]}}) + "\n")
    print(f"games: first-try verified {n_ok}, fixed {n_fix}, failed {n_bad}")


def main():
    ap = argparse.ArgumentParser(); sp = ap.add_subparsers(dest="cmd", required=True)
    p = sp.add_parser("prep"); p.add_argument("--contexts", required=True); p.add_argument("--out", required=True); p.add_argument("--samples", type=int, default=5)
    p.add_argument("--limit", type=int, default=0); p.add_argument("--skip", type=int, default=0); p.add_argument("--style-offset", type=int, default=0); p.set_defaults(f=cmd_prep)
    p = sp.add_parser("check"); p.add_argument("dir"); p.add_argument("name"); p.set_defaults(f=cmd_check)
    p = sp.add_parser("collect"); p.add_argument("dir"); p.add_argument("--model", default="claude-haiku-5-5"); p.set_defaults(f=cmd_collect)
    p = sp.add_parser("game-prompts"); p.add_argument("dir"); p.add_argument("game"); p.add_argument("--samples", type=int, default=3); p.set_defaults(f=cmd_game_prompts)
    p = sp.add_parser("check-game"); p.add_argument("dir"); p.add_argument("game"); p.add_argument("k", type=int); p.add_argument("--suffix", default=""); p.set_defaults(f=cmd_check_game)
    p = sp.add_parser("collect-games"); p.add_argument("dir"); p.add_argument("--model", default="claude-haiku-5-5"); p.set_defaults(f=cmd_collect_games)
    a = ap.parse_args(); a.f(a)


if __name__ == "__main__":
    main()
