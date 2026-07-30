"""
YouTube Analysis Route — /youtube
=================================
Analyze YouTube videos for viral patterns, outliers, thumbnails, and titles.
Uses yt-dlp for metadata extraction + LLM for pattern analysis.
"""
import os
import json
import asyncio
import subprocess
import sys
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional, List

from core.llm import llm_call

router = APIRouter()


def _run_ytdlp(args: list, timeout: int = 30) -> dict:
    """Run yt-dlp and return parsed JSON output."""
    cmd = [sys.executable, "-m", "yt_dlp", "--no-warnings"] + args
    try:
        result = subprocess.run(
            cmd, capture_output=True, text=True, timeout=timeout
        )
        if result.returncode != 0:
            raise RuntimeError(result.stderr[:500])
        return json.loads(result.stdout)
    except subprocess.TimeoutExpired:
        raise HTTPException(status_code=504, detail="yt-dlp timed out")
    except json.JSONDecodeError as e:
        raise HTTPException(status_code=500, detail=f"yt-dlp output parse error: {e}")


class VideoAnalyzeRequest(BaseModel):
    url: str
    include_transcript: Optional[bool] = False


class OutlierSearchRequest(BaseModel):
    niche: str
    min_views: Optional[int] = 100_000
    max_results: Optional[int] = 10


class ViralTitleRequest(BaseModel):
    topic: str
    reference_titles: Optional[List[str]] = []
    count: Optional[int] = 10


class ViralThumbnailRequest(BaseModel):
    topic: str
    style: Optional[str] = "youtube"   # youtube | shorts | thumbnail
    count: Optional[int] = 5


@router.post("/analyze")
async def analyze_video(req: VideoAnalyzeRequest):
    """
    Deep-analyze a YouTube video: metadata, viral score, outlier detection,
    thumbnail analysis, title breakdown, and improvement suggestions.
    """
    try:
        info = _run_ytdlp([
            "--dump-json",
            "--no-playlist",
            "--skip-download",
            req.url
        ], timeout=30)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Could not fetch video info: {e}")

    title       = info.get("title", "")
    views       = info.get("view_count", 0)
    likes       = info.get("like_count", 0)
    comments    = info.get("comment_count", 0)
    duration    = info.get("duration", 0)
    upload_date = info.get("upload_date", "")
    channel     = info.get("uploader", "")
    description = (info.get("description") or "")[:1000]
    tags        = info.get("tags", [])[:20]
    thumbnail   = info.get("thumbnail", "")

    engagement_rate = round((likes + comments) / max(views, 1) * 100, 3)
    like_ratio      = round(likes / max(views, 1) * 100, 3)

    analysis_prompt = f"""You are a YouTube viral content expert. Analyze this video:

Title: {title}
Channel: {channel}
Views: {views:,}
Likes: {likes:,}
Comments: {comments:,}
Duration: {duration}s
Engagement Rate: {engagement_rate}%
Like Ratio: {like_ratio}%
Tags: {', '.join(tags[:10])}
Description excerpt: {description[:300]}

Provide a deep analysis covering:
1. VIRAL SCORE (0-100) — how viral is this video
2. TITLE ANALYSIS — what makes the title work (or not), power words, curiosity gap, etc.
3. THUMBNAIL STRATEGY — what the thumbnail likely shows and why it works
4. HOOK FORMULA — what hook technique was likely used in the first 30 seconds
5. WHY IT PERFORMED WELL (or not) — 3 specific reasons
6. OUTLIER STATUS — is this video significantly outperforming the channel average?
7. REPLICATION STRATEGY — 3 concrete ways to replicate this video's success

Be specific, data-driven, and actionable. Format as structured JSON."""

    ai_analysis = await llm_call(analysis_prompt, mode="research", json_mode=True, max_tokens=2000)
    try:
        parsed_analysis = json.loads(ai_analysis)
    except Exception:
        parsed_analysis = {"raw_analysis": ai_analysis}

    return {
        "video": {
            "url": req.url,
            "title": title,
            "channel": channel,
            "views": views,
            "likes": likes,
            "comments": comments,
            "duration_seconds": duration,
            "upload_date": upload_date,
            "thumbnail_url": thumbnail,
            "tags": tags,
        },
        "metrics": {
            "engagement_rate_pct": engagement_rate,
            "like_ratio_pct": like_ratio,
            "views_per_day": round(views / max(1, _days_since(upload_date)), 0),
        },
        "ai_analysis": parsed_analysis,
    }


