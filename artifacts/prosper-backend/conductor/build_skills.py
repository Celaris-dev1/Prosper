"""
Build skills — turn a playable conductor build into a reusable, scale-aware
template skill, and feed the best-matching one back into future builds.

Why this exists: the build-success crystallizer (service.py) only writes a
~4 KB markdown crystal into semantic memory, and retrieval then shows the
builder the first 1200 chars of one chunk — mostly metadata, never the
game's actual scene code or asset wiring.  The GameSkillRegistry (/skills)
was never written or read by the conductor at all.  So nothing a build
"learned" could actually be reused.

A build skill is:
  - a full on-disk snapshot of the playable game (source + downloaded assets)
    under ``<data>/skills/templates/<platform>__<genre>__<scale>/``
  - one canonical GameSkill record per (platform, genre, scale) slot in the
    registry (task_type="conductor_template"), replaced only by a build of
    equal-or-better quality
  - a prompt block (``build_skill_context``) that shows each unit the proven
    files for that same unit plus the boot/asset shape, picked by the closest
    scale tier.

Everything here is best-effort: it must never block or fail a build.
"""
from __future__ import annotations

import json
import os
import posixpath
import re
import shutil
import time
from pathlib import Path

from conductor.game_families import family_of
from typing import Any, Dict, List, Optional

SCALE_ORDER = ["small", "medium", "large", "mmo"]
TASK_TYPE = "conductor_template"

# Hand-perfected templates committed with the code. Each is
# <platform>__<genre>__<scale>/ with a units/ tree (same layout as a merged
# build) and a SKILL.json. ensure_seed_skills() installs them into the
# registry the first time a build looks for a template.
SEEDS_DIR = Path(__file__).resolve().parent / "skill_seeds"
from core.protected_assets import seeds_dir

# Generated plans name units differently from build to build (enemy_ai vs
# combat_system, coin_system vs collectibles_system). Map a unit to the
# template unit that plays the same role by keywords in its id/title/summary.
_ROLE_KEYWORDS = {
    "player_controller": ("player", "character", "movement", "controller", "input"),
    "combat_system": ("enemy", "enemies", "combat", "hazard", "ai", "damage", "health"),
    "collectibles_system": ("coin", "collect", "pickup", "item", "reward"),
    "level_system": ("level", "world", "tile", "map", "terrain", "camera", "platform"),
    "hud_ui_system": ("hud", "ui", "score", "lives", "interface"),
    "asset_system": ("asset", "preload", "audio", "sound", "sprite", "animation"),
    "core_config": ("config", "core", "constant", "setting"),
    "integration_pass": ("integration", "main", "scene", "menu", "game_over", "flow"),
}

_SKIP_DIRS = {"node_modules", "__pycache__", ".git", ".pytest_cache", "dist", "build"}
_SKIP_SUFFIXES = {".log", ".pyc", ".map", ".zip"}
_MAX_FILE_BYTES = 2_000_000
_TEXT_SUFFIXES = {".js", ".ts", ".mjs", ".html", ".css", ".json", ".py", ".gd", ".lua", ".luau", ".md", ".txt"}
_ASSET_SUFFIXES = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg", ".ogg", ".mp3", ".wav", ".m4a", ".json", ".xml", ".fnt"}


def templates_root() -> Path:
    override = os.getenv("PROSPER_SKILL_TEMPLATES_DIR")
    if override:
        return Path(override)
    data = os.getenv("PROSPER_DATA_DIR") or str(Path(__file__).resolve().parent.parent / "data")
    return Path(data) / "skills" / "templates"


def normalize_platform(platform: Optional[str]) -> str:
    return (platform or "phaser+js").split("+")[0].strip().lower() or "phaser"


def family_key(platform: Optional[str], genre: Optional[str], description: str = "") -> str:
    """The core-loop family used to match a build to a template. 3D engines (Godot, three.js) have their own
    families; a 3D build must never be matched against, or fall back to, a 2D family."""
    if normalize_platform(platform) in ("godot", "threejs"):
        from conductor.game_families import family_of_3d
        return "3d:" + family_of_3d(genre, description)
    return family_of(genre, description)


