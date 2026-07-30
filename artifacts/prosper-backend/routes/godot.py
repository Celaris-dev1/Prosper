"""
routes/godot.py — Prosper Godot Live Editor Integration
========================================================
WS   /godot/live              — bidirectional error stream from editor plugin
POST /godot/fix-error         — single-shot: error message → patch
POST /godot/generate-script   — generate a new .gd file for a node type
POST /godot/add-feature       — add a feature to open files
GET  /godot/loop-status/{id}  — poll autonomous fix session status
POST /godot/learn-docs        — trigger /learn on Godot docs (one-time or scheduled)
"""
from __future__ import annotations

import asyncio
import json
import uuid
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, WebSocket, WebSocketDisconnect, HTTPException
from pydantic import BaseModel

from core.secrets import get_prosper_secret_key
from core.godot_error_loop import (
    GodotErrorLoop, LoopSession, generate_feature_patch, classify_error
)

router = APIRouter(tags=["godot"])

_ws_sessions:   Dict[str, WebSocket]   = {}
_loop_sessions: Dict[str, LoopSession] = {}


# ── WebSocket live bridge ─────────────────────────────────────────────────────

@router.websocket("/live")
async def godot_live(ws: WebSocket):
    await ws.accept()
    # Check for the X-Prosper-Secret header
    secret = ws.headers.get("X-Prosper-Secret")
    expected = get_prosper_secret_key()
    if not secret or secret != expected:
        await ws.close(code=4001, reason="Invalid or missing X-Prosper-Secret header")
        return
    session_id: Optional[str] = None

    try:
        while True:
            raw = await asyncio.wait_for(ws.receive_text(), timeout=300)
            msg: Dict[str, Any] = json.loads(raw)

            session_id = msg.get("session_id", session_id)
            if session_id:
                _ws_sessions[session_id] = ws

            msg_type = msg.get("type", "")

            if msg_type in ("lsp_error", "runtime_error", "runtime_break"):
                session = _loop_sessions.setdefault(
                    session_id or str(uuid.uuid4()),
                    LoopSession(session_id=session_id or str(uuid.uuid4()))
                )
                loop = GodotErrorLoop(session=session, emit=lambda m: _emit(ws, m))
                asyncio.create_task(loop.handle_error(msg))

            elif msg_type == "fix_request":
                session = _loop_sessions.setdefault(
                    session_id or str(uuid.uuid4()),
                    LoopSession(session_id=session_id or str(uuid.uuid4()))
                )
                loop = GodotErrorLoop(session=session, emit=lambda m: _emit(ws, m))
                error = msg.get("error", {})
                content = msg.get("file_content", "")
                game_spec = msg.get("game_spec", {})
                iteration = msg.get("iteration", 1)
                patches, explanation = await loop.fix_single(error, content, game_spec, iteration)
                await ws.send_json({
                    "type": "fix_proposal",
                    "patches": patches,
                    "explanation": explanation,
                    "iteration": iteration,
                })

            elif msg_type == "feature_request":
                instruction = msg.get("instruction", "")
                open_files  = msg.get("open_files", [])
                game_spec   = msg.get("game_spec", {})
                patches, explanation = await generate_feature_patch(
                    instruction, open_files, game_spec)
                await ws.send_json({
                    "type": "fix_proposal",
                    "patches": patches,
                    "explanation": explanation,
                    "is_feature": True,
                })

            elif msg_type == "ping":
                await ws.send_json({"type": "pong", "session_id": session_id})

            # FIX: Route command_result messages to the dispatcher
            elif msg_type == "command_result":
                await _handle_command_result_from_plugin(msg)

    except WebSocketDisconnect:
        pass
    except asyncio.TimeoutError:
        pass
    except Exception as e:
        try:
            await ws.send_json({"type": "error", "message": str(e)})
        except Exception:
            pass
    finally:
        if session_id and session_id in _ws_sessions:
            del _ws_sessions[session_id]


def _emit(ws: WebSocket, msg: Dict):
    asyncio.create_task(ws.send_json(msg))


# ── REST endpoints ────────────────────────────────────────────────────────────

class FixErrorRequest(BaseModel):
    error_message: str
    file_path: str
    file_content: str
    line: int = 0
    stack_trace: List[str] = []
    game_spec: Dict[str, Any] = {}
    iteration: int = 1


