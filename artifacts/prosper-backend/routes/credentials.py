"""
routes/credentials.py — Prosper 3.06 Credentials API
======================================================
GET  /settings/credentials        → status (set/unset per key, never values)
POST /settings/credentials        → save/update one or many credentials
DELETE /settings/credentials/{k}  → remove a single credential
GET  /settings/credentials/schema → return the full KNOWN_CREDENTIALS schema for the UI

SECURITY: All endpoints require X-Prosper-Secret header (except schema which is public)
"""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel
import os
import hmac

from core.credentials_store import (
    KNOWN_CREDENTIALS,
    delete,
    save,
    status,
)

router = APIRouter(prefix="/settings", tags=["credentials"])


# ── Auth dependency ──────────────────────────────────────────────────────
async def require_secret(request: Request):
    """Verify X-Prosper-Secret header."""
    secret = os.environ.get("PROSPER_SECRET_KEY", "")
    header = request.headers.get("X-Prosper-Secret", "")
    if not secret or not hmac.compare_digest(header, secret):
        raise HTTPException(status_code=401, detail="Unauthorized")
    return True


# ── Schema ────────────────────────────────────────────────────────────────────
@router.get("/credentials/schema")
async def get_schema():
    """Return credential field definitions for the UI to render dynamically."""
    return {
        "credentials": [
            {
                "key": key,
                "label": label,
                "category": category,
                "multiline": multiline,
                "optional": optional,
            }
            for key, label, category, multiline, optional in KNOWN_CREDENTIALS
        ]
    }


# ── Status ────────────────────────────────────────────────────────────────────
@router.get("/credentials")
async def get_credentials_status(auth: bool = Depends(require_secret)):
    """Return which credentials are set vs unset. Never returns actual values."""
    return {"status": status()}


# ── Save ──────────────────────────────────────────────────────────────────────
class CredentialUpdate(BaseModel):
    credentials: dict[str, str]


@router.post("/credentials")
async def save_credentials(body: CredentialUpdate, auth: bool = Depends(require_secret)):
    """
    Save one or many credentials permanently.
    Pass empty string as value to delete a credential.
    Credentials are injected into the live environment immediately.
    """
    if not body.credentials:
        raise HTTPException(status_code=400, detail="No credentials provided")

    try:
        saved = save(body.credentials)
    except Exception as e:
        raise HTTPException(status_code=500, detail="Failed to save credentials")

    return {
        "saved": list(body.credentials.keys()),
        "total_stored": len(saved),
        "message": "Credentials saved permanently.",
    }


# ── Delete single ─────────────────────────────────────────────────────────────
@router.delete("/credentials/{key}")
async def delete_credential(key: str, auth: bool = Depends(require_secret)):
    """Remove a single credential by key."""
    from core.credentials_store import KNOWN_KEYS
    if key not in KNOWN_KEYS:
        raise HTTPException(status_code=404, detail="Unknown credential")
    delete(key)
    return {"deleted": key}
