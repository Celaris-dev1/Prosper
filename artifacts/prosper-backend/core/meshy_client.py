"""
core/meshy_client.py — Meshy AI 3D Model Client
================================================
Generates game-ready 3D models via Meshy AI's text-to-3D pipeline.
Used as a high-quality fallback when Sloyd.ai is unavailable or fails.

Meshy pipeline is two-stage:
  1. POST /v2/text-to-3d  → task_id (preview mesh, ~30s)
  2. POST /v2/text-to-3d/{id}/refine → refined mesh with textures (~60s)
  3. Poll GET /v2/text-to-3d/{id} until status=SUCCEEDED

Env vars required:
  MESHY_API_KEY — Meshy AI API key (get at meshy.ai)

API ref: https://docs.meshy.ai/api-text-to-3d
"""
from __future__ import annotations
import asyncio, os
from typing import Optional

MESHY_KEY    = os.getenv("MESHY_API_KEY", "")
MESHY_BASE   = "https://api.meshy.ai"
POLL_INTERVAL = 5.0   # seconds between status polls
MAX_WAIT_S    = 300   # give up after 5 minutes


async def generate_3d_model(
    prompt: str,
    negative_prompt: str = "low quality, blurry, deformed, ugly",
    art_style: str = "game-asset",
    output_format: str = "glb",
    refine: bool = False,
) -> Optional[bytes]:
    """
    Generate a 3D model from a text prompt.
    Returns raw GLB/FBX/OBJ bytes, or None on failure.

    Args:
        prompt:          E.g. "low poly treasure chest, wooden, metal clasps, game asset"
        negative_prompt: What to exclude from the model
        art_style:       "game-asset" | "realistic" | "voxel" | "sculpture"
        output_format:   "glb" | "fbx" | "obj" | "usdz"
        refine:          If True, run the refinement pass for higher quality (slower)
    """
    if not MESHY_KEY:
        return None
    try:
        import httpx
    except ImportError:
        return None

    headers = {
        "Authorization": f"Bearer {MESHY_KEY}",
        "Content-Type":  "application/json",
    }

    async with httpx.AsyncClient(timeout=30.0) as client:
        # Step 1: Create preview task
        r = await client.post(
            f"{MESHY_BASE}/v2/text-to-3d",
            headers=headers,
            json={
                "mode":            "preview",
                "prompt":          prompt,
                "negative_prompt": negative_prompt,
                "art_style":       art_style,
                "should_remesh":   True,
            },
        )
        if r.status_code not in (200, 201, 202):
            return None

        task_id = r.json().get("result", "")
        if not task_id:
            return None

        # Step 2: Poll until preview is done
        model_url = await _poll_task(client, headers, task_id, output_format)
        if not model_url:
            return None

        # Optional Step 3: Refine for better textures
        if refine:
            refine_r = await client.post(
                f"{MESHY_BASE}/v2/text-to-3d/{task_id}/refine",
                headers=headers,
                json={"texture_richness": "high"},
            )
            if refine_r.status_code in (200, 201, 202):
                refined_id = refine_r.json().get("result", task_id)
                refined_url = await _poll_task(client, headers, refined_id, output_format)
                if refined_url:
                    model_url = refined_url

        # Step 4: Download the model bytes
        async with httpx.AsyncClient(timeout=60.0) as dl:
            dl_r = await dl.get(model_url)
            if dl_r.status_code == 200:
                return dl_r.content

    return None


async def _poll_task(
    client,
    headers: dict,
    task_id: str,
    output_format: str,
    interval: float = POLL_INTERVAL,
    max_wait: float = MAX_WAIT_S,
) -> Optional[str]:
    """Poll a Meshy task until SUCCEEDED. Returns the model URL or None."""
    elapsed = 0.0
    while elapsed < max_wait:
        await asyncio.sleep(interval)
        elapsed += interval
        try:
            r = await client.get(
                f"{MESHY_BASE}/v2/text-to-3d/{task_id}",
                headers=headers,
            )
            if r.status_code != 200:
                continue
            data   = r.json()
            status = data.get("status", "")

            if status == "SUCCEEDED":
                urls = data.get("model_urls", {})
                return (urls.get(output_format)
                        or urls.get("glb")
                        or urls.get("fbx")
                        or urls.get("obj"))

            if status in ("FAILED", "EXPIRED"):
                return None

        except Exception:
            pass

    return None  # Timed out
