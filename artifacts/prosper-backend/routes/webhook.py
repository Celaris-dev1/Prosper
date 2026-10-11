"""
routes/webhook.py — CI/CD Webhook Endpoint
Receives GitHub/GitLab push events and triggers a Prosper game build.
  POST /webhook/github   — GitHub push webhook (HMAC-SHA256 verified)
  POST /webhook/gitlab   — GitLab push webhook (token header verified)
  GET  /webhook/status   — list recent webhook-triggered builds
"""
from __future__ import annotations
import hashlib, hmac, json, os, time, uuid
from core.paths import DATA_ROOT
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Header, HTTPException, Request
from pydantic import BaseModel

router = APIRouter()

WEBHOOK_SECRET = os.getenv("PROSPER_WEBHOOK_SECRET", "")
WEBHOOK_LOG = Path(os.getenv("PROSPER_DATA_DIR", DATA_ROOT)) / "webhook_events.jsonl"
WEBHOOK_LOG.parent.mkdir(parents=True, exist_ok=True)

def _log(event: dict):
    with open(WEBHOOK_LOG, "a") as f:
        f.write(json.dumps({**event, "received_at": time.time()}) + "\n")

def _load_log(limit=20) -> List[dict]:
    if not WEBHOOK_LOG.exists(): return []
    lines = WEBHOOK_LOG.read_text().strip().split("\n")
    out = []
    for line in reversed(lines[-limit:]):
        try: out.append(json.loads(line))
        except: pass
    return out


@router.post("/github", summary="GitHub push webhook — triggers Prosper build")
async def github_webhook(
    request: Request,
    x_hub_signature_256: Optional[str] = Header(None),
):
    body = await request.body()

    # Verify HMAC if secret is configured
    if WEBHOOK_SECRET:
        if not x_hub_signature_256:
            raise HTTPException(400, "Missing X-Hub-Signature-256 header")
        expected = "sha256=" + hmac.new(
            WEBHOOK_SECRET.encode(), body, hashlib.sha256
        ).hexdigest()
        if not hmac.compare_digest(expected, x_hub_signature_256):
            raise HTTPException(401, "Invalid webhook signature")

    payload = json.loads(body)
    repo  = payload.get("repository", {}).get("full_name", "unknown")
    ref   = payload.get("ref", "")
    branch = ref.split("/")[-1] if ref else "unknown"
    event_id = uuid.uuid4().hex[:10]

    _log({"event_id": event_id, "source": "github", "repo": repo,
          "branch": branch, "status": "queued"})

    # Optionally trigger a build job (non-blocking)
    build_spec = payload.get("prosper_build_spec")
    if build_spec:
        try:
            import httpx, asyncio
            asyncio.create_task(
                httpx.AsyncClient().post(
                    "http://localhost:8000/game/build",
                    json={**build_spec, "webhook_event_id": event_id},
                    timeout=5,
                )
            )
        except Exception: pass

    return {"event_id": event_id, "repo": repo, "branch": branch,
            "status": "queued",
            "note": "Add 'prosper_build_spec' key to webhook payload to auto-trigger a build"}


@router.post("/gitlab", summary="GitLab push webhook — triggers Prosper build")
async def gitlab_webhook(
    request: Request,
    x_gitlab_token: Optional[str] = Header(None),
):
    if WEBHOOK_SECRET and x_gitlab_token != WEBHOOK_SECRET:
        raise HTTPException(401, "Invalid GitLab webhook token")

    payload = await request.json()
    repo  = payload.get("project", {}).get("path_with_namespace", "unknown")
    ref   = payload.get("ref", "")
    branch = ref.split("/")[-1] if ref else "unknown"
    event_id = uuid.uuid4().hex[:10]

    _log({"event_id": event_id, "source": "gitlab", "repo": repo,
          "branch": branch, "status": "queued"})

    return {"event_id": event_id, "repo": repo, "branch": branch, "status": "queued"}


@router.get("/status", summary="List recent webhook-triggered events")
async def webhook_status():
    return {"events": _load_log()}
