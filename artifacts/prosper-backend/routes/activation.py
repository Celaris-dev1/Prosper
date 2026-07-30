"""
routes/activation.py — Prosper 3.03 License Activation Route
=============================================================
Provides a /activation endpoint so the Prosper UI and CLI can:
  - Check the current license status
  - Trigger activation against the external activation server
  - Display tier/customer info in the dashboard

This is the *client-side* activation route — it talks to the
activation_server (separate process) to obtain a JWT, then stores
it locally and exposes the status here.
"""
from __future__ import annotations

import os
import time
from pathlib import Path
from typing import Optional

import httpx
from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel

from core.license_verifier import (
    LicenseError,
    LicenseInfo,
    check_license,
    save_license,
)

router = APIRouter()

ACTIVATION_SERVER_URL = os.getenv(
    "PROSPER_ACTIVATION_SERVER_URL",
    "https://activation.prolu.dev",
)
LICENSE_PATH = Path(os.getenv("PROSPER_LICENSE_PATH", Path.home() / ".prosper" / "license.json"))


class ActivateRequest(BaseModel):
    pin: str
    machine_id: str = ""
    customer_name: str = ""
    activation_server_url: Optional[str] = None


class LicenseStatusResponse(BaseModel):
    active: bool
    customer: str = ""
    tier: str = ""
    seats: int = 0
    expires: str = ""
    machine_id: str = ""
    error: str = ""


@router.get("/status")
async def license_status() -> LicenseStatusResponse:
    """Return current license status. Always succeeds — returns active=False if unlicensed."""
    try:
        info: LicenseInfo = check_license(license_path=LICENSE_PATH)
        return LicenseStatusResponse(
            active=True,
            customer=info.customer,
            tier=info.tier,
            seats=info.seats,
            expires=info.expires,
            machine_id=info.machine_id,
        )
    except LicenseError as e:
        return LicenseStatusResponse(active=False, error=str(e))
    except Exception as e:
        return LicenseStatusResponse(active=False, error=f"Unexpected error: {e}")


@router.post("/activate")
async def activate(body: ActivateRequest, request: Request):
    """
    Contact the activation server, validate the PIN, and save the JWT locally.

    Steps:
      1. POST body.pin to PROSPER_ACTIVATION_SERVER_URL/activate
      2. Receive signed JWT
      3. Save to ~/.prosper/license.json
      4. Return license info
    """
    pin = body.pin.strip().upper()
    if not pin:
        raise HTTPException(400, "pin is required")

    server = (body.activation_server_url or ACTIVATION_SERVER_URL).rstrip("/")

    # Build machine_id from request host + time if not provided
    machine_id = body.machine_id or f"{request.client.host if request.client else 'unknown'}-{int(time.time())}"

    try:
        async with httpx.AsyncClient(timeout=15) as client:
            resp = await client.post(
                f"{server}/activate",
                json={
                    "pin":           pin,
                    "machine_id":    machine_id,
                    "customer_name": body.customer_name,
                },
            )
    except httpx.ConnectError:
        raise HTTPException(503, f"Cannot reach activation server at {server}. Check PROSPER_ACTIVATION_SERVER_URL.")
    except httpx.TimeoutException:
        raise HTTPException(504, "Activation server timed out.")

    if resp.status_code == 404:
        raise HTTPException(404, "PIN not found. Check your PIN and try again.")
    if resp.status_code == 403:
        data = resp.json()
        raise HTTPException(403, data.get("detail") or data.get("error") or "Activation denied.")
    if resp.status_code != 200:
        raise HTTPException(resp.status_code, f"Activation server error: {resp.text[:200]}")

    data = resp.json()
    token    = data.get("token", "")
    tier     = data.get("tier", "starter")
    customer = data.get("customer", "")
    expires  = data.get("expires", "")

    if not token:
        raise HTTPException(500, "Activation server returned no token.")

    # Save to disk
    save_license(token)

    return {
        "activated": True,
        "tier":      tier,
        "customer":  customer,
        "expires":   expires,
        "license_path": str(LICENSE_PATH),
        "message":   f"Prosper {tier} activated successfully.",
    }


@router.delete("/deactivate")
async def deactivate():
    """Remove the local license token (does not revoke the PIN on the server)."""
    if LICENSE_PATH.exists():
        LICENSE_PATH.unlink()
        return {"deactivated": True, "message": "License removed from this machine."}
    return {"deactivated": False, "message": "No license found on this machine."}
