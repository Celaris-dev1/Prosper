"""
Commandment 11 — /render (RENDER)
3D model and video generation via agent automation, optional Blender polish.
"""
import asyncio
import json
import os
import shlex
import uuid

import httpx
from fastapi import APIRouter, Request, HTTPException
from pydantic import BaseModel
from typing import Optional

router = APIRouter()

WORKSPACE_DIR = os.getenv("PROSPER_WORKSPACE_DIR", "/workspace")
DOWNLOADS_DIR = os.getenv("PROSPER_DOWNLOADS_DIR", os.path.join(WORKSPACE_DIR, "downloads"))
SCRIPT_TMP_DIR = os.getenv("PROSPER_TMP_DIR", "/tmp")


def _ensure_dirs() -> None:
    """Create workspace dirs lazily; never fail at import time."""
    for d in (WORKSPACE_DIR, DOWNLOADS_DIR):
        try:
            os.makedirs(d, exist_ok=True)
        except OSError:
            # Read-only FS or permission denied — let the actual handler raise.
            pass


class RenderRequest(BaseModel):
    prompt: str
    is_organic: bool = True  # True = Luma Genie (Organic), False = Sloyd (Geometric)
    auto_polish: bool = True


class VideoRequest(BaseModel):
    prompt: str
    style: Optional[str] = "cinematic"
    duration_sec: Optional[int] = 5
    resolution: Optional[str] = "1080p"


def _agent_url() -> str:
    return os.getenv("AGENT_SERVICE_URL", "http://agent:3001")


def _agent_headers() -> dict:
    secret = os.getenv("PROSPER_SECRET_KEY", "")
    return {"X-Prosper-Secret": secret} if secret else {}


@router.post("/video", summary="Commandment 11: Render AI Video/Game Trailers")
async def render_video(req: VideoRequest, request: Request):
    """Automate video generation via Agent (Luma Dream Machine)."""
    task_id = str(uuid.uuid4())[:8]

    try:
        async with httpx.AsyncClient(timeout=300.0) as client:
            response = await client.post(
                f"{_agent_url()}/act",
                headers=_agent_headers(),
                json={
                    "action": "video_gen",
                    "prompt": req.prompt,
                    "style": req.style,
                    "duration": req.duration_sec,
                },
            )
        if response.status_code != 200:
            raise HTTPException(status_code=502, detail=f"Agent video_gen failed: {response.text[:200]}")

        video_path = response.json().get("file_path")
        return {
            "status": "VIDEO_COMPLETE",
            "task_id": task_id,
            "file_path": video_path,
            "prompt": req.prompt,
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"render_video failed: {e}")


@router.post("", summary="Commandment 11: Render 3D Assets (Luma/Sloyd/Blender)")
async def render(req: RenderRequest, request: Request):
    task_id = str(uuid.uuid4())[:8]

    try:
        if req.is_organic:
            async with httpx.AsyncClient(timeout=120.0) as client:
                response = await client.post(
                    f"{_agent_url()}/act",
                    headers=_agent_headers(),
                    json={"action": "luma_genie", "prompt": req.prompt},
                )
        else:
            sloyd_key = os.getenv("SLOYD_API_KEY")
            if not sloyd_key:
                raise HTTPException(status_code=400, detail="Sloyd API Key missing in .env")
            async with httpx.AsyncClient(timeout=120.0) as client:
                response = await client.post(
                    "https://api.sloyd.ai/v1/generate",
                    headers={"Authorization": f"Bearer {sloyd_key}"},
                    json={"prompt": req.prompt},
                )

        if response.status_code != 200:
            raise HTTPException(status_code=502, detail=f"External 3D generation failed: {response.text[:200]}")

        raw_model_path = response.json().get("file_path")
        if not raw_model_path:
            raise HTTPException(status_code=502, detail="External engine returned no file_path")

        polished_path = raw_model_path
        if req.auto_polish:
            polished_path = await polish_with_blender(raw_model_path, task_id)

        if os.getenv("WHATSAPP_ENABLED") == "true":
            try:
                async with httpx.AsyncClient(timeout=30.0) as client:
                    await client.post(
                        f"{_agent_url()}/act",
                        headers=_agent_headers(),
                        json={
                            "action": "whatsapp_send",
                            "message": f"3D Model Ready: {req.prompt}\nDownload: {polished_path}",
                        },
                    )
            except Exception as e:
                print(f"WhatsApp notify failed (non-fatal): {e}")

        return {
            "status": "RENDER_COMPLETE",
            "task_id": task_id,
            "engine": "Luma" if req.is_organic else "Sloyd",
            "file_path": polished_path,
            "prompt": req.prompt,
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


async def polish_with_blender(input_path: str, task_id: str) -> str:
    """Run a Blender script to decimate and optimize the model for Godot.
    Inputs are JSON-injected so a hostile prompt cannot break out of the string literal.
    """
    _ensure_dirs()
    output_path = os.path.join(DOWNLOADS_DIR, f"polished_{task_id}.glb")
    safe_input = json.dumps(input_path)
    safe_output = json.dumps(output_path)
    blender_script = f"""
import bpy

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath={safe_input})

for obj in bpy.context.scene.objects:
    if obj.type == 'MESH':
        obj.name += "-col"
        mod = obj.modifiers.new(name="Decimate", type='DECIMATE')
        mod.ratio = 0.5
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.modifier_apply(modifier="Decimate")

bpy.ops.export_scene.gltf(filepath={safe_output})
"""
    script_path = os.path.join(SCRIPT_TMP_DIR, f"polish_{task_id}.py")
    with open(script_path, "w") as f:
        f.write(blender_script)

    def _run() -> bool:
        import subprocess
        try:
            subprocess.run(
                ["blender", "--background", "--python", script_path],
                check=True,
                capture_output=True,
                timeout=180,
            )
            return True
        except Exception as e:
            print(f"Blender polish failed: {e}")
            return False

    ok = await asyncio.to_thread(_run)
    try:
        os.unlink(script_path)
    except Exception:
        pass
    return output_path if ok and os.path.exists(output_path) else input_path
