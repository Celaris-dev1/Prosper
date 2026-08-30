"""
Game Builder Route — Prosper 3.3
===================================
Full game build pipeline: Design Subagent → Scaffold → Game Verifier → Test Session.

POST /game/build               — Build from natural language
GET  /game/build/{job_id}      — Poll build job
GET  /game/build               — List all game builds
GET  /game/build/{job_id}/download — Download completed game zip
POST /game/build/{job_id}/assets   — Kick off asset generation
GET  /game/templates           — Example game descriptions per genre
GET  /game/tests               — List all test sessions
GET  /game/test/{session_id}   — Get test session results

3.3 additions vs 3.25:
  - DesignSubagent runs before scaffold (genre palette + HUD + typography)
  - GameVerifier (platform-specific L1-L4) replaces generic verifier
  - GameTestPlanner creates per-game test scripts
  - Game Session Runner plays the game via agent /game/play-session
  - Roblox TestEZ auto-generated alongside game code
  - Patch rounds use session report as context (targeted fixes)
  - Vision revision loop: low score → DesignSubagent.revise() → re-patch
"""
from __future__ import annotations

import asyncio
import json
import os
import shutil
import time
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional

import httpx
from fastapi import APIRouter, BackgroundTasks, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel

from core.game_architect import parse_game_description, generate_game_scaffold_prompt
from core.game_stitcher import GameStitcher, extract_files_from_builder_output
from core.game_verifier import GameVerifier
from core.game_test_planner import generate_test_plan
from core.game_test_patcher import build_patch_context
from core.design_subagent import DesignSubagent
from core.multiplayer_scaffolder import MultiplayerScaffolder
from core.llm import llm_call
from core.skill_harvester import maybe_harvest_skill
from core.gdd_context import load_gdd_context

router = APIRouter(prefix="/game", tags=["game"])

GAME_OUTPUT_DIR = Path(os.getenv("PROSPER_DATA_DIR", "data")) / "games"
GAME_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

AGENT_URL    = os.getenv("AGENT_SERVICE_URL", "http://localhost:3001")
AGENT_SECRET = os.getenv("PROSPER_SECRET_KEY", "")
MAX_PATCH_ROUNDS = int(os.getenv("PROSPER_GAME_MAX_PATCH_ROUNDS", "6"))

_game_jobs: Dict[str, Dict[str, Any]]    = {}
_test_sessions: Dict[str, Dict[str, Any]] = {}


# ── Request models ────────────────────────────────────────────────────────────

class GameBuildRequest(BaseModel):
    description: str
    platform: Optional[str] = None
    deliver_telegram: bool = False
    generate_assets: bool = False
    run_tests: bool = True
    max_patch_rounds: Optional[int] = None
    gdd_id: Optional[str] = None


class GameBuildResponse(BaseModel):
    job_id: str
    spec: Dict[str, Any]
    message: str


# ── POST /game/build ──────────────────────────────────────────────────────────

@router.post("/build", response_model=GameBuildResponse)
async def start_game_build(req: GameBuildRequest, background: BackgroundTasks):
    if not req.description.strip():
        raise HTTPException(400, "description cannot be empty")
    try:
        spec = await parse_game_description(req.description)
    except Exception as e:
        raise HTTPException(500, f"Game architect failed: {e}")
    if req.platform:
        spec["platform"] = req.platform

    job_id = str(uuid.uuid4())
    job: Dict[str, Any] = {
        "id": job_id, "description": req.description, "spec": spec,
        "status": "pending", "events": [], "files": {},
        "design_spec": None, "verify_result": None,
        "test_plan": None, "test_session_id": None,
        "download_url": None, "asset_job_id": None,
        "started_at": time.time(), "ended_at": None, "patch_rounds": 0,
        "gdd_id": req.gdd_id,
    }
    _game_jobs[job_id] = job
    background.add_task(
        _run_game_build, job,
        req.deliver_telegram, req.generate_assets,
        req.run_tests, req.max_patch_rounds or MAX_PATCH_ROUNDS,
    )
    p, g = spec.get("platform", "?"), spec.get("genre", "?")
    title = spec.get("title", "your game")
    mp = "multiplayer" if spec.get("multiplayer") else "single-player"
    return GameBuildResponse(
        job_id=job_id, spec=spec,
        message=(
            f"Building '{title}' ({p} · {g} · {mp}). "
            f"3.3 pipeline: Design → Scaffold → Verify → Test. "
            f"Poll GET /game/build/{job_id}"
        ),
    )