def normalize_scale(scale: Optional[str]) -> str:
    s = (scale or "small").strip().lower()
    return s if s in SCALE_ORDER else "small"


def plan_scale(plan: Any) -> str:
    fp = getattr(plan, "frontend_plan", None) or {}
    return normalize_scale(fp.get("scale") if isinstance(fp, dict) else None)


def _slot(platform: str, genre: str, scale: str) -> str:
    safe = lambda s: re.sub(r"[^a-z0-9_-]+", "-", s.lower()).strip("-") or "unknown"
    return f"{safe(platform)}__{safe(genre)}__{safe(scale)}"


def _iter_files(root: Path):
    for p in sorted(root.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(root)
        if any(part in _SKIP_DIRS for part in rel.parts):
            continue
        if p.suffix.lower() in _SKIP_SUFFIXES or p.name in ("regen-evidence.json",):
            continue
        try:
            if p.stat().st_size > _MAX_FILE_BYTES:
                continue
        except OSError:
            continue
        yield p, rel.as_posix()


def _is_asset(rel: str) -> bool:
    return "/assets/" in f"/{rel}" and Path(rel).suffix.lower() in _ASSET_SUFFIXES


def score_build(units_dir: Path, play_verdict: Optional[dict]) -> float:
    """0–10 quality score for choosing the canonical template of a slot.

    Playable is the floor (5). Real asset files and code that actually loads
    them are worth the most, then scene count / interaction evidence."""
    score = 0.0
    v = play_verdict or {}
    if str(v.get("verdict", "")).lower() == "playable":
        score += 5.0
    files = list(_iter_files(units_dir)) if units_dir.is_dir() else []
    assets = [r for _, r in files if _is_asset(r) and not r.endswith(".json")]
    if assets:
        score += 1.5
    code = ""
    for p, r in files:
        if p.suffix.lower() in (".js", ".ts") and "node_modules" not in r:
            try:
                code += p.read_text(encoding="utf-8", errors="replace")
            except Exception:
                pass
    loads = len(re.findall(r"this\.load\.(?:image|spritesheet|audio|atlas)\(", code))
    if loads:
        score += min(1.5, 0.25 * loads)
    if "generateTexture" not in code or loads:
        score += 0.5
    scenes = v.get("scene_keys") or v.get("scenes") or []
    score += min(1.0, 0.25 * len(scenes))
    if v.get("fallback_boot") or v.get("is_fallback"):
        score -= 3.0
    # What a reviewer saw when it played the build (conductor/judging): a build that boots but is
    # broken on screen must never outrank a working one as the canonical template of its slot, and
    # each defect it listed costs a little. An unmeasured review changes nothing.
    j = v.get("judge") or {}
    if j.get("measured"):
        if j.get("works") is False:
            score -= 5.0
        score -= min(1.5, 0.25 * len(j.get("defects") or []))
    return round(max(0.0, min(10.0, score)), 2)


def _registry():
    from core.skill_registry import get_game_skill_registry
    return get_game_skill_registry()


def _find_slot_record(reg, platform: str, genre: str, scale: str):
    reg._ensure()
    for s in reg._skills:
        if (s.task_type == TASK_TYPE and s.platform == platform
                and (s.genre or "") == genre and (s.scale or "small") == scale):
            return s
    return None


def _manifest_snippet(tpl_dir: Path, limit: int = 3500) -> str:
    rows = []
    for p, rel in _iter_files(tpl_dir):
        rows.append(f"{rel} ({p.stat().st_size} B)")
    text = "FILES:\n" + "\n".join(rows)
    return text[:limit]


def save_build_skill(
    plan: Any,
    units_dir: Path,
    *,
    play_verdict: Optional[dict] = None,
    source: str = "build",
    force: bool = False,
    name: Optional[str] = None,
    description: Optional[str] = None,
) -> Optional[str]:
    """Snapshot a playable build into its (platform, genre, scale) slot.

    Replaces the slot's template only when the new build scores at least as
    well as the current one (or ``force``). Returns the skill id, or None when
    nothing was saved. Never raises."""
    try:
        from core.skill_registry import GameSkill, _flush

        units_dir = Path(units_dir)
        if not units_dir.is_dir():
            return None
        spec = plan.spec
        platform = normalize_platform(spec.platform)
        genre = (spec.genre or "unknown").strip().lower()
        scale = plan_scale(plan)
        quality = score_build(units_dir, play_verdict)

        reg = _registry()
        current = _find_slot_record(reg, platform, genre, scale)
        if current and not force and quality < (current.quality_score or 0.0):
            print(f"[skills] kept existing {platform}/{genre}/{scale} template "
                  f"(score {current.quality_score} > new {quality})")
            return current.id

        root = templates_root()
        root.mkdir(parents=True, exist_ok=True)
        slot = _slot(platform, genre, scale)
        tpl = root / slot
        staging = root / f".{slot}.staging"
        if staging.exists():
            shutil.rmtree(staging, ignore_errors=True)
        n_files = n_assets = 0
        for p, rel in _iter_files(units_dir):
            dst = staging / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(p, dst)
            n_files += 1
            n_assets += int(_is_asset(rel))
        meta = {
            "platform": platform, "genre": genre, "scale": scale,
            "project_id": spec.id, "title": spec.title, "quality_score": quality,
            "saved_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "units": [u.id for u in plan.units], "source": source,
            "play_verdict": {k: v for k, v in (play_verdict or {}).items()
                             if isinstance(v, (str, int, float, bool, list))},
        }
        (staging / "SKILL.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
        if tpl.exists():
            prev = root / f".{slot}.prev"
            shutil.rmtree(prev, ignore_errors=True)
            tpl.rename(prev)
        staging.rename(tpl)

        snippet = _manifest_snippet(tpl)
        desc = description or (
            f"Proven, browser-playable {genre} game on {platform} at {scale} scale "
            f"({len(plan.units)} units, {n_files} files, {n_assets} asset files). "
            f"Units: {', '.join(meta['units'])}."
        )
        if current:
            current.archived_versions.append(current.code_snippet)
            current.name = name or current.name
            current.description = desc
            current.code_snippet = snippet
            current.version += 1
            current.updated_at = time.time()
            current.quality_score = quality
            current.template_dir = str(tpl)
            current.project_id = spec.id
            current.success_rate = 1.0
            current.verifier_level = "browser-play"
            _flush(reg._skills)
            skill_id = current.id
        else:
            skill = GameSkill(
                name=name or f"{platform.title()} {genre} template ({scale})",
                description=desc,
                code_snippet=snippet,
                task_type=TASK_TYPE,
                success_rate=1.0,
                genre=genre,
                platform=platform,
                mechanic=f"template:{scale}",
                verifier_level="browser-play",
                scale=scale,
                template_dir=str(tpl),
                quality_score=quality,
                project_id=spec.id,
                # memory/skill.py's view of the shared JSONL (/skills API).
                extra={"tags": [platform, genre, f"scale:{scale}", "template", "build-success"],
                       "source": "conductor", "language": "javascript"
                       if platform in ("phaser", "threejs", "babylonjs", "javascript") else "any"},
            )
            skill_id = reg.add(skill)
        print(f"[skills] saved {platform}/{genre}/{scale} template skill {skill_id} "
              f"(score {quality}, {n_files} files, {n_assets} assets) -> {tpl}")
        return skill_id
    except Exception as e:
        print(f"[skills] save_build_skill skipped (non-blocking): {e}")
        return None


_SEEDED = False


def ensure_seed_skills(force: bool = False) -> list:
    """Install committed seed templates (skill_seeds/*) into their slots.

    A seed takes its slot when the slot is empty, its files are gone, or the
    installed record is an older version of the same seed. A build that later
    scores higher than the seed's quality replaces it through save_build_skill.
    Returns the installed skill ids. Never raises."""
    global _SEEDED
    if _SEEDED and not force:
        return []
    _SEEDED = True
    installed = []
    try:
        from core.skill_registry import GameSkill, _flush
        if not seeds_dir().is_dir():
            return []
        reg = _registry()
        reg._ensure()
        for seed in sorted(seeds_dir().iterdir()):
            meta_p = seed / "SKILL.json"
            units = seed / "units"
            if not meta_p.is_file() or not units.is_dir():
                continue
            meta = json.loads(meta_p.read_text(encoding="utf-8"))
            platform = normalize_platform(meta["platform"])
            genre = meta["genre"].strip().lower()
            scale = normalize_scale(meta.get("scale"))
            seed_version = int(meta.get("seed_version", 1))
            quality = float(meta.get("quality_score", 10.0))
            current = _find_slot_record(reg, platform, genre, scale)
            if current and current.template_dir and Path(current.template_dir).is_dir():
                same_seed = (current.extra or {}).get("seed") == seed.name
                if not same_seed and (current.quality_score or 0) >= quality:
                    continue
                if same_seed and int((current.extra or {}).get("seed_version", 0)) >= seed_version and not force:
                    continue
            root = templates_root()
            root.mkdir(parents=True, exist_ok=True)
            tpl = root / _slot(platform, genre, scale)
            staging = root / f".{tpl.name}.staging"
            shutil.rmtree(staging, ignore_errors=True)
            shutil.copytree(units, staging)
            (staging / "SKILL.json").write_text(json.dumps({**meta, "source": "seed"}, indent=2), encoding="utf-8")
            if (seed / "pack.json").is_file():       # the seed's pack manifest travels with its deployment
                shutil.copyfile(seed / "pack.json", staging / "pack.json")
            if tpl.exists():
                shutil.rmtree(tpl, ignore_errors=True)
            staging.rename(tpl)
            desc = meta.get("description") or f"Hand-perfected {genre} template for {platform} ({scale})."
            extra = {"tags": [platform, genre, f"scale:{scale}", "template", "seed"],
                     "source": "seed", "language": "typescript", "seed": seed.name,
                     "seed_version": seed_version}
            if current:
                current.archived_versions.append(current.code_snippet)
                current.name = meta.get("name") or current.name
                current.description = desc
                current.code_snippet = _manifest_snippet(tpl)
                current.version += 1
                current.updated_at = time.time()
                current.quality_score = quality
                current.template_dir = str(tpl)
                current.project_id = meta.get("project_id")
                current.extra = {**(current.extra or {}), **extra}
                _flush(reg._skills)
                sid = current.id
            else:
                sid = reg.add(GameSkill(
                    name=meta.get("name") or f"{platform.title()} {genre} template ({scale})",
                    description=desc, code_snippet=_manifest_snippet(tpl), task_type=TASK_TYPE,
                    success_rate=1.0, genre=genre, platform=platform, mechanic=f"template:{scale}",
                    verifier_level="browser-play", scale=scale, template_dir=str(tpl),
                    quality_score=quality, project_id=meta.get("project_id"), extra=extra,
                ))
            installed.append(sid)
            print(f"[skills] installed seed template {seed.name} -> {tpl} (skill {sid})")
    except Exception as e:
        print(f"[skills] seed install skipped (non-blocking): {e}")
    return installed


def _template_units(tpl: Path) -> list:
    return sorted(p.name for p in tpl.iterdir() if p.is_dir() and p.name != "asset_manifest")


def match_template_unit(unit: Any, template_units: list) -> Optional[str]:
    """The template unit that plays the same role as ``unit``."""
    uid = (getattr(unit, "id", "") or "").lower()
    if uid in template_units:
        return uid
    words = set(re.split(r"[^a-z0-9]+", " ".join(
        str(getattr(unit, a, "") or "") for a in ("id", "title", "summary")).lower()))
    best, best_hits = None, 0
    for tu in template_units:
        hits = sum(1 for k in _ROLE_KEYWORDS.get(tu, ()) if k in words or any(w.startswith(k) for w in words))
        if hits > best_hits:
            best, best_hits = tu, hits
    return best


def _aa_score(skill) -> float:
    """AA score recorded in the template's SKILL.json ("aa_score"), 0 when none."""
    try:
        meta = seeds_dir() / Path(skill.template_dir).name / "SKILL.json"
        return float(json.loads(meta.read_text(encoding="utf-8")).get("aa_score", 0.0))
    except Exception:
        return 0.0


def find_build_skill(platform: str, genre: str, scale: str):
    """Best template skill for a build: same platform required; prefer same
    genre, then the nearest scale tier, then quality."""
    try:
        ensure_seed_skills()
        reg = _registry()
        reg._ensure()
        platform, scale = normalize_platform(platform), normalize_scale(scale)
        genre = (genre or "").strip().lower()
        want = SCALE_ORDER.index(scale)
        best, best_key = None, None
        for s in reg._skills:
            if s.task_type != TASK_TYPE or s.platform != platform:
                continue
            if not s.template_dir or not Path(s.template_dir).is_dir():
                continue
            dist = abs(SCALE_ORDER.index(normalize_scale(s.scale)) - want)
            # same family (same core loop) counts as a genre match: a "space
            # shooter" build may use a "twin-stick" template, never a platformer.
            same_fam = int(family_key(platform, s.genre) == family_key(platform, genre))
            # PROSPER_AA_PREFER=1: within the build's family, the template with the best measured AA score wins
            # over an exact genre-name match (scripts/aa/aa_eval.py; Docs/AA-LOOP.md).
            aa = _aa_score(s) * same_fam if os.getenv("PROSPER_AA_PREFER", "0") == "1" else 0.0
            key = (aa, int((s.genre or "") == genre), same_fam, -dist, s.quality_score or 0.0)
            if best_key is None or key > best_key:
                best, best_key = s, key
        return best
    except Exception as e:
        print(f"[skills] find_build_skill failed (non-blocking): {e}")
        return None


def _read(p: Path, limit: int) -> str:
    try:
        return p.read_text(encoding="utf-8", errors="replace")[:limit]
    except Exception:
        return ""


def _template_skill_context(unit: Any, plan: Any, *, budget: int = 14000) -> str:
    """Prompt block with the matching template's proven files for this unit."""
    try:
        skill = find_build_skill(unit.platform or plan.spec.platform,
                                 unit.genre or plan.spec.genre or "", plan_scale(plan))
        if skill is None:
            return ""
        tpl = Path(skill.template_dir)
        files = [(p, rel) for p, rel in _iter_files(tpl) if p.suffix.lower() in _TEXT_SUFFIXES
                 and not rel.endswith("SKILL.json") and not rel.startswith("asset_manifest/assets/downloaded/")]
        want_genre = (unit.genre or plan.spec.genre or "").strip().lower()
        # A template of another genre (a shooter handed the platformer seed)
        # only lends its boot/asset-loading shape: its gameplay files would
        # pull gravity, jumping and stomping into a game that has none.
        cross = bool(want_genre) and family_key(skill.platform, skill.genre) != family_key(
            skill.platform, want_genre, getattr(plan.spec, "description", "") or "")
        tunit = None if cross else match_template_unit(unit, _template_units(tpl))
        own = [(p, r) for p, r in files if tunit and r.split("/")[0] == tunit]
        shared = [(p, r) for p, r in files
                  if r.startswith("core_config/") and tunit != "core_config" and r.endswith((".ts", ".js"))
                  and not cross]
        boot = [(p, r) for p, r in files if r in ("index.html",)
                or (cross and re.search(r"preload", r, re.I) and r.endswith((".ts", ".js")))]
        assets = [] if cross else [r for _, r in _iter_files(tpl) if _is_asset(r) and not r.endswith(".json")]
        if cross:
            head = (f"\n\n**REFERENCE ONLY — DIFFERENT GENRE: {skill.name}** (genre={skill.genre}; "
                    f"this build is a {want_genre}). Its files below show only how a game on this "
                    f"platform boots and loads real assets. Do NOT copy its gameplay: no gravity, "
                    f"jumping, platforms, stomping or level layout unless THIS spec asks for them. "
                    f"Design the mechanics, entities and art for a {want_genre} from this spec.")
            used = len(head)
            parts = [head]
            for p, rel in boot:
                if used >= budget:
                    break
                body = _read(p, min(5000, budget - used))
                if body.strip():
                    block = f"\n--- reference file `{rel}` ---\n```\n{body}\n```"
                    parts.append(block)
                    used += len(block)
            return "\n".join(parts)

        target_scale = plan_scale(plan)
        parts = [
            f"\n\n**PROVEN TEMPLATE SKILL: {skill.name}** "
            f"(platform={skill.platform}, genre={skill.genre}, scale={skill.scale}, "
            f"quality={skill.quality_score}/10, v{skill.version}). This exact code "
            f"shipped and played in the browser gate. This build is `{target_scale}` scale"
            + ("" if normalize_scale(skill.scale) == target_scale else
               f" — scale the template's content (levels, enemy counts, systems) "
               f"{'up' if SCALE_ORDER.index(target_scale) > SCALE_ORDER.index(normalize_scale(skill.scale)) else 'down'} accordingly")
            + ". Reuse its structure (scene lifecycle, input, physics, asset loading, "
              "HUD, game-over/restart) and adapt names/content to THIS spec and "
              "contracts; do not copy identifiers that conflict with them. "
              "Implement ONLY the scene keys this build's scene plan declares — drop "
              "template scenes the plan does not list, and use the plan's exact key "
              "strings in SCENE_KEYS."
            + (f" The template unit playing this unit's role is `{tunit}`; its files follow."
               if tunit else ""),
        ]
        if assets:
            parts.append("Asset files that loaded correctly in the template "
                         "(load real files like these via this.load.*, never "
                         "placeholder generateTexture boxes):\n" + "\n".join(assets[:20]))
        used = sum(len(x) for x in parts)
        # Generated integration layout: the pipeline writes systems.ts, main.ts
        # and the scenes itself, so the model's only file is glue.ts. Show the
        # template's glue whole (5b5eb647 got Star Lancer's cut at 7000 chars,
        # without the overlap/scoring half, and wired shots per-bullet).
        glue = [(p, r) for p, r in own if r.endswith("/glue.ts")]
        per_file = 7000
        if glue:
            own, shared, boot = glue, [], []
            per_file = budget = max(budget, 18000)
        for p, rel in own + shared + boot:
            if used >= budget:
                break
            body = _read(p, min(per_file, budget - used))
            if body.strip():
                block = f"\n--- template file `{rel}` ---\n```\n{body}\n```"
                parts.append(block)
                used += len(block)
        if not own:
            parts.append("Template units: " + ", ".join(sorted({r.split('/')[0] for _, r in files if '/' in r})))
        try:
            skill.use_count += 1
            from core.skill_registry import _flush
            _flush(_registry()._skills)
        except Exception:
            pass
        return "\n".join(parts)
    except Exception as e:
        print(f"[skills] build_skill_context skipped for {getattr(unit, 'id', '?')}: {e}")
        return ""


def _cli() -> None:
    """python -m conductor.build_skills save <project_id> [--force]
       python -m conductor.build_skills list"""
    import argparse
    ap = argparse.ArgumentParser(prog="python -m conductor.build_skills")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("save")
    s.add_argument("project_id")
    s.add_argument("--force", action="store_true")
    s.add_argument("--workspace", default=os.getenv("PROSPER_CONDUCTOR_WORKSPACE", "data/conductor"))
    s.add_argument("--name")
    sub.add_parser("list")
    a = ap.parse_args()
    if a.cmd == "list":
        reg = _registry(); reg._ensure()
        for sk in reg._skills:
            if sk.task_type == TASK_TYPE:
                print(f"{sk.id}  {sk.platform}/{sk.genre}/{sk.scale}  q={sk.quality_score} v{sk.version} uses={sk.use_count}  {sk.template_dir}")
        return
    from conductor.state import Store
    ws = Path(a.workspace)
    plan = Store(ws / "conductor" / "state.db").get_plan(a.project_id)
    if plan is None:
        raise SystemExit(f"no plan for project {a.project_id} in {ws}")
    units_dir = ws / "projects" / a.project_id / "units"
    verdict = {"verdict": "playable"}
    for vp in (units_dir / "post_merge_verdict.json", units_dir.parent / "post_merge_verdict.json"):
        if vp.is_file():
            verdict = json.loads(vp.read_text(encoding="utf-8"))
            break
    print(save_build_skill(plan, units_dir, play_verdict=verdict, source="manual", force=a.force, name=a.name))


if __name__ == "__main__":
    _cli()


def template_scene_overrides(plan: Any, generated: list, loaded_keys: set) -> dict:
    """Styled menu / game-over scenes from the matching template, keyed by the
    generated file they replace. The generated ones are plain text on a flat
    colour (5b5eb647 shipped them while Star Lancer's styled screens sat in
    the template). A template scene is used only when its class/key match the
    generated one and every texture it draws is loaded in this build; the
    template's title is swapped for this game's."""
    out: dict = {}
    try:
        if normalize_platform(plan.spec.platform) in ("godot", "threejs"):
            return out          # these overrides are Phaser scene files
        skill = find_build_skill(plan.spec.platform, plan.spec.genre or "", plan_scale(plan))
        if skill is None or family_of(skill.genre) != family_of(plan.spec.genre or "",
                                                                 getattr(plan.spec, "description", "") or ""):
            return out
        tpl = Path(skill.template_dir)
        scenes_dir = next((d for d in (tpl / "integration_pass" / "integration_pass" / "scenes",
                                       tpl / "integration_pass" / "scenes") if d.is_dir()), None)
        if scenes_dir is None:
            return out
        meta = {}
        try:
            meta = json.loads((tpl / "SKILL.json").read_text(encoding="utf-8"))
        except Exception:
            pass
        old_title = (meta.get("name") or skill.name or "").split("—")[-1].strip()
        new_title = (getattr(plan.spec, "title", "") or "").strip()
        for rel, body in generated:
            name = posixpath.basename(rel)
            if name not in ("MainMenuScene.ts", "GameOverScene.ts"):
                continue
            src = scenes_dir / name
            if not src.is_file():
                continue
            t = src.read_text(encoding="utf-8")
            key = re.search(r"super\(\s*['\"]([^'\"]+)['\"]", body)
            tkey = re.search(r"super\(\s*['\"]([^'\"]+)['\"]", t)
            if not key or not tkey or key.group(1) != tkey.group(1):
                continue
            # scenes this template screen starts must exist in the generated one too
            if set(re.findall(r"scene\.start\(\s*'([^']+)'", t)) - set(re.findall(r"scene\.start\(\s*['\"]([^'\"]+)['\"]", body)):
                continue
            used = set(re.findall(r"(?:image|tileSprite|sprite)\([^)]*?'([a-z0-9_]+)'", t))
            for pair in re.findall(r"\?\s*'([a-z0-9_]+)'\s*:\s*'([a-z0-9_]+)'", t):
                used.update(pair)  # won ? 'powerup_star' : 'player_ship_damaged'
            used = {u for u in used if not u.startswith("sfx_") and not u.startswith("#")}
            if used - set(loaded_keys):
                print(f"[skills] kept generated {name}: template draws unloaded {sorted(used - set(loaded_keys))}")
                continue
            if old_title and new_title:
                t = t.replace(old_title.upper(), new_title.upper()).replace(old_title, new_title)
                slug_old = re.sub(r"[^a-z0-9]+", "_", old_title.lower()).strip("_")
                slug_new = re.sub(r"[^a-z0-9]+", "_", new_title.lower()).strip("_")
                t = t.replace(slug_old + "_best", slug_new + "_best")
            out[rel] = t
    except Exception as e:
        print(f"[skills] template scene overrides skipped: {e}")
    return out


def build_skill_context(unit: Any, plan: Any, *, budget: int = 14000) -> str:
    """The matching template's proven files for this unit, then reference packs from the whole catalogue (built-in and user-added) that
    resemble the unit. Each half is optional and best-effort: neither may fail a build."""
    main = _template_skill_context(unit, plan, budget=budget)
    extra = ""
    try:
        from conductor.packs import reference_index
        if reference_index.enabled():
            skip = []
            sk = find_build_skill(unit.platform or plan.spec.platform, unit.genre or plan.spec.genre or "", plan_scale(plan))
            if sk is not None:
                skip.append(f"{sk.platform}.{sk.genre}.{normalize_scale(sk.scale)}")
            extra = reference_index.reference_block(unit, plan, exclude_ids=skip)
    except Exception as e:
        print(f"[skills] reference packs skipped for {getattr(unit, 'id', '?')}: {e}")
    return main + extra
