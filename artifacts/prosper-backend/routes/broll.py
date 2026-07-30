"""
B-Roll Route — /broll
=====================
Find copyright-free B-roll video clips that are HIGHLY relevant to a topic.

The system uses the LLM to generate specific, contextual search queries
(not just topic keywords), then searches Pexels/Pixabay for video clips.

Env vars:
  PEXELS_API_KEY   — free at pexels.com/api
  PIXABAY_API_KEY  — free at pixabay.com/api/docs
"""
import os
import asyncio
import httpx
from fastapi import APIRouter, Request, HTTPException
from pydantic import BaseModel
from typing import Optional, List

from core.llm import llm_call

router = APIRouter()

PEXELS_VIDEO_URL  = "https://api.pexels.com/videos/search"
PIXABAY_VIDEO_URL = "https://pixabay.com/api/videos/"
COVERR_URL        = "https://coverr.co/api/footage/keywords/"


class BRollSearchRequest(BaseModel):
    topic: str
    context: Optional[str] = None   # surrounding script text for better relevance
    duration_max: Optional[int] = 30  # seconds
    count: Optional[int] = 5
    orientation: Optional[str] = "landscape"  # landscape | portrait | square


class BRollSuggestRequest(BaseModel):
    script: str
    segments: Optional[int] = 5    # how many B-roll suggestions to generate


async def _generate_broll_query(topic: str, context: Optional[str]) -> str:
    """Use LLM to generate a highly specific, contextual B-roll search query."""
    ctx_hint = f"\n\nSurrounding script context:\n{context[:500]}" if context else ""
    prompt = f"""You are a professional video editor selecting B-roll footage.

Topic: {topic}{ctx_hint}

Generate ONE precise B-roll search query (3-6 words) that would find footage that is:
- VISUALLY specific and cinematic (not generic)
- Directly relevant to this exact topic (NOT just the general subject)
- Something that would look great on screen

Example: topic="Japanese soccer team" → query="soccer player running field close up"
Example: topic="startup funding" → query="business handshake office signing contract"
Example: topic="AI data processing" → query="server room data center blinking lights"

Reply with ONLY the search query, nothing else."""

    query = await llm_call(prompt, mode="default", max_tokens=30)
    return query.strip().strip('"').strip("'")


async def _search_pexels_videos(query: str, count: int, orientation: str) -> List[dict]:
    key = os.getenv("PEXELS_API_KEY", "")
    if not key:
        return []
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            resp = await client.get(
                PEXELS_VIDEO_URL,
                headers={"Authorization": key},
                params={"query": query, "per_page": min(count, 15), "orientation": orientation},
            )
            resp.raise_for_status()
            data = resp.json()
            results = []
            for v in data.get("videos", []):
                best_file = max(
                    (f for f in v.get("video_files", []) if f.get("quality") in ("hd", "sd")),
                    key=lambda f: f.get("width", 0),
                    default=None,
                )
                results.append({
                    "source": "pexels",
                    "id": str(v.get("id")),
                    "url": v.get("url"),
                    "preview_image": v.get("image"),
                    "download_url": best_file["link"] if best_file else None,
                    "duration": v.get("duration"),
                    "width": v.get("width"),
                    "height": v.get("height"),
                    "photographer": v.get("user", {}).get("name"),
                    "license": "Pexels License (free, no attribution required for most uses)",
                })
            return results
    except Exception as e:
        print(f"[broll] Pexels error: {e}")
        return []


async def _search_pixabay_videos(query: str, count: int) -> List[dict]:
    key = os.getenv("PIXABAY_API_KEY", "")
    if not key:
        return []
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            resp = await client.get(
                PIXABAY_VIDEO_URL,
                params={"key": key, "q": query, "per_page": min(count, 20), "video_type": "film"},
            )
            resp.raise_for_status()
            data = resp.json()
            results = []
            for v in data.get("hits", []):
                videos = v.get("videos", {})
                best = videos.get("large") or videos.get("medium") or videos.get("small", {})
                results.append({
                    "source": "pixabay",
                    "id": str(v.get("id")),
                    "url": v.get("pageURL"),
                    "preview_image": v.get("picture_id"),
                    "download_url": best.get("url"),
                    "duration": v.get("duration"),
                    "width": best.get("width"),
                    "height": best.get("height"),
                    "photographer": v.get("user"),
                    "license": "Pixabay License (free for commercial use, no attribution required)",
                })
            return results
    except Exception as e:
        print(f"[broll] Pixabay error: {e}")
        return []