# ── GET /game/build/{job_id} ──────────────────────────────────────────────────

@router.get("/build/{job_id}")
async def get_game_build(job_id: str):
    job = _game_jobs.get(job_id)
    if not job:
        raise HTTPException(404, f"Job '{job_id}' not found")
    return {
        "id": job["id"], "status": job["status"], "spec": job["spec"],
        "events": job["events"], "file_count": len(job["files"]),
        "files": list(job["files"].keys()),
        "design_spec": job.get("design_spec"),
        "verify_result": job.get("verify_result"),
        "test_plan": job.get("test_plan"),
        "test_session_id": job.get("test_session_id"),
        "patch_rounds": job.get("patch_rounds", 0),
        "download_url": job["download_url"],
        "asset_job_id": job["asset_job_id"],
        "started_at": job["started_at"], "ended_at": job["ended_at"],
    }


@router.get("/build")
async def list_game_builds():
    return [
        {"id": j["id"], "title": j["spec"].get("title", "?"),
         "platform": j["spec"].get("platform", "?"), "genre": j["spec"].get("genre", "?"),
         "status": j["status"], "patch_rounds": j.get("patch_rounds", 0),
         "started_at": j["started_at"]}
        for j in _game_jobs.values()
    ]


@router.get("/build/{job_id}/download")
async def download_game(job_id: str):
    job = _game_jobs.get(job_id)
    if not job:
        raise HTTPException(404, "Job not found")
    if job["status"] not in ("done", "done_with_errors"):
        raise HTTPException(400, f"Build not complete (status: {job['status']})")
    zip_path = job.get("zip_path")
    if not zip_path or not Path(zip_path).exists():
        raise HTTPException(404, "ZIP not found")
    title = job["spec"].get("title", "game").replace(" ", "_")
    return FileResponse(zip_path, filename=f"{title}.zip", media_type="application/zip")


@router.post("/build/{job_id}/assets")
async def start_asset_generation(job_id: str, background: BackgroundTasks):
    job = _game_jobs.get(job_id)
    if not job:
        raise HTTPException(404, "Job not found")
    from core.game_asset_pipeline import GameAssetPipeline
    pipeline = GameAssetPipeline(job.get("spec", {}))
    job["asset_job_id"] = pipeline.job.id
    background.add_task(pipeline.run)
    return {"asset_job_id": pipeline.job.id,
            "message": f"Poll GET /game/assets/{pipeline.job.id}"}


@router.get("/tests")
async def list_test_sessions():
    return list(_test_sessions.values())


@router.get("/test/{session_id}")
async def get_test_session(session_id: str):
    s = _test_sessions.get(session_id)
    if not s:
        raise HTTPException(404, f"Session '{session_id}' not found")
    return s


