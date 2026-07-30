"""
Webhook notifications for job completion
"""
from fastapi import APIRouter, Request, HTTPException
from typing import Optional, List
import httpx
import asyncio
from datetime import datetime

router = APIRouter()

# In-memory webhook store
_webhooks = {}


@router.post("/webhooks")
async def register_webhook(user_id: str, url: str, events: List[str] = ["job.completed"]):
    """
    Register webhook for job events
    Events: job.completed, job.failed, job.cancelled
    """
    if not url.startswith("http"):
        raise HTTPException(status_code=400, detail="URL must be valid HTTP(S)")
    
    webhook_id = f"wh_{user_id}_{datetime.utcnow().timestamp()}"
    
    _webhooks[webhook_id] = {
        "user_id": user_id,
        "url": url,
        "events": events,
        "created_at": datetime.utcnow().isoformat(),
        "active": True
    }
    
    return {
        "webhook_id": webhook_id,
        "url": url,
        "events": events,
        "created_at": _webhooks[webhook_id]["created_at"]
    }


@router.get("/webhooks")
async def list_webhooks(user_id: str):
    """List webhooks for user"""
    user_webhooks = [
        {"webhook_id": wh_id, **data}
        for wh_id, data in _webhooks.items()
        if data["user_id"] == user_id
    ]
    return {"webhooks": user_webhooks}


@router.delete("/webhooks/{webhook_id}")
async def delete_webhook(webhook_id: str):
    """Delete webhook"""
    if webhook_id not in _webhooks:
        raise HTTPException(status_code=404, detail="Webhook not found")
    
    del _webhooks[webhook_id]
    return {"deleted": webhook_id}


async def send_webhook(event: str, job_id: str, data: dict):
    """
    Internal: Send webhook to all registered endpoints for this event
    """
    async with httpx.AsyncClient(timeout=10.0) as client:
        for webhook_id, webhook_data in _webhooks.items():
            if not webhook_data["active"]:
                continue
            
            if event not in webhook_data["events"]:
                continue
            
            payload = {
                "event": event,
                "job_id": job_id,
                "timestamp": datetime.utcnow().isoformat(),
                "data": data
            }
            
            try:
                response = await client.post(
                    webhook_data["url"],
                    json=payload,
                    headers={"Content-Type": "application/json"}
                )
                
                # Log result
                if response.status_code >= 400:
                    print(f"Webhook {webhook_id} failed: {response.status_code}")
                    webhook_data["last_error"] = response.text
                else:
                    webhook_data["last_success"] = datetime.utcnow().isoformat()
            
            except Exception as e:
                print(f"Webhook {webhook_id} error: {e}")
                webhook_data["last_error"] = str(e)


# Helper to trigger webhooks
async def on_job_completed(job_id: str, result: dict, cost_usd: float):
    """Trigger when job completes"""
    await send_webhook("job.completed", job_id, {
        "status": "completed",
        "result": result,
        "cost_usd": cost_usd
    })


async def on_job_failed(job_id: str, error: str):
    """Trigger when job fails"""
    await send_webhook("job.failed", job_id, {
        "status": "failed",
        "error": error
    })


async def on_job_cancelled(job_id: str):
    """Trigger when job is cancelled"""
    await send_webhook("job.cancelled", job_id, {
        "status": "cancelled"
    })