async def _coverr_search(query: str, count: int) -> List[dict]:
    """Coverr.co — no API key required, always-free license."""
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            resp = await client.get(
                COVERR_URL,
                params={"keywords": query, "number": min(count, 10), "page": 1},
                headers={"Accept": "application/json"},
            )
            if resp.status_code != 200:
                return []
            data = resp.json()
            results = []
            for v in data.get("footage", []):
                results.append({
                    "source": "coverr",
                    "id": str(v.get("id", "")),
                    "url": f"https://coverr.co/{v.get('slug', '')}",
                    "preview_image": v.get("cover_url"),
                    "download_url": v.get("mp4_url") or v.get("url"),
                    "duration": v.get("duration"),
                    "width": None,
                    "height": None,
                    "photographer": "Coverr",
                    "license": "Coverr Free License (free for commercial use)",
                })
            return results
    except Exception as e:
        print(f"[broll] Coverr error: {e}")
        return []


@router.post("/search")
async def broll_search(req: BRollSearchRequest):
    """
    Search for copyright-free B-roll relevant to a topic.
    The AI generates a highly contextual search query — not just keyword matching.
    """
    ai_query = await _generate_broll_query(req.topic, req.context)

    pexels, pixabay, coverr = await asyncio.gather(
        _search_pexels_videos(ai_query, req.count, req.orientation),
        _search_pixabay_videos(ai_query, req.count),
        _coverr_search(ai_query, req.count),
    )

    all_results = pexels + pixabay + coverr
    filtered = [r for r in all_results if r.get("duration") is None
                or r["duration"] <= req.duration_max]

    no_keys = not os.getenv("PEXELS_API_KEY") and not os.getenv("PIXABAY_API_KEY")

    return {
        "topic": req.topic,
        "ai_search_query": ai_query,
        "results": filtered[:req.count],
        "total_found": len(filtered),
        "sources_searched": ["pexels", "pixabay", "coverr"],
        "setup_hint": (
            "Add PEXELS_API_KEY (free at pexels.com/api) and/or PIXABAY_API_KEY "
            "(free at pixabay.com/api/docs) in Settings for best results."
            if no_keys else None
        ),
    }


@router.post("/suggest")
async def broll_suggest(req: BRollSuggestRequest):
    """
    Given a full script, suggest B-roll clips for each key moment.
    Returns timestamped suggestions with AI-generated search queries.
    """
    prompt = f"""You are a professional video editor. Analyze this script and suggest B-roll footage.

SCRIPT:
{req.script[:3000]}

Generate exactly {req.segments} B-roll suggestions, one for each key visual moment.
For each suggestion, provide:
- timestamp_hint: approximate position in video (e.g., "0:05-0:10")
- scene_description: what the script is talking about
- broll_search_query: a specific 3-6 word query for a B-roll video search engine
- why_relevant: one sentence explaining why this B-roll fits

Respond as a JSON array like:
[
  {{
    "timestamp_hint": "0:00-0:08",
    "scene_description": "Intro talking about startup funding",
    "broll_search_query": "entrepreneur pitching investors boardroom",
    "why_relevant": "Shows the exact scenario being described"
  }}
]"""

    raw = await llm_call(prompt, mode="plan", json_mode=True, max_tokens=1500)
    try:
        import json
        suggestions = json.loads(raw)
        if not isinstance(suggestions, list):
            suggestions = suggestions.get("suggestions", [])
    except Exception:
        suggestions = []

    enriched = []
    for s in suggestions[:req.segments]:
        query = s.get("broll_search_query", "")
        pexels_results = await _search_pexels_videos(query, 2, "landscape")
        pixabay_results = await _search_pixabay_videos(query, 2) if not pexels_results else []
        coverr_results  = await _coverr_search(query, 2) if not pexels_results and not pixabay_results else []
        clips = (pexels_results + pixabay_results + coverr_results)[:2]
        enriched.append({**s, "clips_found": clips})

    return {
        "script_length": len(req.script),
        "suggestions": enriched,
        "total_suggestions": len(enriched),
    }


@router.get("/sources")
async def broll_sources():
    """List available B-roll sources and their API key status."""
    return {
        "sources": [
            {
                "name": "Pexels",
                "url": "https://pexels.com",
                "configured": bool(os.getenv("PEXELS_API_KEY")),
                "get_key": "https://www.pexels.com/api/",
                "license": "Free for commercial use",
                "quality": "⭐⭐⭐⭐⭐",
            },
            {
                "name": "Pixabay",
                "url": "https://pixabay.com",
                "configured": bool(os.getenv("PIXABAY_API_KEY")),
                "get_key": "https://pixabay.com/api/docs/",
                "license": "Free for commercial use",
                "quality": "⭐⭐⭐⭐",
            },
            {
                "name": "Coverr",
                "url": "https://coverr.co",
                "configured": True,
                "get_key": "No key required",
                "license": "Free for commercial use",
                "quality": "⭐⭐⭐",
            },
        ]
    }