@router.get("/templates")
async def get_game_templates():
    return {
        "roblox": [
            {"genre": "shooter", "description": "Build a single-player Roblox space shooter where waves of alien ships attack the player. Include a score system, health bar, boss every 5 waves, and save the high score with DataStore."},
            {"genre": "tycoon", "description": "Build a pizza restaurant tycoon on Roblox. Players buy droppers that produce pizza ingredients, a conveyor carries them to a collector that earns cash. Include game passes."},
            {"genre": "rpg", "description": "Build a Roblox fantasy RPG with sword combat, leveling system, quest NPCs, inventory, and a dungeon area. Save all player progress."},
        ],
        "phaser": [
            {"genre": "shooter", "description": "Build a Phaser 3 browser space shooter with three enemy types, power-ups, a boss fight every 3 levels, and a local leaderboard."},
            {"genre": "platformer", "description": "Build a Phaser 3 platformer with tilemap levels, collectible coins, moving platforms, and enemy slimes that patrol."},
        ],
        "godot": [
            {"genre": "platformer", "description": "Build a Godot 4 2D platformer with a CharacterBody2D player, moving platforms, collectible coins, enemies with patrol AI, and a score HUD."},
            {"genre": "survival", "description": "Build a Godot 4 top-down survival game with resource gathering, crafting, hunger/health meters, day-night cycle, and enemy AI."},
        ],
        "pygame": [
            {"genre": "shooter", "description": "Build a Python pygame retro space shooter with asteroid enemies, a laser weapon, lives system, and top-score saving."},
        ],
    }


# ── POST /game/design ─────────────────────────────────────────────────────────

class GameDesignRequest(BaseModel):
    genre: str = "shooter"
    platform: str = "phaser+js"
    vibe: str


@router.post("/design")
async def generate_design_spec(req: GameDesignRequest):
    """Run the DesignSubagent standalone — returns a full design spec for UI preview & editing."""
    fake_spec = {
        "genre": req.genre,
        "platform": req.platform,
        "title": f"{req.genre.title()} Game",
        "description": req.vibe,
        "multiplayer": False,
        "monetization": False,
    }
    try:
        agent = DesignSubagent()
        result = await agent.generate(fake_spec)
        return result.to_dict()
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


# ── POST /game/multiplayer ────────────────────────────────────────────────────

class MultiplayerRequest(BaseModel):
    game_description: str
    platform: str = "phaser+js"
    max_players: int = 4
    room_mode: str = "public"          # public | private | friend-code
    sync_strategy: str = "server-authoritative"  # server-authoritative | client-authoritative | lockstep
    features: List[str] = []           # chat | spectators | reconnect


@router.post("/multiplayer")
async def generate_multiplayer(req: MultiplayerRequest):
    """Generate a complete WebSocket multiplayer server + client integration snippet."""
    try:
        scaffolder = MultiplayerScaffolder()
        result = await scaffolder.generate(
            game_description=req.game_description,
            platform=req.platform,
            max_players=req.max_players,
            room_mode=req.room_mode,
            sync_strategy=req.sync_strategy,
            features=req.features,
        )
        return result.to_dict()
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


# ── Background build task ────────────────────────────────────────────────────