@router.post("/fix-error")
async def fix_error(req: FixErrorRequest):
    session = LoopSession()
    loop = GodotErrorLoop(session=session, emit=lambda m: None)
    error = {
        "message":     req.error_message,
        "file":        req.file_path,
        "line":        req.line,
        "stack_trace": req.stack_trace,
    }
    patches, explanation = await loop.fix_single(
        error, req.file_content, req.game_spec, req.iteration)
    error_class = classify_error(error)
    return {
        "patches":     patches,
        "explanation": explanation,
        "error_class": error_class,
        "session":     session.to_dict(),
    }


class GenerateScriptRequest(BaseModel):
    node_type: str
    genre: str = "platformer"
    description: str
    existing_scripts: List[str] = []
    platform: str = "godot+gdscript"


@router.post("/generate-script")
async def generate_script(req: GenerateScriptRequest):
    from core.llm import llm_call
    existing_ctx = "\n".join(req.existing_scripts[:3]) if req.existing_scripts else "None"
    prompt = (
        f"Generate a complete GDScript file for a Godot 4 {req.genre} game.\n"
        f"Node type: {req.node_type}\n"
        f"Requirements: {req.description}\n"
        f"Existing scripts context:\n{existing_ctx[:1000]}\n\n"
        f"Rules:\n"
        f"- Use Godot 4 syntax only (no yield, no old connect syntax)\n"
        f"- class_name must match the node type\n"
        f"- All @onready vars must reference real node paths\n"
        f"- Return ONLY the raw GDScript file content, no markdown"
    )
    system = (
        "You are a Godot 4 GDScript expert. "
        "Generate complete, production-ready GDScript. "
        "No markdown fences. No explanations. Raw GDScript only."
    )
    content = await llm_call(prompt, system=system, mode="code")
    filename = req.node_type.replace(" ", "") + ".gd"
    return {"filename": filename, "content": content, "node_type": req.node_type}


class AddFeatureRequest(BaseModel):
    instruction: str
    open_files: List[Dict[str, str]] = []
    game_spec: Dict[str, Any] = {}


@router.post("/add-feature")
async def add_feature(req: AddFeatureRequest):
    patches, explanation = await generate_feature_patch(
        req.instruction, req.open_files, req.game_spec)
    return {"patches": patches, "explanation": explanation}


@router.get("/loop-status/{session_id}")
async def loop_status(session_id: str):
    session = _loop_sessions.get(session_id)
    if not session:
        raise HTTPException(404, f"Session '{session_id}' not found")
    return session.to_dict()


@router.get("/sessions")
async def list_sessions():
    return [s.to_dict() for s in _loop_sessions.values()]


class LearnDocsRequest(BaseModel):
    schedule: bool = False
    interval_days: int = 7


@router.post("/learn-docs")
async def learn_godot_docs(req: LearnDocsRequest):
    """Trigger /learn on the Godot documentation — builds the knowledge base."""
    godot_seeds = [
        "https://docs.godotengine.org/en/stable/tutorials/scripting/gdscript/gdscript_basics.html",
        "https://docs.godotengine.org/en/stable/tutorials/physics/",
        "https://docs.godotengine.org/en/stable/classes/class_characterbody2d.html",
        "https://docs.godotengine.org/en/stable/classes/class_characterbody3d.html",
        "https://docs.godotengine.org/en/stable/tutorials/scripting/gdscript/gdscript_exports.html",
        "https://docs.godotengine.org/en/stable/tutorials/scripting/signals.html",
        "https://docs.godotengine.org/en/stable/tutorials/migration_guides/upgrading_to_godot_4.html",
    ]
    payload: Dict[str, Any] = {
        "topic": "godot_gdscript",
        "seeds": godot_seeds,
        "max_pages": 120,
        "max_depth": 2,
        "pages_per_crystal": 3,
        "extra_tags": ["godot", "gdscript", "game_dev"],
        "respect_robots": True,
    }
    if req.schedule:
        payload["interval_seconds"] = req.interval_days * 86400
        payload["start_immediately"] = True

    import httpx as _httpx
    try:
        async with _httpx.AsyncClient(timeout=10) as client:
            endpoint = "/learn/schedule" if req.schedule else "/learn"
            resp = await client.post(f"http://localhost:8000{endpoint}", json=payload)
        return {"status": "triggered", "scheduled": req.schedule, "response": resp.json()}
    except Exception as e:
        return {"status": "error", "detail": str(e)}


# ═══════════════════════════════════════════════════════════════════════════════
# Prosper v5.4 — New Godot Endpoints
# ═══════════════════════════════════════════════════════════════════════════════

