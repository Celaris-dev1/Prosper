"""
Commandment 6 — /act (ACT) V28
================================
V28 additions:
  - All browse/screenshot/interact calls go through outbound_throttle
  - OutboundBlocked → HTTP 429
  - ACT_BROWSE_DELAY_MS configurable inter-browse pause
  - sequence steps are throttled individually
"""
import os
import uuid
import asyncio
import logging
import httpx
from fastapi import APIRouter, Request, HTTPException
from pydantic import BaseModel
from typing import Optional

from core.outbound_throttle import throttle, OutboundBlocked, ACT_BROWSE_DELAY_MS

logger = logging.getLogger(__name__)
router = APIRouter()

AGENT_URL = os.getenv("AGENT_SERVICE_URL", "http://localhost:3001")
SECRET    = os.getenv("PROSPER_SECRET_KEY", "")

# Per-action additional pause on top of throttle (prevents rapid-fire sequences)
_BROWSE_PAUSE_S = ACT_BROWSE_DELAY_MS / 1000


class ActRequest(BaseModel):
    action: str
    url: Optional[str]            = None
    selector: Optional[str]       = None
    value: Optional[str]          = None
    phone: Optional[str]          = None
    message: Optional[str]        = None
    steps: Optional[list[dict]]   = []


async def _agent_call(endpoint: str, payload: dict, url_for_throttle: str = "") -> dict:
    """
    Call the Agent Service with outbound throttle applied to the target URL
    (or the agent service URL itself for non-URL actions).
    """
    throttle_target = url_for_throttle or AGENT_URL
    try:
        async with throttle(throttle_target):
            async with httpx.AsyncClient(timeout=120) as client:
                resp = await client.post(
                    f"{AGENT_URL}/{endpoint}",
                    json=payload,
                    headers={"X-Prosper-Secret": SECRET},
                )
                resp.raise_for_status()
                return resp.json()
    except OutboundBlocked as e:
        raise HTTPException(status_code=429, detail=str(e))
    except httpx.ConnectError:
        raise HTTPException(503, "Browser automation is not available. The Puppeteer agent container is not running. This feature requires a separate agent service.")
    except httpx.TimeoutException:
        raise HTTPException(504, "Agent Service timed out.")
    except Exception as e:
        raise HTTPException(502, f"Agent Service error: {str(e)}")


@router.post("", summary="Browser automation + WhatsApp via Puppeteer")
async def act(req: ActRequest, request: Request):
    sensory = request.app.state.sensory
    task_id = str(uuid.uuid4())[:8]
    result: dict = {}

    if req.action == "browse":
        if not req.url:
            raise HTTPException(400, "browse requires: url")
        result = await _agent_call("browse", {"url": req.url}, url_for_throttle=req.url)
        await asyncio.sleep(_BROWSE_PAUSE_S)

    elif req.action == "screenshot":
        if not req.url:
            raise HTTPException(400, "screenshot requires: url")
        result = await _agent_call("screenshot", {"url": req.url}, url_for_throttle=req.url)
        await asyncio.sleep(_BROWSE_PAUSE_S)

    elif req.action == "click":
        if not req.url or not req.selector:
            raise HTTPException(400, "click requires: url, selector")
        result = await _agent_call(
            "interact",
            {"url": req.url, "action": "click", "selector": req.selector},
            url_for_throttle=req.url,
        )

    elif req.action == "fill":
        if not req.url or not req.selector:
            raise HTTPException(400, "fill requires: url, selector")
        result = await _agent_call(
            "interact",
            {"url": req.url, "action": "fill", "selector": req.selector, "value": req.value},
            url_for_throttle=req.url,
        )

    elif req.action == "sequence":
        # V28: throttle each step individually, in order
        step_results = []
        for step in (req.steps or []):
            step_url = step.get("url", "")
            step_result = await _agent_call(
                step.get("endpoint", "browse"),
                step,
                url_for_throttle=step_url or AGENT_URL,
            )
            step_results.append(step_result)
            # Brief pause between sequence steps
            await asyncio.sleep(_BROWSE_PAUSE_S)
        result = {"steps_completed": len(step_results), "results": step_results}

    elif req.action == "whatsapp_send":
        if not req.phone or not req.message:
            raise HTTPException(400, "whatsapp_send requires: phone, message")
        result = await _agent_call(
            "whatsapp/send",
            {"phone": req.phone, "message": req.message},
        )

    elif req.action == "whatsapp_read":
        result = await _agent_call("whatsapp/messages", {"phone": req.phone, "limit": 20})

    elif req.action == "whatsapp_status":
        result = await _agent_call("whatsapp/status", {})

    elif req.action == "analyze_screenshot":
        if not req.url:
            raise HTTPException(400, "analyze_screenshot requires: url")
        screenshot = await _agent_call("screenshot", {"url": req.url}, url_for_throttle=req.url)
        result = {"status": "screenshot_captured", "path": screenshot.get("path")}

    else:
        raise HTTPException(
            400,
            f"Unknown action: {req.action}. Valid: browse, screenshot, click, fill, "
            "sequence, whatsapp_send, whatsapp_read, whatsapp_status, analyze_screenshot",
        )

    sensory.append_message("system", f"[ACT] {req.action} → {result.get('status', 'done')}")
    return {"task_id": task_id, "action": req.action, "result": result, "status": "ACT_COMPLETE"}
