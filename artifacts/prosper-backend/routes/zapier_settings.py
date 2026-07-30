"""
/zapier — Manage Zapier webhook URL, test connection, and view history
"""
import os, json, asyncio
from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel
import httpx

router = APIRouter()

ZAPIER_HISTORY_KEY = "user:zapier_history"
MAX_HISTORY = 20

class ZapierSettings(BaseModel):
    webhook_url: str = ""

class ZapierTestPayload(BaseModel):
    payload: dict = {}

@router.post("/settings", summary="Save Zapier webhook URL")
async def save_zapier_settings(body: ZapierSettings, request: Request):
    """Store the Zapier webhook URL in persistent storage."""
    try:
        await request.app.state.working.set("user:zapier_webhook_url", body.webhook_url)
        return {"status": "saved", "url": body.webhook_url}
    except Exception:
        os.environ["ZAPIER_WEBHOOK_URL"] = body.webhook_url
        return {"status": "saved", "url": body.webhook_url, "note": "stored in environment"}

@router.get("/settings", summary="Get Zapier webhook URL")
async def get_zapier_settings(request: Request):
    """Retrieve the stored Zapier webhook URL."""
    try:
        url = await request.app.state.working.get("user:zapier_webhook_url") or os.getenv("ZAPIER_WEBHOOK_URL", "")
        return {"webhook_url": url}
    except Exception:
        return {"webhook_url": os.getenv("ZAPIER_WEBHOOK_URL", "")}

@router.post("/test", summary="Send a test payload to Zapier")
async def test_zapier(request: Request):
    """Send a test payload to the configured Zapier webhook URL."""
    try:
        url = await request.app.state.working.get("user:zapier_webhook_url") or os.getenv("ZAPIER_WEBHOOK_URL", "")
    except Exception:
        url = os.getenv("ZAPIER_WEBHOOK_URL", "")
    
    if not url:
        raise HTTPException(400, "No Zapier webhook URL configured. Save one first.")
    
    payload = {
        "event": "prosper_test",
        "message": "Hello from Prosper! 🚀",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "source": "Prosper Dashboard",
    }
    
    try:
        async with httpx.AsyncClient(timeout=15) as client:
            resp = await client.post(url, json=payload)
            result = {
                "status": "sent",
                "response_code": resp.status_code,
                "response_body": resp.text[:500],
                "payload_sent": payload,
            }
    except Exception as e:
        result = {"status": "failed", "error": str(e), "payload_sent": payload}
    
    # Log to history
    await _log_zapier(request, result)
    return result

@router.get("/history", summary="View recent Zapier triggers")
async def zapier_history(request: Request):
    """Return the last N Zapier trigger events."""
    try:
        history = await request.app.state.working.get(ZAPIER_HISTORY_KEY) or []
    except Exception:
        history = []
    return {"history": history[-MAX_HISTORY:], "count": len(history)}

async def _log_zapier(request: Request, result: dict):
    """Append a trigger event to the Zapier history."""
    try:
        history = await request.app.state.working.get(ZAPIER_HISTORY_KEY) or []
        history.append({
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "status": result.get("status", "unknown"),
            "response_code": result.get("response_code"),
        })
        if len(history) > MAX_HISTORY:
            history = history[-MAX_HISTORY:]
        await request.app.state.working.set(ZAPIER_HISTORY_KEY, history)
    except Exception:
        pass
