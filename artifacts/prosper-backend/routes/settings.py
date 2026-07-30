"""
/user/settings — Store and retrieve user preferences (GitHub credentials, video API keys, etc.)
"""
import os
from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel

router = APIRouter()

class GitHubSettings(BaseModel):
    github_user: str = ""
    github_token: str = ""

class VideoAPIKeys(BaseModel):
    pexels_key: str = ""
    pixabay_key: str = ""

@router.post("/video-keys", summary="Save video API keys (Pexels, Pixabay)")
async def save_video_keys(body: VideoAPIKeys, request: Request):
    """Persist Pexels and Pixabay API keys so B-Roll search uses the real APIs."""
    if body.pexels_key:
        os.environ["PEXELS_API_KEY"] = body.pexels_key
        try: request.app.state.working.set("user:pexels_key", body.pexels_key)
        except Exception: pass
    if body.pixabay_key:
        os.environ["PIXABAY_API_KEY"] = body.pixabay_key
        try: request.app.state.working.set("user:pixabay_key", body.pixabay_key)
        except Exception: pass
    return {"status": "saved", "pexels": bool(body.pexels_key), "pixabay": bool(body.pixabay_key)}

@router.get("/video-keys", summary="Check which video API keys are configured")
async def get_video_keys(request: Request):
    """Return whether each key is set (never return the actual value)."""
    pexels = bool(os.getenv("PEXELS_API_KEY"))
    pixabay = bool(os.getenv("PIXABAY_API_KEY"))
    if not pexels:
        try:
            stored = await request.app.state.working.get("user:pexels_key")
            if stored: os.environ["PEXELS_API_KEY"] = stored; pexels = True
        except Exception: pass
    if not pixabay:
        try:
            stored = await request.app.state.working.get("user:pixabay_key")
            if stored: os.environ["PIXABAY_API_KEY"] = stored; pixabay = True
        except Exception: pass
    return {"pexels_configured": pexels, "pixabay_configured": pixabay}

@router.post("/github", summary="Save GitHub credentials")
async def save_github_settings(body: GitHubSettings, request: Request):
    """Store GitHub username + token in the Space's persistent secrets."""
    try:
        request.app.state.working.set("user:github_user", body.github_user)
        request.app.state.working.set("user:github_token", body.github_token)
        return {"status": "saved"}
    except Exception as e:
        # Fallback to env vars if Redis is unavailable
        os.environ["GITHUB_USER"] = body.github_user
        os.environ["GITHUB_TOKEN"] = body.github_token
        return {"status": "saved", "note": "stored in environment (Redis unavailable)"}

@router.get("/github", summary="Get GitHub credentials")
async def get_github_settings(request: Request):
    """Retrieve stored GitHub credentials."""
    try:
        user = await request.app.state.working.get("user:github_user") or os.getenv("GITHUB_USER", "")
        token = await request.app.state.working.get("user:github_token") or os.getenv("GITHUB_TOKEN", "")
        return {"github_user": user, "github_token": token[:8] + "..." if token else ""}
    except Exception:
        return {"github_user": os.getenv("GITHUB_USER", ""), "github_token": ""}
