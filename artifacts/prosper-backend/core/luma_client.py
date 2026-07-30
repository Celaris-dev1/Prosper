"""
Luma AI REST API Client — Prosper 3.25
========================================
Replaces the Puppeteer browser automation used in v3.2 for Luma video and 3D
generation. Uses the official Luma Dream Machine REST API directly.

Endpoints:
  Video  : POST https://api.lumalabs.ai/dream-machine/v1/generations
  3D     : POST https://api.lumalabs.ai/dream-machine/v1/generations/3d  (Genie v2)

Environment vars:
  LUMA_API_KEY   — required for API calls
  LUMA_VIDEO_MODEL — default "dream-machine" (also: "ray-2", "ray-flash-2")
  LUMA_3D_MODEL    — default "point-e"

Fallback:
  If LUMA_API_KEY is not set, raises LumaConfigError so callers can
  gracefully fall back to Puppeteer / prompt-file mode.

Usage:
    from core.luma_client import LumaClient
    client = LumaClient()

    # Video generation
    result = await client.generate_video(
        prompt="A futuristic city at night with flying cars",
        duration_seconds=5,
        style="cinematic",
    )
    # result: {"generation_id": "...", "video_url": "...", "status": "completed"}

    # 3D generation
    result = await client.generate_3d(
        prompt="A low poly fantasy castle",
        style="low poly",
    )
    # result: {"generation_id": "...", "model_url": "...", "status": "completed"}
"""
from __future__ import annotations

import asyncio
import os
from typing import Any

try:
    import httpx
    _HTTPX = True
except ImportError:
    _HTTPX = False

LUMA_API_KEY     = os.getenv("LUMA_API_KEY", "")
LUMA_VIDEO_MODEL = os.getenv("LUMA_VIDEO_MODEL", "ray-2")
LUMA_3D_MODEL    = os.getenv("LUMA_3D_MODEL", "point-e")

LUMA_BASE_URL    = "https://api.lumalabs.ai/dream-machine/v1"
LUMA_3D_URL      = "https://api.lumalabs.ai/dream-machine/v1/generations/3d"

POLL_INTERVAL_S  = 3.0
POLL_TIMEOUT_S   = 300.0   # 5 minutes max


class LumaConfigError(Exception):
    """Raised when LUMA_API_KEY is not configured."""


class LumaGenerationError(Exception):
    """Raised when a Luma generation fails."""


class LumaTimeoutError(Exception):
    """Raised when polling times out."""