async def _run_game_build(
    job: Dict, deliver_telegram: bool, gen_assets: bool,
    run_tests: bool, max_patch_rounds: int,
):
    job["status"] = "running"
    spec   = job["spec"]
    title  = spec.get("title", "game")
    platform = spec.get("platform", "phaser+js")
    out_dir  = GAME_OUTPUT_DIR / job["id"]
    out_dir.mkdir(parents=True, exist_ok=True)

    def emit(etype: str, msg: str, detail: str = ""):
        job["events"].append({"time": time.time(), "type": etype,
                               "message": msg, "detail": detail})

    try:
        # ── 1. Design Subagent ───────────────────────────────────────────────
        emit("design", f"🎨 Design Subagent: palette + HUD for {title}...",
             f"Genre={spec.get('genre')} Platform={platform}")
        design_agent = DesignSubagent()
        design_spec  = await design_agent.run(spec)
        job["design_spec"] = design_spec.to_dict()
        emit("design",
             f"🎨 Palette ready: primary={design_spec.palette.primary} "
             f"bg={design_spec.palette.background}",
             design_spec.vibe_notes[:120])


        # ── 2.5. Multiplayer Scaffolder (auto-wired when multiplayer=true) ───────
        if spec.get('multiplayer'):
            emit('multiplayer', '🔌 Auto-wiring multiplayer scaffold...',
                 f'platform={platform}')
            try:
                mp_scaffolder = MultiplayerScaffolder()
                mp_result = await mp_scaffolder.generate(
                    game_description=spec.get('description', title),
                    platform=platform,
                    max_players=spec.get('max_players', 4),
                    room_mode=spec.get('room_mode', 'public'),
                    sync_strategy=spec.get('sync_strategy', 'server-authoritative'),
                    features=spec.get('multiplayer_features', ['chat']),
                )
                # Merge multiplayer files into the build
                for fname, fcontents in mp_result.files.items():
                    spec.setdefault('extra_files', {})[fname] = fcontents
                emit('multiplayer', f'✅ Multiplayer scaffold ready — {len(mp_result.files)} file(s)')
            except Exception as mp_err:
                emit('multiplayer', f'⚠️ Multiplayer scaffold failed: {mp_err}')

        # ── 2. Test Plan ─────────────────────────────────────────────────────
        emit("test_plan", "📋 Generating test plan for this game's mechanics...")
        test_plan = await generate_test_plan(spec)
        job["test_plan"] = test_plan.to_dict()
        if platform == "roblox+lua" and test_plan.testez_source:
            spec.setdefault("extra_files", {})["tests/GameTests.spec.lua"] = test_plan.testez_source
            emit("test_plan", "🧪 Roblox TestEZ file generated")
        else:
            emit("test_plan",
                 f"📋 {len(test_plan.steps)} test steps ready for {spec.get('genre')}")

        # ── 3. Scaffold ──────────────────────────────────────────────────────
        emit("architect", f"🏗️ Architecting {title}",
             f"{platform} · {spec.get('genre')}")
        scaffold_prompt = await generate_game_scaffold_prompt(spec)
        scaffold_prompt += "\n\n" + design_spec.to_scaffold_context()

        gdd_context = load_gdd_context(job.get("gdd_id"))
        if gdd_context:
            scaffold_prompt = gdd_context + "\n\n" + scaffold_prompt
            emit("memory", f"📚 GDD context loaded ({len(gdd_context)} chars)")

        emit("scaffold", "📄 Generating game files with LLM...")

        _SCAFFOLD_SYS = (
            "You are Prosper 3.3's Game Scaffolder.\n"
            "Output EVERY game file using this format:\n\n"
            "=== FILE: <path> ===\n```<lang>\n<full content>\n```\n\n"
            "Rules: no prose between blocks. Production-ready code.\n"
            "Apply the Design Spec palette and HUD layout in ALL UI code.\n"
            "Roblox: task.wait(), Godot 4: CharacterBody2D+move_and_slide(), "
            "Phaser: 3.70+ API, Pygame: 60fps clock+sprite groups.\n"
        )
        raw_scaffold = await llm_call(scaffold_prompt, system=_SCAFFOLD_SYS, mode="code")
        files = extract_files_from_builder_output(raw_scaffold)

        if not files:
            raise ValueError("Scaffolder returned no files")

        # Inject TestEZ
        if platform == "roblox+lua" and test_plan.testez_source:
            files["tests/GameTests.spec.lua"] = test_plan.testez_source

        for fname in list(files.keys())[:6]:
            emit("file", f"📄 {fname}")
        if len(files) > 6:
            emit("file", f"📄 ... and {len(files) - 6} more")
        job["files"] = files
        # Merge any extra files (e.g., from multiplayer scaffolder)
        extra = spec.get('extra_files', {})
        if extra:
            files.update(extra)

        # ── 4. Stitch ────────────────────────────────────────────────────────
        emit("stitch", f"🧩 Stitching {len(files)} files into {platform} layout...")
        stitcher = GameStitcher(spec, files, str(out_dir))
        game_dir = stitcher.stitch()
        zip_path = stitcher.zip(game_dir)
        job["zip_path"]     = zip_path
        job["download_url"] = f"/game/build/{job['id']}/download"

        # ── 4.5. Phaser web build (npm install + npm run build) ───────────────
        if platform == "phaser+js":
            emit("build", "📦 Building Phaser project (npm install + npm run build)...")
            try:
                import subprocess
                result = subprocess.run(
                    ["npm", "ci"],
                    cwd=game_dir,
                    capture_output=True,
                    text=True,
                    timeout=180,
                )
                if result.returncode != 0:
                    # Try npm install if ci fails (no package-lock.json)
                    emit("build", "⚠️ npm ci failed, trying npm install...")
                    result = subprocess.run(
                        ["npm", "install"],
                        cwd=game_dir,
                        capture_output=True,
                        text=True,
                        timeout=180,
                    )
                    if result.returncode != 0:
                        raise RuntimeError(f"npm install failed: {result.stderr}")

                result = subprocess.run(
                    ["npm", "run", "build"],
                    cwd=game_dir,
                    capture_output=True,
                    text=True,
                    timeout=180,
                )
                if result.returncode != 0:
                    raise RuntimeError(f"npm run build failed: {result.stderr}")

                emit("build", "✅ Phaser build complete — dist/ folder ready")
            except FileNotFoundError:
                emit("build", "⚠️ npm not found — skipping Phaser build (install Node.js for web play)")
            except subprocess.TimeoutExpired:
                emit("build", "⚠️ Phaser build timed out")
            except Exception as e:
                emit("build", f"⚠️ Phaser build failed: {e}")

        # ── 5. Game Verifier ─────────────────────────────────────────────────
        emit("verify", f"🔍 Game Verifier ({platform}) — L1 static...")
        verifier = GameVerifier(game_dir, spec, emit=lambda t, m: emit(t, m))
        vr = await verifier.verify()
        job["verify_result"] = vr.summary()

        patch_ctx = vr.summary()
        rounds = 0

        while not vr.passed and rounds < max_patch_rounds:
            emit("patch", f"🔧 Patch round {rounds + 1} — fixing {len(vr.errors)} error(s)...")
            files, game_dir = await _patch_once(
                files, spec, out_dir, game_dir, patch_ctx, design_spec, emit)
            rounds += 1
            job["patch_rounds"] = rounds
            verifier = GameVerifier(game_dir, spec, emit=lambda t, m: emit(t, m))
            vr = await verifier.verify()
            job["verify_result"] = vr.summary()
            patch_ctx = vr.summary()
            if vr.passed:
                zip_path = GameStitcher(spec, files, str(out_dir)).zip(game_dir)
                job["zip_path"] = zip_path
                emit("verify", f"✅ Verifier passed after patch round {rounds}")
                break

        # ── 6. Game Test Session ─────────────────────────────────────────────
        if run_tests and platform in ("phaser+js", "godot+gdscript"):
            report = await _run_test_session(
                job, spec, game_dir, test_plan,
                design_agent, design_spec, vr.vision_summary, emit,
            )
            if report and report.get("summary", {}).get("failed", 0) > 0:
                failed = report["summary"]["failed"]
                emit("patch",
                     f"🔧 {failed} test(s) failed — targeted game patch round...")
                pctx = build_patch_context(
                    report, spec, vision_summary=vr.vision_summary)
                for _ in range(min(3, max_patch_rounds - rounds)):
                    files, game_dir = await _patch_once(
                        files, spec, out_dir, game_dir, pctx, design_spec, emit)
                    rounds += 1
                    job["patch_rounds"] = rounds

                zip_path = GameStitcher(spec, files, str(out_dir)).zip(game_dir)
                job["zip_path"] = zip_path

        elif run_tests and platform == "roblox+lua":
            emit("test", "🧪 Roblox TestEZ included in build — run via Roblox Studio TestService")

        # ── 7. Done ──────────────────────────────────────────────────────────
        emit("success",
             f"✅ {title} complete! {len(files)} files · {rounds} patch round(s)",
             f"Download: /game/build/{job['id']}/download")
        job["status"]   = "done"
        job["ended_at"] = time.time()

        asyncio.create_task(maybe_harvest_skill(
            task_type="game_build", goal=job["description"],
            steps=[e["message"] for e in job["events"]],
            result=f"Built {title} ({platform}, {spec.get('genre')}, {len(files)} files)",
        ))

        if deliver_telegram:
            try:
                from core.emailer import send_telegram_file
                await send_telegram_file(zip_path,
                    caption=f"🎮 {title} — Prosper 3.3 game build complete!")
                emit("info", "📨 Sent to Telegram")
            except Exception as te:
                emit("info", f"Telegram delivery failed: {te}")

        if gen_assets:
            from core.game_asset_pipeline import GameAssetPipeline
            pipeline = GameAssetPipeline(spec)
            job["asset_job_id"] = pipeline.job.id
            asyncio.create_task(pipeline.run())
            emit("info", f"🎨 Asset generation started ({pipeline.job.id})")

            # Also fetch assets from free sites using asset router
            try:
                from core.asset_router import fetch_assets_for_spec
                from core.gdd_parser import GDDBuildSpec
                emit("info", f"🌍 Fetching free assets from OpenGameArt, Kenney.nl, etc.")
                # Create minimal GDD spec with required fields
                gdd_spec_dict = {
                    "title": spec.get("title", "Untitled Game"),
                    "genre": spec.get("genre", "unknown"),
                    "description": spec.get("description", spec.get("summary", "A game")),
                }
                # Add optional fields if present
                for key in ["genre_profile", "ship_classes", "unit_classes", "item_types",
                           "combat_formulas", "economy_rules", "progression_rules",
                           "server_services", "ui_screens", "faction_caps",
                           "world_rules", "raw_sections"]:
                    if key in spec:
                        gdd_spec_dict[key] = spec[key]
                gdd_spec = GDDBuildSpec(**gdd_spec_dict)
                asset_result = await fetch_assets_for_spec(gdd_spec)
                job["free_assets"] = asset_result.to_dict()
                emit("info", f"✅ Downloaded {len(asset_result.assets)} free assets")
            except Exception as fetch_err:
                emit("warning", f"⚠️ Free asset fetch failed: {fetch_err}")

    except Exception as e:
        job["status"]   = "failed"
        job["ended_at"] = time.time()
        emit("error", f"❌ Build failed: {e}", str(e))


