"""
Motion Graphics / Remotion Route — /remotion
=============================================
Generate production-ready Remotion (React-based) motion graphic components.

Remotion is a library for creating videos programmatically using React.
This route generates complete TypeScript components with animations, timing,
text overlays, and scene composition — ready to run in a Remotion project.

Docs: https://www.remotion.dev/
"""
import json
from fastapi import APIRouter
from pydantic import BaseModel
from typing import Optional, List

from core.llm import llm_call

router = APIRouter()


class RemotionGenerateRequest(BaseModel):
    concept: str                            # what the motion graphic should show
    duration_seconds: Optional[float] = 15  # total video duration
    fps: Optional[int] = 30
    width: Optional[int] = 1920
    height: Optional[int] = 1080
    style: Optional[str] = "modern"        # modern | minimal | bold | cinematic | neon
    color_scheme: Optional[str] = None     # e.g. "dark blue and gold"
    text_content: Optional[List[str]] = [] # text lines to animate
    music_mood: Optional[str] = None       # energetic | calm | dramatic | upbeat
    format: Optional[str] = "landscape"   # landscape | portrait | square


class RemotionSceneRequest(BaseModel):
    scenes: List[dict]     # list of {text, duration, style} scene definitions
    fps: Optional[int] = 30
    global_style: Optional[str] = "modern"


class RemotionTemplateRequest(BaseModel):
    template_type: str     # intro | outro | lower-third | title-card | countdown | stats
    text_content: Optional[dict] = {}
    style: Optional[str] = "modern"
    duration_seconds: Optional[float] = 5


REMOTION_BOILERPLATE = """
// Install: npx create-video@latest
// Run: npx remotion studio
// Export: npx remotion render MyVideo out/video.mp4
//
// Required packages:
//   npm install remotion @remotion/player
//   npm install @remotion/cli  (for rendering)
"""


@router.post("/generate")
async def generate_motion_graphic(req: RemotionGenerateRequest):
    """
    Generate a complete Remotion TypeScript component for a motion graphic.
    Returns ready-to-use React/TypeScript code.
    """
    total_frames = int(req.duration_seconds * req.fps)
    format_info = {
        "landscape": f"{req.width}x{req.height}",
        "portrait": f"{req.height}x{req.width}",
        "square": f"1080x1080",
    }.get(req.format, f"{req.width}x{req.height}")

    text_hint = ""
    if req.text_content:
        text_hint = f"\nText to animate: {json.dumps(req.text_content)}"

    color_hint = f"\nColor scheme: {req.color_scheme}" if req.color_scheme else ""
    music_hint = f"\nMood/energy: {req.music_mood}" if req.music_mood else ""

    prompt = f"""You are an expert Remotion (React video library) developer who creates stunning motion graphics.

Concept: {req.concept}
Duration: {req.duration_seconds} seconds ({total_frames} frames at {req.fps}fps)
Format: {format_info} ({req.format})
Style: {req.style}{text_hint}{color_hint}{music_hint}

Generate a COMPLETE, production-ready Remotion TypeScript component that:
1. Uses interpolate() and spring() from remotion for smooth animations
2. Has proper timing across the full {total_frames} frames
3. Includes professional easing curves
4. Has multiple animated layers (background, text, shapes, transitions)
5. Uses the EXACT style requested — don't be generic
6. Includes inline CSS-in-JS styles (no external CSS files needed)

The code must:
- Import from 'remotion' only (AbsoluteFill, useCurrentFrame, useVideoConfig, interpolate, spring, Sequence, Audio, Img if needed)
- Export a default component named 'MyVideo'
- Include a RemotionRoot component with <Composition> config
- Be syntactically correct TypeScript/TSX
- Have comments explaining key animation sections

Also provide:
- setup_commands: array of terminal commands to set up and run
- project_structure: the files needed
- customization_guide: how to change colors, timing, text

Return as JSON with keys: component_code (string), setup_commands (array), project_structure (object), customization_guide (string), preview_description (string)"""

    raw = await llm_call(prompt, mode="code", json_mode=True, max_tokens=4096)
    try:
        result = json.loads(raw)
    except Exception:
        result = {"component_code": raw}

    component_code = result.get("component_code", "")

    return {
        "concept": req.concept,
        "config": {
            "duration_seconds": req.duration_seconds,
            "fps": req.fps,
            "total_frames": total_frames,
            "format": req.format,
            "dimensions": format_info,
            "style": req.style,
        },
        "component_code": component_code,
        "setup_commands": result.get("setup_commands", [
            "npx create-video@latest my-motion-graphic",
            "cd my-motion-graphic",
            "npm install",
            "# Paste the generated component into src/MyVideo.tsx",
            "npx remotion studio",
            "npx remotion render MyVideo out/video.mp4",
        ]),
        "project_structure": result.get("project_structure", {
            "src/MyVideo.tsx": "The generated component",
            "src/index.ts": "Entry point — register compositions",
            "package.json": "Dependencies",
        }),
        "customization_guide": result.get("customization_guide", ""),
        "preview_description": result.get("preview_description", ""),
        "boilerplate_note": REMOTION_BOILERPLATE.strip(),
    }


