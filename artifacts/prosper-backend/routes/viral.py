"""
Viral Content Generation Route — /viral
========================================
Generate viral scripts, ideas, and thumbnail concepts.

Backed by the Private HF Space LLM with proven viral content frameworks.
"""
import json
from fastapi import APIRouter
from pydantic import BaseModel
from typing import Optional, List

from core.llm import llm_call

router = APIRouter()


class ViralScriptRequest(BaseModel):
    topic: str
    platform: Optional[str] = "youtube"   # youtube | tiktok | instagram | shorts
    duration_seconds: Optional[int] = 60
    style: Optional[str] = "educational"  # educational | entertainment | story | controversy
    target_audience: Optional[str] = None
    hook_type: Optional[str] = "curiosity"  # curiosity | shock | question | story | statement


class ViralIdeasRequest(BaseModel):
    niche: str
    platform: Optional[str] = "youtube"
    count: Optional[int] = 10
    style: Optional[str] = "mixed"  # educational | entertainment | controversy | mixed


class ThumbnailConceptRequest(BaseModel):
    title: str
    topic: str
    channel_style: Optional[str] = None
    emotion_target: Optional[str] = "curiosity"


class HookRequest(BaseModel):
    topic: str
    platform: Optional[str] = "youtube"
    hook_style: Optional[str] = "all"
    count: Optional[int] = 5


@router.post("/script")
async def generate_viral_script(req: ViralScriptRequest):
    """
    Generate a complete, platform-optimized viral script with hook,
    retention loop, CTA, and B-roll cues built in.
    """
    words_per_second = 2.5
    target_words = int(req.duration_seconds * words_per_second)
    audience_hint = f"\nTarget audience: {req.target_audience}" if req.target_audience else ""

    prompt = f"""You are a top YouTube/TikTok scriptwriter who creates viral content.

Topic: {req.topic}
Platform: {req.platform}
Duration: ~{req.duration_seconds} seconds (~{target_words} words)
Style: {req.style}
Hook type: {req.hook_type}{audience_hint}

Write a complete viral script with the following structure:

## HOOK (first 3-5 seconds — CRITICAL)
[The first line that makes viewers STOP scrolling. Use the {req.hook_type} technique.]

## OPEN LOOP (seconds 5-15)
[Create an open loop / curiosity gap that keeps them watching. Promise value.]

## BODY (main content)
[The core content, broken into digestible beats. Add [B-ROLL: description] cues for editors.]

## RETENTION LOOP
[A mid-video re-engagement moment to prevent drop-off]

## PAYOFF
[Deliver on the promise from the hook — this is the viewer's reward for watching]

## CTA (Call to Action)
[Platform-appropriate CTA — subscribe, follow, comment, like]

Important:
- Every sentence must earn its place — cut anything that doesn't build tension or value
- Write in natural spoken language, not written language
- Add [B-ROLL: specific description] tags throughout for editors
- Add [PAUSE] where the speaker should pause for effect
- Add [TEXT ON SCREEN: text] for important points

Return the script as structured JSON with keys:
- hook, open_loop, body (array of beats), retention_loop, payoff, cta
- word_count, estimated_duration_seconds
- broll_cues (array of {{timestamp_hint, broll_description}})
- key_phrases (top 5 most impactful lines)"""

    raw = await llm_call(prompt, mode="plan", json_mode=True, max_tokens=3000)
    try:
        script = json.loads(raw)
    except Exception:
        script = {"full_script": raw}

    return {
        "topic": req.topic,
        "platform": req.platform,
        "duration_target": req.duration_seconds,
        "script": script,
    }


@router.post("/ideas")
async def generate_viral_ideas(req: ViralIdeasRequest):
    """
    Generate a batch of viral content ideas for a niche.
    Each idea includes title, hook, thumbnail concept, and virality score.
    """
    prompt = f"""You are a viral content strategist who has studied thousands of viral videos.

Niche: {req.niche}
Platform: {req.platform}
Style preference: {req.style}

Generate {req.count} viral content ideas. For each idea, provide:
- title: a compelling, click-worthy title
- hook: the first line of the video
- angle: the unique angle that makes this stand out
- thumbnail_concept: brief description of an eye-catching thumbnail
- virality_score: 1-10 prediction
- why_viral: specific reason this would spread
- content_type: talking head | b-roll heavy | screen recording | animation | challenge
- estimated_views_range: conservative estimate (e.g., "50K-500K")
- competition_level: low | medium | high

Sort by virality_score (highest first).

Return as JSON with key "ideas" containing the array."""

    raw = await llm_call(prompt, mode="plan", json_mode=True, max_tokens=3000)
    try:
        data = json.loads(raw)
        ideas = data.get("ideas", data) if isinstance(data, dict) else data
        if not isinstance(ideas, list):
            ideas = []
    except Exception:
        ideas = []

    return {
        "niche": req.niche,
        "platform": req.platform,
        "ideas": ideas[:req.count],
        "total_generated": len(ideas),
    }