@router.post("/outliers")
async def find_outliers(req: OutlierSearchRequest):
    """
    Search YouTube for outlier videos in a niche — videos dramatically
    outperforming what their channel would normally get.
    """
    try:
        search_info = _run_ytdlp([
            f"ytsearch{req.max_results}:{req.niche} viral",
            "--dump-json",
            "--flat-playlist",
            "--skip-download",
        ], timeout=30)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Search failed: {e}")

    entries = search_info if isinstance(search_info, list) else [search_info]

    outlier_prompt = f"""You are a YouTube growth expert analyzing videos in the "{req.niche}" niche.

Videos found:
{json.dumps([{"title": e.get("title"), "views": e.get("view_count"), "channel": e.get("uploader"), "url": e.get("url") or e.get("webpage_url")} for e in entries[:10]], indent=2)}

Identify the OUTLIERS — videos dramatically outperforming expectations for their channel size.
For each outlier, explain:
- Why it's an outlier
- What made it go viral
- The thumbnail/title strategy
- How to replicate it

Return JSON with keys: outliers (array), patterns (array of common patterns), niche_insights (string)"""

    analysis = await llm_call(outlier_prompt, mode="research", json_mode=True, max_tokens=2000)
    try:
        parsed = json.loads(analysis)
    except Exception:
        parsed = {"raw": analysis}

    return {
        "niche": req.niche,
        "videos_analyzed": len(entries),
        "analysis": parsed,
        "raw_videos": [
            {
                "title": e.get("title"),
                "views": e.get("view_count"),
                "channel": e.get("uploader"),
                "url": e.get("url") or e.get("webpage_url"),
                "thumbnail": e.get("thumbnail"),
            }
            for e in entries[:req.max_results]
        ],
    }


@router.post("/viral-titles")
async def generate_viral_titles(req: ViralTitleRequest):
    """Generate viral YouTube title variations based on a topic and optionally reference titles."""
    refs = "\n".join(f"- {t}" for t in req.reference_titles[:10]) if req.reference_titles else "None provided"

    prompt = f"""You are a YouTube title optimization expert with deep knowledge of what makes titles go viral.

Topic: {req.topic}
Reference viral titles for inspiration:
{refs}

Generate {req.count} different viral title variations using these proven frameworks:
1. Curiosity Gap ("Why X is secretly...")
2. Negative/Fear ("Stop doing X — here's why")
3. Number/Listicle ("7 things about X you...")
4. Story/Journey ("How I X in Y days")
5. Challenge/Impossible ("X is harder than you think")
6. Controversy ("The truth about X")
7. FOMO ("X before it's too late")
8. Authority ("X as taught by millionaires")
9. Relatable Problem ("If you struggle with X...")
10. Shock/Surprise ("X changed everything I knew about Y")

For each title, include:
- title: the actual title
- framework: which framework was used
- power_words: list of power words used
- ctr_prediction: estimated CTR tier (low/medium/high/viral)
- why_it_works: one sentence

Return as JSON array."""

    raw = await llm_call(prompt, mode="plan", json_mode=True, max_tokens=2000)
    try:
        titles = json.loads(raw)
        if not isinstance(titles, list):
            titles = titles.get("titles", [])
    except Exception:
        titles = [{"title": raw}]

    return {
        "topic": req.topic,
        "titles": titles[:req.count],
        "total_generated": len(titles),
    }


@router.post("/viral-thumbnails")
async def generate_thumbnail_concepts(req: ViralThumbnailRequest):
    """Generate viral thumbnail concept descriptions for a topic."""
    prompt = f"""You are a world-class YouTube thumbnail designer.

Topic: {req.topic}
Style: {req.style}

Generate {req.count} distinct thumbnail concepts. Each must be:
- HIGHLY clickable and stop-scroll-worthy
- Specific to this exact topic (not generic)
- Follow proven viral thumbnail patterns

For each concept, describe:
- concept_name: short name for this concept
- layout: visual layout description (text placement, background, subject)
- main_text: the text overlay (max 5 words, CAPS if impactful)
- color_scheme: 2-3 colors and why
- emotional_hook: what emotion triggers the click (curiosity/shock/envy/fear/etc.)
- face_expression: if a face is shown, what expression (or "no face")
- estimated_ctr: (low/medium/high/viral)
- why_it_works: one specific reason this thumbnail would perform

Return JSON array of concepts."""

    raw = await llm_call(prompt, mode="plan", json_mode=True, max_tokens=2000)
    try:
        concepts = json.loads(raw)
        if not isinstance(concepts, list):
            concepts = concepts.get("concepts", [])
    except Exception:
        concepts = [{"raw": raw}]

    return {
        "topic": req.topic,
        "style": req.style,
        "thumbnail_concepts": concepts[:req.count],
    }


def _days_since(upload_date: str) -> int:
    """Calculate days since upload from YYYYMMDD format."""
    from datetime import datetime, timezone
    try:
        d = datetime.strptime(upload_date, "%Y%m%d").replace(tzinfo=timezone.utc)
        return max(1, (datetime.now(timezone.utc) - d).days)
    except Exception:
        return 30
