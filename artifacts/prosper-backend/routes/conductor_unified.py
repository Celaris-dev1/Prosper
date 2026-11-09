"""
Unified Conductor API — single API for both UI conductor pages
================================================================
Replaces: game_conductor.py, game_conductor_mmo.py, game_conductor_v2.py
All UI pages (standalone Conductor page + Game page Conductor tab) use this.
"""
from __future__ import annotations

import asyncio
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, BackgroundTasks, HTTPException, Query
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from conductor.service import get_conductor_service
from conductor.models import ProjectSpec, UnitKind, UnitState
from conductor.models import ProjectPlan, Unit


router = APIRouter(prefix="/api/conductor", tags=["Conductor"])


# ──────────────────────────────────────────────────────────────────────────────
# Request / Response Models
# ──────────────────────────────────────────────────────────────────────────────

class ConductorStartRequest(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    description: str = Field(..., min_length=50, description="Full game description with mechanics, systems, progression")
    platform: str = Field(default="", description="Target platform; empty lets Prosper choose (Phaser for 2D, three.js for 3D)")
    genre: str = Field(default="rpg", description="Game genre")
    multiplayer: bool = Field(default=False)
    max_players: int = Field(default=4, ge=1, le=100)
    extra_systems: List[str] = Field(default_factory=list, description="Extra system names to include")
    gdd_id: Optional[str] = Field(None, description="Optional GDD ID for context injection")


class ConductorStartResponse(BaseModel):
    job_id: str
    project_id: str
    system_count: int
    systems: List[Dict[str, Any]]
    poll_url: str
    download_url: str
    message: str


class UnitActionRequest(BaseModel):
    project_id: str
    unit_id: str


class UnitDetailResponse(BaseModel):
    id: str
    title: str
    kind: str
    summary: str
    deliverables: List[str]
    depends_on: List[str]
    contracts_in: List[str]
    contracts_out: List[str]
    platform: str
    genre: str
    platform_layer: str
    patch_budget: int
    priority: int
    status: str
    events: List[Dict[str, Any]]


class ProjectStatusResponse(BaseModel):
    project_id: str
    title: str
    platform: str
    genre: str
    units: List[Dict[str, Any]]
    progress: Dict[str, Any]


class ContractListResponse(BaseModel):
    contracts: List[Dict[str, Any]]


class ContractDetailResponse(BaseModel):
    id: str
    kind: str
    owner_unit: str
    version: int
    body: str


# ──────────────────────────────────────────────────────────────────────────────
# Helpers
# ──────────────────────────────────────────────────────────────────────────────

def _req_to_spec(req: ConductorStartRequest) -> "ProjectSpec":
    """Convert web request to conductor ProjectSpec."""
    # Generate a deterministic project ID from title
    import hashlib
    project_id = hashlib.md5(req.title.encode()).hexdigest()[:8]

    return ProjectSpec(
        id=project_id,
        title=req.title,
        one_liner=req.description[:200],
        description=req.description,
        constraints=req.extra_systems,
        target_stack={
            "language": "gdscript" if req.platform.startswith("godot") else "python",
            "engine": req.platform.split("+")[0],
            "backend": "fastapi",
            "database": "sqlite",
            "orchestration": "docker-compose",
        },
        genre=req.genre,
        platform=req.platform,
        multiplayer=req.multiplayer,
        max_players=req.max_players,
    )


# ──────────────────────────────────────────────────────────────────────────────
# Routes
# ──────────────────────────────────────────────────────────────────────────────

@router.post("/start", response_model=ConductorStartResponse, status_code=202)
async def start_conductor_build(req: ConductorStartRequest, background_tasks: BackgroundTasks):
    """
    Start a new conductor build.
    Returns job_id and system list immediately; build runs in background.
    """
    import hashlib

    # Convert request to spec
    spec = _req_to_spec(req)

    # Get service and start build
    service = get_conductor_service()
    job_id = await service.start_build(spec, {
        "multiplayer": req.multiplayer,
        "platform": req.platform,
        "genre": req.genre,
    })

    # Get the plan to return system list
    service_instance = get_conductor_service()
    plan = service_instance.store.get_plan(spec.id)

    systems = []
    if plan:
        for u in plan.units:
            systems.append({
                "id": u.id,
                "title": u.title,
                "kind": u.kind.value,
                "summary": u.summary,
                "depends_on": u.depends_on,
                "platform": u.platform,
                "genre": u.genre,
            })

    return ConductorStartResponse(
        job_id=spec.id,  # Use spec.id as job_id
        project_id=spec.id,
        system_count=len(systems),
        systems=systems,
        poll_url=f"/api/conductor/status/{spec.id}",
        download_url=f"/api/conductor/download/{spec.id}",
        message=f"Conductor build started — {len(systems)} systems queued",
    )


@router.get("/status/{project_id}", response_model=ProjectStatusResponse)
async def get_build_status(project_id: str):
    """Get current build status for a project."""
    service = get_conductor_service()
    status = service.get_status(project_id)

    if "error" in status:
        raise HTTPException(status_code=404, detail=status["error"])

    return ProjectStatusResponse(**status)


@router.get("/unit/{project_id}/{unit_id}", response_model=UnitDetailResponse)
async def get_unit_detail(project_id: str, unit_id: str):
    """Get detailed info for a specific unit."""
    service = get_conductor_service()
    detail = service.get_unit_detail(project_id, unit_id)

    if "error" in detail:
        raise HTTPException(status_code=404, detail=detail["error"])

    return UnitDetailResponse(**detail)


@router.post("/approve")
async def approve_unit(req: UnitActionRequest):
    """Manually approve a unit (move from AWAITING_REVIEW → APPROVED)."""
    service = get_conductor_service()
    ok = service.approve_unit(req.project_id, req.unit_id)
    if not ok:
        raise HTTPException(status_code=400, detail="Failed to approve unit")
    return {"ok": True, "message": f"Unit {req.unit_id} approved"}


@router.post("/reject")
async def reject_unit(req: UnitActionRequest):
    """Manually reject a unit (move from AWAITING_REVIEW → REJECTED)."""
    service = get_conductor_service()
    ok = service.reject_unit(req.project_id, req.unit_id)
    if not ok:
        raise HTTPException(status_code=400, detail="Failed to reject unit")
    return {"ok": True, "message": f"Unit {req.unit_id} rejected"}


@router.post("/replay")
async def replay_unit(req: UnitActionRequest):
    """Mark a unit as pending so it rebuilds."""
    service = get_conductor_service()
    ok = service.replay_unit(req.project_id, req.unit_id)
    if not ok:
        raise HTTPException(status_code=400, detail="Failed to replay unit")
    return {"ok": True, "message": f"Unit {req.unit_id} marked for rebuild"}


@router.post("/continue")
async def continue_build(req: UnitActionRequest):
    """Continue a stalled build from current state."""
    service = get_conductor_service()
    ok = await service.continue_build(req.project_id, {})
    if not ok:
        raise HTTPException(status_code=400, detail="Failed to continue build")
    return {"ok": True, "message": f"Build {req.project_id} continued"}


@router.get("/contracts/{project_id}", response_model=ContractListResponse)
async def list_contracts(project_id: str):
    """List all contracts for a project."""
    service = get_conductor_service()
    contracts = service.list_contracts(project_id)
    return ContractListResponse(contracts=contracts)


@router.get("/contract/{project_id}/{contract_id}", response_model=ContractDetailResponse)
async def get_contract(project_id: str, contract_id: str):
    """Get full contract body."""
    service = get_conductor_service()
    contract = service.get_contract(project_id, contract_id)
    if not contract:
        raise HTTPException(status_code=404, detail="Contract not found")
    return ContractDetailResponse(**contract)


@router.get("/download/{project_id}")
async def download_build(project_id: str):
    """Download the completed build as ZIP.

    Fail-closed (v1.txt §1.3): if the build was refused, MERGE_FAILED, or
    never reached a "playable" post-merge verdict, the endpoint returns 410
    Gone with the real reason — NOT a zip of the dead build.
    """
    service = get_conductor_service()
    zip_bytes = service.download_zip(project_id)
    if not zip_bytes:
        reason = _download_refusal_reason(service, project_id)
        raise HTTPException(
            status_code=410,
            detail={"reason": reason, "project_id": project_id},
        )

    # Get project title for filename. HTTP headers are latin-1 — strip
    # anything non-ASCII (em-dashes, emoji, etc. in titles would 500 here).
    status = get_conductor_service().get_status(project_id)
    filename = f"{status.get('title', 'build').lower().replace(' ', '-')}.zip"
    filename = filename.encode("ascii", "ignore").decode("ascii")
    filename = "".join(c if (c.isalnum() or c in "-_.") else "-" for c in filename) or "build.zip"

    return StreamingResponse(
        iter([zip_bytes]),
        media_type="application/zip",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


def _download_refusal_reason(service, project_id: str) -> str:
    """Best-effort explanation for why a zip is not being served."""
    import json
    import sqlite3
    from pathlib import Path
    try:
        root = service.workspace / "projects" / project_id / "units"
        if (root / ".merge_failed").is_file():
            return "merge_failed"
        manifest_path = root / "__MERGE_MANIFEST__.json"
        if manifest_path.is_file():
            try:
                manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
                if manifest.get("outcome") == "MERGE_FAILED":
                    return f"merge_failed: {manifest.get('reason', 'unknown')}"
            except Exception:
                pass
        state_db = service.workspace / "conductor" / "state.db"
        if state_db.is_file():
            con = sqlite3.connect(str(state_db))
            con.row_factory = sqlite3.Row
            row = con.execute(
                "SELECT payload FROM events WHERE project_id=? AND kind='build.failed' "
                "ORDER BY created_at DESC LIMIT 1",
                (project_id,),
            ).fetchone()
            con.close()
            if row is not None:
                try:
                    p = json.loads(row["payload"])
                    return f"refused_to_ship: {p.get('error', 'gate failure')}"
                except Exception:
                    return "refused_to_ship"
        return "build_not_playable_or_not_found"
    except Exception:
        return "unknown"


@router.get("/projects")
async def list_projects():
    """List all conductor projects."""
    from conductor.service import get_conductor_service
    service = get_conductor_service()
    from pathlib import Path as _P
    root = _P(service.workspace) / "projects"
    projects = []
    for p in service.store.project_summaries():
        last = p["last"]
        play = last.get("browser.play")
        failed = last.get("build.failed")
        playable = bool(play and play["payload"].get("verdict") == "playable"
                        and (not failed or failed["id"] < play["id"]))
        rs, rd = last.get("repair.start"), last.get("repair.done")
        repairing = bool(rs and (not rd or rd["id"] < rs["id"]))
        has_game = (root / p["id"] / "units" / "index.html").is_file()
        projects.append({
            **{k: p[k] for k in ("id", "title", "genre", "platform", "scale", "created_at")},
            "verdict": play["payload"].get("verdict") if play else None,
            "playable": playable and has_game,
            "play_url": f"/builds/{p['id']}/units/index.html" if has_game else None,
            "repairing": repairing,
            "repaired": bool(play and play["payload"].get("repaired")),
            "failed": bool(failed and (not play or failed["id"] > play["id"])),
        })
    return {"projects": projects}


@router.get("/health")
async def health_check():
    return {"status": "healthy", "service": "conductor"}


@router.get("/health/{project_id}")
async def project_health(project_id: str):
    """Quick diagnostic: units by state + seconds-in-state."""
    import time as _time
    from conductor.service import get_conductor_service
    service = get_conductor_service()
    status = service.get_status(project_id)
    if "error" in status:
        raise HTTPException(status_code=404, detail=status["error"])

    now = _time.time()
    buckets: Dict[str, list] = {}
    for u in status["units"]:
        st = u["status"]
        buckets.setdefault(st, []).append(u["id"])

    return {
        "project_id": project_id,
        "title": status["title"],
        "progress": status["progress"],
        "state_counts": {k: len(v) for k, v in buckets.items()},
        "stuck_building": buckets.get("building", []),
        "awaiting_review": buckets.get("awaiting_review", []),
        "failed": buckets.get("failed", []),
    }


class RebuildRequest(BaseModel):
    project_id: str


@router.get("/results/{project_id}")
async def get_verification_results(project_id: str):
    """Per-unit verification summary (verdicts + notes) for the UI."""
    from conductor.service import get_conductor_service
    service = get_conductor_service()
    status = service.get_status(project_id)
    if "error" in status:
        raise HTTPException(status_code=404, detail=status["error"])
    return {
        "project_id": project_id,
        "title": status.get("title", ""),
        "units": service.store.verification_summary(project_id),
    }


@router.get("/events/{project_id}")
async def get_events(project_id: str, limit: int = 50):
    """Recent build/unit events, newest-first (for the UI Events tab)."""
    from conductor.service import get_conductor_service
    service = get_conductor_service()
    status = service.get_status(project_id)
    if "error" in status:
        raise HTTPException(status_code=404, detail=status["error"])
    events = service.store.recent_events(project_id, limit=limit)
    return {
        "project_id": project_id,
        "events": [
            {
                "id": ev.__dict__.get("event_id", i),
                "kind": ev.kind,
                "unit_id": ev.unit_id,
                "created_at": ev.created_at.isoformat() if ev.created_at else None,
                "payload": ev.payload,
            }
            for i, ev in enumerate(events)
        ],
    }


@router.post("/rebuild")
async def rebuild_project(req: RebuildRequest):
    """Clone an existing project's spec into a fresh project id and rebuild."""
    import uuid
    from conductor.service import get_conductor_service
    from conductor.models import ProjectSpec

    service = get_conductor_service()
    old = service.store.get_plan(req.project_id)
    if not old:
        raise HTTPException(status_code=404, detail=f"project {req.project_id} not found")

    spec = old.spec
    fresh_id = f"{spec.title.lower().replace(' ', '-')[:24]}-{uuid.uuid4().hex[:10]}"
    fresh = ProjectSpec(
        id=fresh_id,
        title=f"{spec.title}",  # keep the same title
        one_liner=spec.one_liner,
        description=spec.description,
        constraints=spec.constraints,
        target_stack=spec.target_stack,
        genre=spec.genre,
        platform=spec.platform,
        multiplayer=spec.multiplayer,
        max_players=spec.max_players,
    )
    job_id = await service.start_build(fresh, {
        "multiplayer": fresh.multiplayer,
        "platform": fresh.platform,
        "genre": fresh.genre,
    })
    return {
        "job_id": job_id,
        "project_id": fresh_id,
        "poll_url": f"/api/conductor/status/{fresh_id}",
        "download_url": f"/api/conductor/download/{fresh_id}",
        "message": f"Fresh rebuild of '{fresh.title}' queued — {fresh_id}",
    }


# ──────────────────────────────────────────────────────────────────────────────
# v1.txt post-fix loop: interactive repair of a shipped build
# ──────────────────────────────────────────────────────────────────────────────
# v1.txt §1.2 follow-up: prevention (the deterministic scaffold injector +
# post-merge liveness check + browser playability probe) catches a lot, but
# not semantic bugs like "paddle doesn't bounce ball" or "no end-game state".
# The user finds these only by playing the game. This endpoint gives them a
# place to paste "what's wrong" and have Prosper iterate until the browser
# probe says playable or 3 attempts are exhausted.
#
# Flow per attempt:
#   1. Read the merged integration_pass/src/scenes/PongScene.ts (or the
#      first <platform>/scene file we find in <units>).
#   2. Run _ensure_phaser_lifecycle on it (idempotent: strips dups, splices
#      bodies, normalizes) so the LLM sees a clean target.
#   3. Prompt the LLM with: current source + the user's feedback + the
#      previous browser-probe output (if any).
#   4. Apply the scaffold injector to the LLM's response.
#   5. Write the new file to disk.
#   6. Re-run the headless browser playability probe.
#   7. If PASS -> return new download URL; if FAIL -> feed the failure mode
#      into attempt N+1 and retry. After 3 attempts return the last failure
#      with the best-effort download still served (HTTP 200) so the user
#      can inspect what was applied.

class FixRequest(BaseModel):
    feedback: str = Field(..., min_length=5, max_length=2000, description="User's report of what's wrong with the game")
    max_attempts: int = Field(default=3, ge=1, le=5)


def _find_target_scene(units_dir: Path) -> Optional[Path]:
    """Locate the scene file the merger assembled. Phaser projects converge
    on integration_pass/src/scenes/<Name>Scene.{ts,js}; fall back to a
    recursive search for the largest .ts/.js file matching `*Scene*` if the
    canonical path is missing (e.g. a future platform doesn't use
    integration_pass naming)."""
    canonical = units_dir / "integration_pass" / "src" / "scenes"
    if canonical.is_dir():
        for ext in (".ts", ".js"):
            hits = sorted(canonical.glob(f"*Scene{ext}"))
            if hits:
                return hits[0]
    # Fallback: largest *Scene*.{ts,js} anywhere under units/
    candidates: list[Path] = []
    for ext in (".ts", ".js"):
        candidates.extend(units_dir.rglob(f"*Scene{ext}"))
    if not candidates:
        return None
    return max(candidates, key=lambda p: p.stat().st_size)


@router.post("/feedback/{project_id}")
async def submit_feedback(project_id: str, req: FixRequest):
    """Self-repair loop, user side: the player says in plain English what's
    wrong with the game ("the enemies can't be killed", "background is grey,
    what's the aim?"). Prosper maps the complaint to the owning unit(s),
    persists it as regen evidence (so the unit's regeneration prompt embeds
    the exact complaint), re-arms those units, and returns which units will
    regenerate. The user then calls /continue to drive the regen + re-merge +
    re-probe. No hand-patching, and the fix is reproducible by the pipeline.
    """
    import json
    from core.llm import llm_call
    from conductor.service import get_conductor_service
    from conductor.models import BuildEvent

    service = get_conductor_service()
    plan = service.store.get_plan(project_id)
    if not plan:
        raise HTTPException(status_code=404, detail=f"project {project_id} not found")

    units = [
        {"id": u.id, "title": u.title, "summary": (u.summary or "")[:200]}
        for u in plan.units
    ]
    # LLM routes the complaint to 1-3 owning units. Deterministic fallback:
    # integration_pass (owns the composed game) + player interaction units.
    chosen: list[str] = []
    try:
        raw = await llm_call(
            "User complaint about a game build:\n" + req.feedback
            + "\n\nUnits in this build:\n"
            + "\n".join(f"- {u['id']}: {u['title']} — {u['summary']}" for u in units)
            + "\n\nWhich 1-3 unit ids OWN the code that must change to fix the "
              "complaint? Consider: gameplay feel/controls/aim -> "
              "player_controller or core gameplay; visuals/background/HUD -> "
              "ui_system or asset_manifest; economy/score -> economy_engine; "
              "enemies/combat -> enemy_ai/combat_system; overall wiring -> "
              "integration_pass. Respond with ONLY a JSON array of unit id "
              "strings, no prose.",
            system="You route game bug reports to the responsible build unit. "
                   "Output only a JSON array of unit ids.",
            mode="code",
            max_tokens=200,
        )
        ids = json.loads(raw[raw.find("["): raw.rfind("]") + 1])
        valid = {u["id"] for u in units}
        chosen = [i for i in ids if i in valid][:3]
    except Exception as _e:
        print(f"[conductor] feedback routing LLM failed, deterministic fallback: {_e}")
    if not chosen:
        valid = {u["id"] for u in units}
        for cand in ("integration_pass", "player_controller", "core_gameplay",
                     "combat_system", "ui_system"):
            if cand in valid:
                chosen.append(cand)
        chosen = chosen[:3]

    # Persist as regen evidence: the builder injects `detail` verbatim into
    # the regenerating unit's prompt as a PRIOR GATE FAILURE-style MUST FIX.
    service._persist_regen_evidence(project_id, {
        "gate": "user-feedback",
        "verdict": "user-complaint",
        "detail": f"USER FEEDBACK (fix this): {req.feedback}",
        "transcript": "",
        "console_errors": None,
    })
    re_armed = [u for u in chosen if service.replay_unit(project_id, u)]
    service.store.append_event(BuildEvent(
        project_id=project_id,
        kind="user.feedback",
        payload={"feedback": req.feedback, "units": re_armed},
    ))
    return {
        "project_id": project_id,
        "feedback": req.feedback,
        "units_to_regen": re_armed,
        "next": f"POST /api/conductor/continue with project_id={project_id} to "
                f"regenerate, re-merge, and re-verify the game",
    }


@router.post("/fix/{project_id}")
async def fix_project(project_id: str, req: FixRequest):
    """Interactive repair: user pastes feedback, system patches the scene
    file via LLM, re-runs the browser playability probe, and iterates up to
    max_attempts times before giving up.
    """
    import json
    from pathlib import Path
    from core.llm import llm_call
    from conductor.builder import _ensure_phaser_lifecycle
    from conductor.service import get_conductor_service

    service = get_conductor_service()
    status = service.get_status(project_id)
    if "error" in status:
        raise HTTPException(status_code=404, detail=status["error"])

    # Locate the workspace + target file.
    workspace_root = Path(service.workspace) / "projects" / project_id / "units"
    if not workspace_root.is_dir():
        raise HTTPException(
            status_code=404,
            detail=f"project {project_id} has no units on disk; was it cleaned up?",
        )
    target = _find_target_scene(workspace_root)
    if not target is None:
        try:
            original = target.read_text(encoding="utf-8", errors="ignore")
        except Exception as _e:
            raise HTTPException(
                status_code=500,
                detail=f"could not read target scene {target}: {_e}",
            )
    else:
        raise HTTPException(
            status_code=404,
            detail=(
                f"no scene file found under {workspace_root}. The build may "
                f"have not produced a Phaser scene (project_id={project_id})."
            ),
        )

    attempts_log: list[dict] = []
    last_feedback = req.feedback

    for attempt in range(1, req.max_attempts + 1):
        # Build the prompt. The LLM sees: target source + user feedback +
        # (on retries) the last probe failure.
        previous_failures = "\n".join(
            f"- Attempt {a['attempt']}: {a.get('verdict','?')} — {a.get('reason','?')}"
            for a in attempts_log
        )
        sys_prompt = (
            "You are a Phaser 3 + TypeScript game developer fixing a real bug "
            "in a merged game file. Return the COMPLETE replacement file. Do "
            "not omit any methods, fields, or the class header. The file MUST "
            "remain a valid Phaser 3 scene (extends Phaser.Scene, has "
            "preload/create/update with real bodies). Do not import any "
            "backend or HTTP modules; client-side only."
        )
        user_prompt = (
            f"=== USER FEEDBACK ===\n{req.feedback}\n\n"
            f"=== PREVIOUS ATTEMPTS ===\n{previous_failures or '(none — first attempt)'}\n\n"
            f"=== CURRENT SCENE FILE ({target.name}) ===\n"
            f"```ts\n{original}\n```\n\n"
            f"=== TASK ===\n"
            f"Apply the user's feedback as a fix. Return ONLY the complete "
            f"replacement TypeScript source for the file (the entire scene "
            f"class). Do not include markdown fences, comments about what "
            f"you changed, or any text other than the source code itself."
        )
        try:
            raw = await llm_call(
                user_prompt,
                system=sys_prompt,
                mode="code",
                max_tokens=6000,
            )
        except Exception as _e:
            attempts_log.append({
                "attempt": attempt,
                "verdict": "llm_error",
                "reason": f"LLM call failed: {_e}",
            })
            continue

        # Strip any markdown fences the model may have added.
        patched = raw.strip()
        if patched.startswith("```"):
            # drop the first fence line
            patched = patched.split("\n", 1)[1] if "\n" in patched else ""
            if patched.endswith("```"):
                patched = patched.rsplit("\n```", 1)[0]

        # Normalize via the scaffold injector so liveness is preserved.
        norm_body, norm_log = _ensure_phaser_lifecycle(patched)
        if norm_log:
            patched = norm_body

        # Persist the patch.
        try:
            target.write_text(patched, encoding="utf-8")
        except Exception as _e:
            attempts_log.append({
                "attempt": attempt,
                "verdict": "write_error",
                "reason": f"could not write {target}: {_e}",
            })
            continue

        # Rebundle: the merged main.js at the project root was assembled by
        # the merger once and contains the OLD scene code. Patching the .ts
        # source is not enough — the browser loads the cached esbuild output.
        # Re-run _bundle_ts_tree against the current on-disk tree so the
        # patched source propagates into the bundled main.js. Falls back to
        # NO-BOOT probe verdict if bundling fails (we then let the user retry
        # with a more specific feedback rather than shipping a stale zip).
        try:
            from core.game_system_merger import _bundle_ts_tree, _find_phaser_boot_module
            file_tree: dict = {}
            for p in workspace_root.rglob("*"):
                if p.is_file():
                    rel = p.relative_to(workspace_root).as_posix()
                    if rel.startswith("units/"):
                        rel = rel[len("units/"):]
                    if not rel:
                        continue
                    try:
                        file_tree[rel] = p.read_text(encoding="utf-8", errors="ignore")
                    except Exception:
                        continue
            boot = _find_phaser_boot_module(file_tree) or "./main.js"
            bundled, extras = _bundle_ts_tree(file_tree, boot)
            if bundled:
                (workspace_root / "main.js").write_text(bundled, encoding="utf-8")
                if extras and "phaser-shim.js" in extras:
                    (workspace_root / "phaser-shim.js").write_text(
                        extras["phaser-shim.js"], encoding="utf-8"
                    )
        except Exception as _be:
            attempts_log.append({
                "attempt": attempt,
                "verdict": "bundle_error",
                "reason": f"re-bundle failed: {_be}",
            })
            continue

        # Run the browser playability probe. The probe is a sync subprocess
        # invocation against the freshly-served workspace; re-publish a
        # static path for the user's project and let the existing
        # verify-play.cjs do its layered check.
        verdict, reason = _run_browser_probe(workspace_root, target, attempt)

        attempts_log.append({
            "attempt": attempt,
            "verdict": verdict,
            "reason": reason,
            "patched_file": str(target.relative_to(workspace_root)),
            "scaffold_log": norm_log,
        })

        if verdict == "playable":
            return {
                "project_id": project_id,
                "status": "fixed",
                "attempts": attempt,
                "download_url": f"/api/conductor/download/{project_id}",
                "play_url": f"/builds/{project_id}/units/{target.relative_to(workspace_root).as_posix()}",
                "log": attempts_log,
            }
        # else loop with the new failure as the additional feedback hint
        last_feedback = (
            f"User feedback: {req.feedback}\n\n"
            f"Previous attempt failed browser probe: {reason}\n"
            f"Re-patch the scene so the probe passes."
        )

    return {
        "project_id": project_id,
        "status": "exhausted",
        "attempts": req.max_attempts,
        "download_url": f"/api/conductor/download/{project_id}",
        "play_url": f"/builds/{project_id}/units/",
        "log": attempts_log,
        "message": (
            f"All {req.max_attempts} patch attempts failed the browser probe. "
            f"The last patched file is on disk at {target}. The download still "
            f"serves whatever was last written. Inspect the log[].reason fields "
            f"and try a more specific feedback."
        ),
    }


def _run_browser_probe(workspace_root: Path, target: Path, attempt: int) -> tuple[str, str]:
    """Run verify-play.cjs against the workspace's units/index.html.

    Returns (verdict, reason). verdict in {"playable", "not_playable",
    "probe_error"}. Tries up to 90s; if Playwright isn't installed or the
    index.html is missing, returns probe_error with the reason.
    """
    import subprocess
    import shutil
    from pathlib import Path as _P

    # The probe needs a built index.html + a static-served workspace. The
    # conductor already mounts projects/<id>/units under /builds/<id>/units
    # (see main.py:633) for the live build, so we can hit
    # /builds/<id>/units/index.html directly.
    project_id = workspace_root.parent.name
    index_html = workspace_root / "index.html"
    if not index_html.exists():
        return ("probe_error", f"no index.html in {workspace_root}")

    # Find the verify-play script.
    here = _P(__file__).resolve().parent
    for cand in (
        here.parent / "scripts" / "verify-play.cjs",  # scripts/ alongside backend/
        here / "scripts" / "verify-play.cjs",
    ):
        if cand.exists():
            script = cand
            break
    else:
        return ("probe_error", "verify-play.cjs not found")

    # Spawn the headless browser. We hit the public /builds/<id>/units/ URL
    # so import maps and module resolution work the same as the live build.
    url = f"http://127.0.0.1:8000/builds/{project_id}/units/index.html"
    try:
        proc = subprocess.run(
            ["node", str(script), url],
            capture_output=True,
            text=True,
            timeout=90,
        )
    except subprocess.TimeoutExpired:
        return ("not_playable", "browser probe exceeded 90s timeout")
    except Exception as _e:
        return ("probe_error", f"probe subprocess failed: {_e}")

    out = (proc.stdout or "") + (proc.stderr or "")
    tail = out[-2000:]
    if "VERDICT: PLAYABLE" in out:
        return ("playable", "browser probe passed")
    # Most failure modes print a single-line VERDICT. Surface the last one.
    last_verdict = ""
    for line in reversed(out.splitlines()):
        if line.startswith("VERDICT:"):
            last_verdict = line.strip()
            break
    if last_verdict:
        return ("not_playable", last_verdict)
    if proc.returncode != 0:
        return ("not_playable", f"probe exit {proc.returncode}: {tail[:300]}")
    return ("probe_error", f"no VERDICT line in probe output (exit {proc.returncode})")