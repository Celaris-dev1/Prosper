#!/usr/bin/env python3
"""Template-picking training rows: brief -> template, scale, add-ons, as the pipeline's own selection code decides it.

    python scripts/export_template_picks.py --workspaces /workspace/training/all2/workspaces.json --out /workspace/training/picks

The labels are not model output: they come from conductor.build_skills.find_build_skill, conductor.game_families.family_of and
conductor.addons.select, the code the harness runs. The input is each real build's brief plus the catalogue of templates (so the model
learns to choose from the list and not invent a slug). Each brief is written at its real scale and at the other two scales, because the
pick changes with scale. Rows carry meta.project so build_train_v2.py keeps held-out games out of train.
"""
from __future__ import annotations
import argparse, json, sqlite3, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from conductor import build_skills as bs                      # noqa: E402
from conductor.addons import select                           # noqa: E402
from conductor.game_families import family_of                # noqa: E402

SYSTEM = ("You are Prosper's template picker. Given a game brief and the template catalogue, choose the template the pipeline starts from, "
          "the size, and the add-ons it installs. Answer with JSON only; the template must be a slug from the catalogue.")


def catalogue():
    bs.ensure_seed_skills(); reg = bs._registry(); reg._ensure()
    out = {}
    for s in reg._skills:
        if s.task_type == bs.TASK_TYPE and s.template_dir and Path(s.template_dir).is_dir():
            out[Path(s.template_dir).name] = s
    return out


def catalogue_text(cat):
    return "\n".join(f"- {slug} | engine {s.platform} | genre {s.genre} | family {bs.family_key(s.platform, s.genre)} | size {bs.normalize_scale(s.scale)}" for slug, s in sorted(cat.items()))


def short(t, n):
    t = (t or "").strip()
    return t if len(t) <= n else t[:n].rstrip() + "..."


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--workspaces", default="/workspace/training/all2/workspaces.json"); ap.add_argument("--out", default="/workspace/training/picks")
    a = ap.parse_args(); out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    cat = catalogue(); cat_txt = catalogue_text(cat); slug_of = {s.template_dir: slug for slug, s in cat.items()}
    print(len(cat), "templates in the catalogue")
    seen, rows = set(), []
    for w in json.load(open(a.workspaces))["workspaces"]:
        db = Path(w["workspace"]) / "conductor" / "state.db"
        if not db.is_file(): continue
        try:
            c = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
            projs = c.execute("select id,title,spec_json,genre,platform,frontend_plan_json from projects").fetchall()
        except Exception as e:
            print("skip", db, e); continue
        for pid, title, spec_json, genre, platform, fp_json in projs:
            try: spec = json.loads(spec_json or "{}"); fp = json.loads(fp_json or "{}")
            except Exception: continue
            genre = (genre or spec.get("genre") or "").strip(); platform = bs.normalize_platform(platform or spec.get("platform") or "")
            desc = spec.get("description") or ""
            if not genre or not platform or not desc: continue
            key = (title, desc[:200])
            if key in seen: continue
            seen.add(key)
            real = bs.normalize_scale(fp.get("scale") if isinstance(fp, dict) else None)
            for scale in bs.SCALE_ORDER[:3] if hasattr(bs, "SCALE_ORDER") else ("small", "medium", "large"):
                sk = bs.find_build_skill(platform, genre, scale)
                if sk is None: continue
                slug = slug_of.get(sk.template_dir) or Path(sk.template_dir).name
                same_family = bs.family_key(sk.platform, sk.genre) == bs.family_key(platform, genre, desc)
                fam = family_of(sk.genre or genre, "")           # the TEMPLATE's family, not one guessed from the brief: the brief's guess put a breakout on the top-down-action add-ons
                use = "start_from" if (sk.genre == genre or same_family) else "reference_only"   # a different-genre template only lends its boot and asset-loading shape
                adds = [{"id": x["id"], "options": x.get("opts") or {}} for x in select(fam, scale, desc, slug)] if use == "start_from" else []
                user = (f"Game: {title}\nGenre: {genre}\nEngine: {platform}\nOne line: {spec.get('one_liner', '')}\nDescription: {short(desc, 1500)}\n"
                        f"Size: {scale}\n\nTemplate catalogue:\n{cat_txt}")
                ans = {"template": slug, "use": use, "family": fam, "size": scale, "addons": adds}
                rows.append({"messages": [{"role": "system", "content": SYSTEM}, {"role": "user", "content": user}, {"role": "assistant", "content": json.dumps(ans, indent=1)}],
                             "meta": {"type": "template_pick", "source": "harness_selection", "quality": "verified", "project": pid, "genre": genre, "platform": platform,
                                      "scale": scale, "real_scale": scale == real, "id": f"pick-{pid}-{scale}"}})
    with open(out / "prosper-picks.jsonl", "w") as f:
        for r in rows: f.write(json.dumps(r) + "\n")
    print(len(rows), "rows from", len(seen), "briefs ->", out / "prosper-picks.jsonl")


if __name__ == "__main__":
    main()
