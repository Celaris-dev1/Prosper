"""
routes/setup_wizard_web.py: the first-run setup page.

  GET  /setup                         the page (blue, same look as the main UI)
  GET  /setup/api/state               licence status, which providers already have a key (masked), whether Prosper is ready
  GET  /setup/api/checks              read-only system checks for the welcome step
  GET  /setup/api/providers           the provider catalogue
  POST /setup/api/provider/test       ask the provider a one-word question with the pasted key
  POST /setup/api/provider/save       write the key (and optional address/model) to .env and apply it without a restart
  POST /setup/api/install/start       run the one-shot install job; GET /setup/api/install/status polls it
  POST /setup/save                    the old wizard's endpoint, kept so nothing that calls it breaks (now merges instead of overwriting)

The licence PIN goes to the existing POST /activation/activate: the licence gate already lets /setup and /activation through before a
licence exists. Keys are never returned by any endpoint, only a masked tail.
"""
from __future__ import annotations

import logging
import os
from pathlib import Path
from typing import Dict, Optional

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse, JSONResponse
from pydantic import BaseModel

from core import release, setup_env, setup_job, setup_providers

log = logging.getLogger("prosper.setup")
router = APIRouter()
_PAGE = Path(__file__).with_name("setup_page.html")


@router.get("", response_class=HTMLResponse, summary="First-run setup page")
async def setup_wizard_ui():
    return HTMLResponse(_PAGE.read_text(encoding="utf-8"), headers={"Cache-Control": "no-store"})


def _licence() -> Dict[str, object]:
    if release.license_bypass_active():
        return {"active": True, "bypass": True, "tier": "developer", "customer": "", "expires": "", "error": ""}
    try:
        from core.license_verifier import check_license
        info = check_license()
        return {"active": True, "bypass": False, "tier": info.tier, "customer": info.customer, "expires": info.expires, "error": ""}
    except Exception as e:
        return {"active": False, "bypass": False, "tier": "", "customer": "", "expires": "", "error": str(e)}


def _providers_state() -> list:
    env = setup_env.read_env()
    out = []
    for p in setup_providers.PROVIDERS:
        key = os.environ.get(p["key"]) or env.get(p["key"]) or ""
        out.append({"id": p["id"], "configured": bool(key.strip()), "masked": setup_providers.mask(key.split(",")[0]) if key else ""})
    return out


def ready_info() -> Dict[str, object]:
    lic = _licence()
    configured = [p["id"] for p in _providers_state() if p["configured"]]
    if not lic["active"]:
        return {"ok": False, "detail": "Prosper is not activated yet"}
    if not configured:
        return {"ok": False, "detail": "No AI provider key has been saved yet"}
    return {"ok": True, "detail": "Activated, and " + ", ".join(configured) + " is set up"}


@router.get("/api/state")
async def state():
    return {"licence": _licence(), "providers": _providers_state(), "ready": ready_info(), "release": release.is_release(), "version": os.getenv("PROSPER_VERSION", "0.1.0")}


@router.get("/api/local-secret")
async def local_secret(request: Request):
    """Hand the browser UI on this same machine the secret it needs for the API, creating one the first time.

    Only the machine itself may ask (the auth middleware lets /setup through on loopback only), and only a page this server served: CORS here
    is open, so another website must not be able to read the secret. A request from another origin, or a cross-site fetch, is refused."""
    origin = request.headers.get("origin")
    if origin and origin.split("://", 1)[-1] != request.headers.get("host", ""):
        return JSONResponse({"detail": "Not allowed from another origin."}, status_code=403)
    if request.headers.get("sec-fetch-site", "same-origin") not in ("same-origin", "none"):
        return JSONResponse({"detail": "Not allowed from another site."}, status_code=403)
    if request.headers.get("x-prosper-local") != "1":
        return JSONResponse({"detail": "Missing local header."}, status_code=403)
    import secrets as _secrets
    secret = os.environ.get("PROSPER_SECRET_KEY") or setup_env.read_env().get("PROSPER_SECRET_KEY") or ""
    if not secret:
        secret = _secrets.token_urlsafe(32)
        setup_env.write_env({"PROSPER_SECRET_KEY": secret})
    elif not os.environ.get("PROSPER_SECRET_KEY"):
        os.environ["PROSPER_SECRET_KEY"] = secret
    return JSONResponse({"secret": secret}, headers={"Cache-Control": "no-store"})


@router.get("/api/checks")
async def checks():
    items = setup_job.system_checks()
    return {"items": items, "can_continue": not any((not i["ok"]) and i["blocking"] for i in items)}


@router.get("/api/providers")
async def providers():
    return {"providers": setup_providers.public_catalog()}


class TestRequest(BaseModel):
    provider: str
    key: str
    base: Optional[str] = None
    model: Optional[str] = None


@router.post("/api/provider/test")
async def provider_test(req: TestRequest):
    return await setup_providers.test_key(req.provider, req.key, req.base, req.model)


@router.post("/api/provider/save")
async def provider_save(req: TestRequest):
    p = setup_providers.BY_ID.get(req.provider)
    if not p:
        return JSONResponse({"ok": False, "detail": "Unknown provider."}, status_code=400)
    key = setup_providers.clean_key(req.key)
    if len(key) < 8:
        return JSONResponse({"ok": False, "detail": "That key looks too short."}, status_code=400)
    updates = {p["key"]: key}
    if req.base and req.base.rstrip("/") != p["base"]:
        updates[p["base_env"]] = req.base.rstrip("/")
    if req.model and req.model != p["model"]:
        updates[p["model_env"]] = req.model.strip()
    try:
        setup_env.write_env(updates)
    except (ValueError, OSError) as e:
        return JSONResponse({"ok": False, "detail": f"Could not save: {e}"}, status_code=500)
    log.info("setup: saved a key for %s", p["id"])
    return {"ok": True, "provider": p["id"], "masked": setup_providers.mask(key)}


@router.post("/api/install/start")
async def install_start():
    # Skipping the browser download is for tests and for machines that already have one; the page never sets it.
    job = setup_job.start_job(ready_check=ready_info, install_browser=os.getenv("PROSPER_SETUP_SKIP_BROWSER_DOWNLOAD", "") != "1")
    return job.snapshot()


@router.get("/api/install/status")
async def install_status():
    job = setup_job.current_job()
    if job is None:
        return {"steps": [], "finished": False, "ok": False, "percent": 0, "started": False}
    return {**job.snapshot(), "started": True}


class SetupSaveRequest(BaseModel):
    ENVIRONMENT: Optional[str] = None
    DATABASE_URL: Optional[str] = None
    ANTHROPIC_API_KEY: Optional[str] = None
    OPENAI_API_KEY: Optional[str] = None
    CELERY_BROKER_URL: Optional[str] = None
    STRIPE_SECRET_KEY: Optional[str] = None
    GITHUB_TOKEN: Optional[str] = None

    class Config:
        extra = "allow"


@router.post("/save", summary="Legacy: merge the given values into .env")
async def setup_wizard_save(req: SetupSaveRequest):
    updates = {k: str(v) for k, v in req.dict(exclude_none=True).items() if v not in ("", None)}
    try:
        path = setup_env.write_env(updates)
        return JSONResponse({"ok": True, "written": str(path.resolve())})
    except (ValueError, OSError) as e:
        return JSONResponse({"ok": False, "error": str(e)}, status_code=400)