from core.godot_command_dispatcher import (
    dispatch_command, register_response, GodotCommand, get_active_sessions
)
from core.tscn_parser import parse_tscn_string, scene_to_dict, scene_to_tree_text
from core.godot_test_driver import (
    run_test_plan, generate_test_plan_from_spec, TestPlan, TestResult
)
from core.godot_export_presets import generate_export_presets
from core.godot_shader_generator import (
    generate_shaders_for_genre, generate_shader_material_setup,
    get_shader_application_guide, generate_all_shaders
)
from core.godot_asset_library_exporter import generate_submission_package
from core.gdscript_linter import enforce_type_hints_batch


# ── POST /godot/command ───────────────────────────────────────────────────────

class GodotCommandRequest(BaseModel):
    session_id: str
    command: str
    params: dict = {}
    timeout_seconds: float = 15.0

@router.post("/command")
async def godot_command(req: GodotCommandRequest):
    """Dispatch a command to a connected Godot editor session."""
    cmd = GodotCommand(
        command_type=req.command,
        params=req.params,
        session_id=req.session_id,
        timeout_seconds=req.timeout_seconds,
    )
    result = await dispatch_command(req.session_id, cmd, _ws_sessions)
    return result.to_dict()

@router.get("/command/sessions")
async def godot_command_sessions():
    """List active Godot editor sessions."""
    return {"sessions": get_active_sessions(_ws_sessions)}


# ── POST /godot/parse-scene ───────────────────────────────────────────────────

class ParseSceneRequest(BaseModel):
    content: str
    file_path: str = "scene.tscn"

@router.post("/parse-scene")
async def godot_parse_scene(req: ParseSceneRequest):
    """Parse a .tscn file content into structured scene tree JSON."""
    scene = parse_tscn_string(req.content)
    return {
        "node_count":   scene.node_count,
        "script_count": scene.script_count,
        "tree":         scene_to_dict(scene),
        "tree_text":    scene_to_tree_text(scene),
    }


# ── GET /godot/previews/{build_id} ───────────────────────────────────────────

import os as _os
from fastapi.responses import FileResponse

@router.get("/previews/{build_id}")
async def godot_previews(build_id: str):
    """Return list of headless screenshot preview URLs for a build."""
    preview_dir = f"/tmp/prosper_previews/{build_id}"
    if not _os.path.isdir(preview_dir):
        raise HTTPException(404, f"No previews found for build '{build_id}'")
    files = [f for f in _os.listdir(preview_dir) if f.endswith(".png")]
    urls  = [f"/godot/preview-image/{build_id}/{f}" for f in sorted(files)]
    return {"build_id": build_id, "preview_urls": urls, "count": len(urls)}

@router.get("/preview-image/{build_id}/{filename}")
async def godot_preview_image(build_id: str, filename: str):
    """Serve a headless screenshot PNG."""
    path = f"/tmp/prosper_previews/{build_id}/{filename}"
    if not _os.path.isfile(path):
        raise HTTPException(404, "Preview image not found")
    return FileResponse(path, media_type="image/png")



def _deserialize_test_plan_steps(test_plan: dict) -> list:
    """
    Deserialize a test plan JSON into TestStep objects.
    A2: Implement custom Godot test plan deserialization.
    
    Expected format:
    {
        "steps": [
            {"name": "step1", "actions": [{"action_type": "click", "params": {"target": "button"}, "description": "Click start"}]},
            {"name": "step2", "actions": [{"action_type": "wait_frames", "params": {"frames": 60}, "description": "Wait"}]},
            ...
        ]
    }
    or directly a list of step dicts.
    """
    from core.godot_test_driver import TestStep, TestAction
    
    steps = []
    
    # Handle both direct list and wrapped in dict
    if isinstance(test_plan, list):
        step_list = test_plan
    elif isinstance(test_plan, dict):
        step_list = test_plan.get("steps", [])
    else:
        return []
    
    for i, step_data in enumerate(step_list):
        if isinstance(step_data, dict):
            # Parse actions
            raw_actions = step_data.get("actions", [])
            if isinstance(raw_actions, list):
                actions = []
                for action_data in raw_actions:
                    if isinstance(action_data, dict):
                        action = TestAction(
                            action_type=action_data.get("action_type", action_data.get("action", "unknown")),
                            params=action_data.get("params", {}),
                            wait_frames=action_data.get("wait_frames", action_data.get("duration", 10)),
                            description=action_data.get("description", f"Action {len(actions)+1}"),
                        )
                        actions.append(action)
                    elif isinstance(action_data, str):
                        # Simple string action
                        action = TestAction(
                            action_type=action_data,
                            description=f"Action {len(actions)+1}",
                        )
                        actions.append(action)
            else:
                actions = []
            
            step = TestStep(
                name=step_data.get("name", f"Step_{i+1}"),
                actions=actions,
                expected_state=step_data.get("expected_state", {}),
                timeout_seconds=step_data.get("timeout_seconds", step_data.get("timeout", 30.0)),
            )
            steps.append(step)
    
    return steps