class LumaClient:
    def __init__(self):
        if not LUMA_API_KEY:
            raise LumaConfigError("LUMA_API_KEY not set — Luma API unavailable.")
        if not _HTTPX:
            raise LumaConfigError("httpx not installed — pip install httpx")

        self._headers = {
            "Authorization": f"Bearer {LUMA_API_KEY}",
            "Content-Type":  "application/json",
            "Accept":        "application/json",
        }

    async def generate_video(
        self,
        prompt: str,
        duration_seconds: int = 5,
        style: str = "",
        aspect_ratio: str = "16:9",
        loop: bool = False,
        model: str = "",
        on_progress: Any = None,
    ) -> dict:
        """
        Generate a video via Luma Dream Machine API.

        Args:
            prompt:           Text prompt for the video
            duration_seconds: 5 or 10 (Dream Machine)
            style:            Style hint — embedded into the prompt text
            aspect_ratio:     "16:9" | "9:16" | "1:1" | "4:3"
            loop:             Whether the video should loop seamlessly
            model:            Override LUMA_VIDEO_MODEL
            on_progress:      Optional async callable(event_type, data) for SSE-style progress

        Returns:
            dict with keys: generation_id, video_url, thumbnail_url, status, prompt
        """
        effective_model  = model or LUMA_VIDEO_MODEL
        effective_prompt = f"{prompt}, {style} style" if style else prompt

        payload: dict = {
            "prompt":       effective_prompt,
            "model":        effective_model,
            "aspect_ratio": aspect_ratio,
            "loop":         loop,
        }
        if duration_seconds in (5, 10):
            payload["duration"] = duration_seconds

        async with httpx.AsyncClient(timeout=30.0) as client:
            r = await client.post(
                f"{LUMA_BASE_URL}/generations",
                headers=self._headers,
                json=payload,
            )
            r.raise_for_status()
            data = r.json()

        generation_id = data.get("id") or data.get("generation_id")
        if not generation_id:
            raise LumaGenerationError(f"No generation_id in response: {data}")

        if on_progress:
            await _call_progress(on_progress, "generation_started", {
                "generation_id": generation_id,
                "model":         effective_model,
            })

        # Poll until complete
        return await self._poll_video(generation_id, on_progress=on_progress)

    async def generate_3d(
        self,
        prompt: str,
        style: str = "",
        on_progress: Any = None,
    ) -> dict:
        """
        Generate a 3D model via Luma Genie (Dream Machine 3D endpoint).

        Returns:
            dict with keys: generation_id, model_url, status, prompt
        """
        effective_prompt = f"{prompt}, {style}" if style else prompt

        async with httpx.AsyncClient(timeout=30.0) as client:
            r = await client.post(
                LUMA_3D_URL,
                headers=self._headers,
                json={
                    "prompt": effective_prompt,
                    "model":  LUMA_3D_MODEL,
                },
            )
            r.raise_for_status()
            data = r.json()

        generation_id = data.get("id") or data.get("generation_id")
        if not generation_id:
            raise LumaGenerationError(f"No generation_id in 3D response: {data}")

        if on_progress:
            await _call_progress(on_progress, "generation_started", {
                "generation_id": generation_id,
                "type":          "3d",
            })

        return await self._poll_3d(generation_id, on_progress=on_progress)

    async def _poll_video(
        self,
        generation_id: str,
        on_progress: Any = None,
    ) -> dict:
        elapsed = 0.0
        async with httpx.AsyncClient(timeout=30.0) as client:
            while elapsed < POLL_TIMEOUT_S:
                await asyncio.sleep(POLL_INTERVAL_S)
                elapsed += POLL_INTERVAL_S

                r = await client.get(
                    f"{LUMA_BASE_URL}/generations/{generation_id}",
                    headers=self._headers,
                )
                r.raise_for_status()
                data = r.json()

                state = (data.get("state") or data.get("status") or "").lower()

                if on_progress:
                    await _call_progress(on_progress, "progress", {
                        "generation_id": generation_id,
                        "state":         state,
                        "elapsed_s":     int(elapsed),
                    })

                if state == "completed":
                    assets     = data.get("assets") or {}
                    video_url  = assets.get("video") or data.get("video_url", "")
                    thumb_url  = assets.get("image") or data.get("thumbnail_url", "")
                    return {
                        "generation_id": generation_id,
                        "video_url":     video_url,
                        "thumbnail_url": thumb_url,
                        "status":        "completed",
                        "prompt":        data.get("prompt", ""),
                        "model":         data.get("model", LUMA_VIDEO_MODEL),
                    }
                elif state == "failed":
                    failure = data.get("failure_reason") or data.get("error") or "unknown"
                    raise LumaGenerationError(f"Luma video generation failed: {failure}")

        raise LumaTimeoutError(
            f"Luma video {generation_id} timed out after {POLL_TIMEOUT_S}s"
        )

    async def _poll_3d(
        self,
        generation_id: str,
        on_progress: Any = None,
    ) -> dict:
        elapsed = 0.0
        async with httpx.AsyncClient(timeout=30.0) as client:
            while elapsed < POLL_TIMEOUT_S:
                await asyncio.sleep(POLL_INTERVAL_S)
                elapsed += POLL_INTERVAL_S

                r = await client.get(
                    f"{LUMA_BASE_URL}/generations/{generation_id}",
                    headers=self._headers,
                )
                r.raise_for_status()
                data = r.json()

                state = (data.get("state") or data.get("status") or "").lower()

                if on_progress:
                    await _call_progress(on_progress, "progress", {
                        "generation_id": generation_id,
                        "state":         state,
                        "elapsed_s":     int(elapsed),
                        "type":          "3d",
                    })

                if state == "completed":
                    assets    = data.get("assets") or {}
                    model_url = (
                        assets.get("model_3d")
                        or assets.get("glb")
                        or data.get("model_url", "")
                    )
                    return {
                        "generation_id": generation_id,
                        "model_url":     model_url,
                        "status":        "completed",
                        "prompt":        data.get("prompt", ""),
                    }
                elif state == "failed":
                    failure = data.get("failure_reason") or data.get("error") or "unknown"
                    raise LumaGenerationError(f"Luma 3D generation failed: {failure}")

        raise LumaTimeoutError(
            f"Luma 3D {generation_id} timed out after {POLL_TIMEOUT_S}s"
        )


async def _call_progress(fn: Any, event: str, data: dict) -> None:
    try:
        if asyncio.iscoroutinefunction(fn):
            await fn(event, data)
        else:
            fn(event, data)
    except Exception:
        pass