# ── Single patch round ────────────────────────────────────────────────────────

_PATCH_SYS = """You are Prosper 3.3's Game Patcher.
Return ONLY FILE blocks for files that need to change. No prose. No unchanged files.

=== FILE: <path> ===
```<lang>
<full new content>
```

Fix ONLY what failed. For movement: fix physics at root cause.
For null refs: add null check or fix node path.
For HUD: add missing node, apply design palette.
Be surgical."""

async def _patch_once(
    files: Dict[str, str],
    spec: Dict,
    out_dir: Path,
    game_dir: str,
    patch_context: str,
    design_spec,
    emit,
) -> tuple:
    dump = "\n\n".join(
        f"=== {fp} ===\n{content[:1800]}"
        for fp, content in files.items()
    )
    prompt = (
        f"Goal: '{spec.get('title')}' ({spec.get('platform')}, {spec.get('genre')})\n\n"
        f"{patch_context}\n\n"
        f"Design primary: {getattr(design_spec, 'palette', None) and design_spec.palette.primary or 'default'}\n\n"
        f"Current files:\n{dump}\n\n"
        "Emit only FILE blocks for what must change."
    )
    try:
        raw = await llm_call(prompt, system=_PATCH_SYS, mode="code")
        patches = extract_files_from_builder_output(raw)
        if patches:
            files.update(patches)
            for pf in patches:
                emit("file", f"✏️ Patched: {pf}")
    except Exception as pe:
        emit("patch", f"Patch round error: {pe}")

    stitcher = GameStitcher(spec, files, str(out_dir))
    new_game_dir = stitcher.stitch()
    return files, new_game_dir