# ── POST /godot/test/run ──────────────────────────────────────────────────────

class GodotTestRequest(BaseModel):
    session_id: str
    game_spec: Optional[dict] = None
    test_plan: Optional[dict] = None   # if None, auto-generate from game_spec

@router.post("/test/run")
async def godot_test_run(req: GodotTestRequest):
    """Run autonomous gameplay test via plugin WebSocket."""
    if req.session_id not in _ws_sessions:
        raise HTTPException(400, f"No active session '{req.session_id}'. Connect the Godot plugin first.")

    spec = req.game_spec or {}
    if req.test_plan:
        plan = TestPlan(
            game_title=spec.get("title", "Game"),
            steps=_deserialize_test_plan_steps(req.test_plan),  
        )
    else:
        plan = generate_test_plan_from_spec(spec)

    result = await run_test_plan(plan, req.session_id, _ws_sessions)
    return result.to_dict()


# ── POST /godot/export-presets/generate ──────────────────────────────────────

class ExportPresetsRequest(BaseModel):
    platforms: list = ["web", "windows", "macos", "linux", "android"]

@router.post("/export-presets/generate")
async def godot_export_presets(req: ExportPresetsRequest):
    """Generate export_presets.cfg for selected Godot platforms."""
    cfg = generate_export_presets(req.platforms)
    return {
        "platforms":          req.platforms,
        "export_presets_cfg": cfg,
        "filename":           "export_presets.cfg",
    }


# ── POST /godot/shaders/generate ─────────────────────────────────────────────

class ShaderGenRequest(BaseModel):
    genre: str = "adventure"
    all_shaders: bool = False

@router.post("/shaders/generate")
async def godot_shader_generate(req: ShaderGenRequest):
    """Generate .gdshader files appropriate for the given game genre."""
    if req.all_shaders:
        from core.godot_shader_generator import generate_all_shaders
        files = generate_all_shaders()
    else:
        files = generate_shaders_for_genre(req.genre)
    guide = get_shader_application_guide(req.genre)
    material_setups = {
        name.replace(".gdshader", ".tres"):
            generate_shader_material_setup(name.replace(".gdshader", ""))
        for name in files
    }
    return {
        "genre":          req.genre,
        "shaders":        files,
        "material_setups": material_setups,
        "application_guide": guide,
    }


# ── POST /godot/asset-library/package ────────────────────────────────────────

class AssetLibraryPackageRequest(BaseModel):
    version: str = "5.4"

@router.post("/asset-library/package")
async def godot_asset_library_package(req: AssetLibraryPackageRequest):
    """Generate Godot Asset Library submission package for the Prosper plugin."""
    files = generate_submission_package(req.version)
    return {
        "version": req.version,
        "files":   files,
        "next_steps": [
            "Review asset_library_description.md and submission_checklist.md",
            "Upload plugin icon (64x64 PNG) to addons/prosper/",
            "Submit at https://godotengine.org/asset-library/asset/submit",
        ],
    }


# ── POST /godot/enforce-types ─────────────────────────────────────────────────

class EnforceTypesRequest(BaseModel):
    files: Dict[str, str]   # {filepath: content}

@router.post("/enforce-types")
async def godot_enforce_types(req: EnforceTypesRequest):
    """Rewrite GDScript files to add inferred type hints (--enforce-types mode)."""
    results = enforce_type_hints_batch(req.files)
    return {
        "rewritten": {path: content for path, (content, _) in results.items()},
        "changes":   {path: changes for path, (_, changes) in results.items()},
        "total_changes": sum(len(c) for _, c in results.values()),
    }


# Wire command_result messages from plugin to dispatcher
# (The /godot/live WebSocket handler must call this when type=="command_result")
async def _handle_command_result_from_plugin(msg: dict):
    cmd_id = msg.get("cmd_id", "")
    if cmd_id:
        register_response(cmd_id, msg)