@router.post("/template")
async def generate_template(req: RemotionTemplateRequest):
    """
    Generate a specific type of motion graphic template:
    intro, outro, lower-third, title-card, countdown, stats.
    """
    text_hint = f"\nText/data: {json.dumps(req.text_content)}" if req.text_content else ""

    prompt = f"""You are a Remotion expert. Generate a {req.template_type} template.

Style: {req.style}
Duration: {req.duration_seconds} seconds{text_hint}

Template type definitions:
- intro: Opening animation for a video/brand
- outro: Closing animation with subscribe button
- lower-third: Name/title bar that slides in from below
- title-card: Full screen animated title
- countdown: Animated countdown timer
- stats: Animated statistics/numbers reveal

Generate clean, reusable Remotion TypeScript code for this {req.template_type} template.

The component should be highly customizable via props.

Return JSON with:
- component_code: complete TypeScript component
- props_interface: TypeScript interface for customization props
- usage_example: how to use this component in a composition
- description: what the animation does"""

    raw = await llm_call(prompt, mode="code", json_mode=True, max_tokens=3000)
    try:
        result = json.loads(raw)
    except Exception:
        result = {"component_code": raw}

    return {
        "template_type": req.template_type,
        "style": req.style,
        "duration_seconds": req.duration_seconds,
        "component_code": result.get("component_code", ""),
        "props_interface": result.get("props_interface", ""),
        "usage_example": result.get("usage_example", ""),
        "description": result.get("description", ""),
    }


@router.post("/scene-sequence")
async def generate_scene_sequence(req: RemotionSceneRequest):
    """
    Generate a multi-scene Remotion video from a list of scene definitions.
    Perfect for explainer videos, slide-style content, etc.
    """
    total_duration = sum(s.get("duration", 3) for s in req.scenes)
    total_frames = int(total_duration * req.fps)

    prompt = f"""You are a Remotion expert. Generate a multi-scene video composition.

Global style: {req.global_style}
Scenes:
{json.dumps(req.scenes, indent=2)}

Total duration: {total_duration}s ({total_frames} frames at {req.fps}fps)

Generate a complete Remotion component that:
1. Uses <Sequence> tags to time each scene correctly
2. Has smooth transitions between scenes (fade, slide, or zoom)
3. Animates text and elements within each scene
4. Is fully self-contained TypeScript/TSX

Return JSON with:
- component_code: complete component
- scene_timeline: array of {{scene, start_frame, end_frame, transition}}
- total_frames: number"""

    raw = await llm_call(prompt, mode="code", json_mode=True, max_tokens=4096)
    try:
        result = json.loads(raw)
    except Exception:
        result = {"component_code": raw, "total_frames": total_frames}

    return {
        "scenes_count": len(req.scenes),
        "total_duration": total_duration,
        "total_frames": result.get("total_frames", total_frames),
        "fps": req.fps,
        "component_code": result.get("component_code", ""),
        "scene_timeline": result.get("scene_timeline", []),
    }


@router.get("/templates")
async def list_templates():
    """List available motion graphic templates."""
    return {
        "templates": [
            {"type": "intro", "description": "Opening brand/channel animation", "recommended_duration": 5},
            {"type": "outro", "description": "Closing animation with subscribe button", "recommended_duration": 10},
            {"type": "lower-third", "description": "Name/title bar overlay", "recommended_duration": 4},
            {"type": "title-card", "description": "Full-screen animated title", "recommended_duration": 3},
            {"type": "countdown", "description": "Animated countdown timer", "recommended_duration": 5},
            {"type": "stats", "description": "Animated statistics reveal", "recommended_duration": 8},
        ],
        "styles": ["modern", "minimal", "bold", "cinematic", "neon", "corporate"],
        "formats": [
            {"id": "landscape", "dimensions": "1920x1080", "use": "YouTube, standard video"},
            {"id": "portrait", "dimensions": "1080x1920", "use": "TikTok, Reels, Shorts"},
            {"id": "square", "dimensions": "1080x1080", "use": "Instagram feed"},
        ],
        "setup": "npx create-video@latest my-project && cd my-project && npm install",
        "docs": "https://www.remotion.dev/docs",
    }