# ── Test session runner ───────────────────────────────────────────────────────

async def _run_test_session(
    job: Dict, spec: Dict, game_dir: str,
    test_plan, design_agent: DesignSubagent,
    design_spec, vision_summary_from_verify: Optional[str],
    emit,
) -> Optional[Dict]:
    platform   = spec.get("platform", "phaser+js")
    session_id = str(uuid.uuid4())[:8]

    meta: Dict[str, Any] = {
        "id": session_id, "job_id": job["id"],
        "title": spec.get("title", "game"), "platform": platform,
        "status": "running", "started_at": time.time(),
        "test_plan": test_plan.to_dict(), "report": None,
    }
    _test_sessions[session_id] = meta
    job["test_session_id"] = session_id

    emit("test",
         f"🎮 Test session starting ({len(test_plan.steps)} steps)...",
         f"session_id={session_id}")

    static_dir: Optional[str] = None
    if platform == "godot+gdscript":
        exp = Path(game_dir) / "_web_export"
        if exp.exists() and (exp / "index.html").exists():
            static_dir = str(exp)
    elif platform == "phaser+js":
        dist = Path(game_dir) / "dist"
        static_dir = str(dist) if dist.exists() else str(game_dir)

    if not static_dir or not Path(static_dir).exists():
        emit("test", "⚠️ No web-ready build found — skipping visual test session")
        meta["status"] = "skipped"
        return None

    try:
        async with httpx.AsyncClient(timeout=120) as client:
            resp = await client.post(
                f"{AGENT_URL}/game/play-session",
                headers={"X-Prosper-Secret": AGENT_SECRET},
                json={
                    "static_dir": static_dir, "port": 8766,
                    "test_plan": test_plan.steps,
                    "viewport_width": 800, "viewport_height": 600,
                    "session_timeout_ms": 90000,
                },
            )
        if resp.status_code != 200:
            emit("test", f"⚠️ Agent error: {resp.text[:80]}")
            meta["status"] = "error"
            return None

        report = resp.json()
        meta["report"]     = report
        meta["status"]     = "done"
        meta["ended_at"]   = time.time()

        s = report.get("summary", {})
        emit("test",
             f"🎮 Session: {s.get('passed',0)}✅ {s.get('failed',0)}❌ "
             f"{s.get('warned',0)}⚠️  overall={report.get('overall','?')}",
             f"session_id={session_id}")

        # Vision revision if screenshot available
        first_shot = next(
            (r["screenshot_path"] for r in report.get("results", [])
             if r.get("screenshot_path")), None)
        if first_shot:
            try:
                async with httpx.AsyncClient(timeout=30) as client:
                    vr = await client.post(
                        f"{AGENT_URL}/game/analyze-canvas",
                        headers={"X-Prosper-Secret": AGENT_SECRET},
                        json={"screenshot_path": first_shot},
                    )
                if vr.status_code == 200:
                    analysis = vr.json().get("analysis", {})
                    score = float(analysis.get("score", 10))
                    if score < 6 and design_spec:
                        issues = "; ".join(analysis.get("issues", [])[:3])
                        emit("design",
                             f"🎨 Vision score {score:.0f}/10 — revising design spec...")
                        revised = await design_agent.revise(design_spec, issues, spec)
                        job["design_spec"] = revised.to_dict()
                        emit("design", "🎨 Design spec revised for next patch")
            except Exception:
                pass

        return report

    except httpx.ConnectError:
        emit("test", "⚠️ Agent not reachable — test session skipped")
        meta["status"] = "skipped"
        return None
    except Exception as e:
        emit("test", f"⚠️ Test session error: {e}")
        meta["status"] = "error"
        return None