@router.post("/hooks")
async def generate_viral_hooks(req: HookRequest):
    """Generate viral hook variations for the first 3-5 seconds of a video."""
    prompt = f"""You are a master of video hooks — the first 3-5 seconds that determine if someone watches or scrolls.

Topic: {req.topic}
Platform: {req.platform}

Generate {req.count} different viral hook variations using these styles:
1. QUESTION HOOK — ask something they desperately want answered
2. SHOCK/STATEMENT — say something controversial or surprising
3. STORY — start mid-story in a dramatic moment
4. BOLD CLAIM — make a specific, provocative claim
5. PROBLEM AGITATION — immediately name their pain point

For each hook:
- text: the actual spoken words (max 2-3 sentences)
- style: which hook style
- visual_suggestion: what should be shown on screen
- why_it_works: the psychological trigger being used
- platform_fit: how well this works for {req.platform} (1-10)

Return JSON array of hooks, sorted by platform_fit descending."""

    raw = await llm_call(prompt, mode="plan", json_mode=True, max_tokens=2000)
    try:
        hooks = json.loads(raw)
        if not isinstance(hooks, list):
            hooks = hooks.get("hooks", [])
    except Exception:
        hooks = [{"text": raw}]

    return {
        "topic": req.topic,
        "platform": req.platform,
        "hooks": hooks[:req.count],
    }


@router.post("/thumbnail")
async def generate_thumbnail_brief(req: ThumbnailConceptRequest):
    """
    Generate a production-ready thumbnail design brief with exact specifications.
    """
    style_hint = f"\nChannel style: {req.channel_style}" if req.channel_style else ""

    prompt = f"""You are an expert YouTube thumbnail designer who has analyzed millions of high-CTR thumbnails.

Title: {req.title}
Topic: {req.topic}
Target emotion: {req.emotion_target}{style_hint}

Create a DETAILED thumbnail design brief that a designer can execute immediately.

Include:
- concept: overall concept name
- background: exact background description (color, image, pattern)
- main_subject: who/what is the focal point and how they look
- text_overlay: exact text to overlay, font style, color, placement
- color_palette: hex codes for 3 main colors and why
- composition: rule-of-thirds breakdown, eye flow direction
- emotion_achieved: the exact emotion the viewer feels on seeing it
- contrast_strategy: how this stands out in YouTube search results
- face_expression: if applicable, exact expression and direction
- props_or_elements: any specific props, arrows, circles to add
- dont_include: what to explicitly avoid in this thumbnail
- estimated_ctr_tier: (low/medium/high/viral)
- a/b_variant: a simpler alternative version description

Return as detailed JSON."""

    raw = await llm_call(prompt, mode="plan", json_mode=True, max_tokens=2000)
    try:
        brief = json.loads(raw)
    except Exception:
        brief = {"design_brief": raw}

    return {
        "title": req.title,
        "topic": req.topic,
        "emotion_target": req.emotion_target,
        "thumbnail_brief": brief,
    }


@router.post("/analyze-script")
async def analyze_script_virality(body: dict):
    """Analyze an existing script and score its viral potential with improvement suggestions."""
    script = body.get("script", "")
    platform = body.get("platform", "youtube")
    if not script:
        return {"error": "script is required"}

    prompt = f"""You are a viral content expert. Analyze this {platform} script for viral potential.

SCRIPT:
{script[:3000]}

Score and analyze:
1. HOOK STRENGTH (1-10) — does the first line make you stop scrolling?
2. RETENTION SCORE (1-10) — does it keep you engaged throughout?
3. VALUE DELIVERY (1-10) — does it deliver on its promise?
4. CTA EFFECTIVENESS (1-10) — is the call-to-action compelling?
5. OVERALL VIRAL SCORE (1-10)

Then provide:
- top_3_strengths: what's working
- top_3_weaknesses: what's killing virality
- improved_hook: rewrite just the hook to be more viral
- retention_fixes: specific fixes for any drop-off points
- predicted_view_tier: (0-10K / 10K-100K / 100K-1M / 1M+)

Return as JSON."""

    raw = await llm_call(prompt, mode="research", json_mode=True, max_tokens=2000)
    try:
        analysis = json.loads(raw)
    except Exception:
        analysis = {"raw": raw}

    return {
        "platform": platform,
        "script_length": len(script),
        "analysis": analysis,
    }
