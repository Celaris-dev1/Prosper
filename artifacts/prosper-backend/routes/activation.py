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
    "https://prosper.qzz.io",
)
LICENSE_PATH = Path(os.getenv("PROSPER_LICENSE_PATH", Path.home() / ".prosper" / "license.json"))


class ActivateRequest(BaseModel):
    pin: str
    machine_id: str = ""
    customer_name: str = ""
    activation_server_url: Optional[str] = None


class ClaimLaunchRequest(BaseModel):
    code: str
    email: str
    activation_server_url: Optional[str] = None


class LicenseStatusResponse(BaseModel):
    active: bool
    customer: str = ""
    tier: str = ""
    seats: int = 0
    expires: str = ""
    machine_id: str = ""
    error: str = ""


@router.post("/claim-launch")
async def claim_launch(body: ClaimLaunchRequest, request: Request):
    """Launch offer in the app: trade the shared launch code and an email for a free PIN, then activate this copy with it."""
    code, email = body.code.strip(), body.email.strip()
    if not code or not email:
        raise HTTPException(400, "Enter the launch code and your email.")
    server = (body.activation_server_url or ACTIVATION_SERVER_URL).rstrip("/")
    try:
        async with httpx.AsyncClient(timeout=20.0) as client:
            resp = await client.post(f"{server}/launch/claim", json={"code": code, "email": email})
    except httpx.ConnectError:
        raise HTTPException(503, f"Cannot reach the activation server at {server}.")
    except httpx.TimeoutException:
        raise HTTPException(504, "The activation server timed out.")
    except httpx.HTTPError as e:
        raise HTTPException(502, f"The activation server could not be used: {type(e).__name__}")
    try:
        data = resp.json()
    except ValueError:
        data = {}
    if resp.status_code != 200:
        raise HTTPException(resp.status_code, data.get("detail") or data.get("error") or "The launch offer could not be claimed.")
    pin = str(data.get("pin") or "")
    if not pin:
        raise HTTPException(502, "The activation server returned no PIN.")
    result = await activate(ActivateRequest(pin=pin, activation_server_url=server), request)   # same checks and storage as a typed PIN
    result["pin"] = pin
    result["days"] = data.get("days")
    return result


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
    # The machine id the licence is bound to must be the one the verifier computes on this machine, or a bound licence could never validate.
    from core.license_verifier import _current_machine_id
    machine_id = body.machine_id or _current_machine_id()

    try:
        from core import activation_client
        resp = await activation_client.post(server, "activate", {"pin": pin, "machine_id": machine_id, "customer_name": body.customer_name})
    except httpx.ConnectError:
        raise HTTPException(503, f"Cannot reach activation server at {server}. Check PROSPER_ACTIVATION_SERVER_URL.")
    except httpx.TimeoutException:
        raise HTTPException(504, "Activation server timed out.")
    except httpx.HTTPError as e:
        raise HTTPException(502, f"Activation server could not be used: {type(e).__name__}")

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
    if data.get("content_key"):
        from core.protected_assets import store_content_key
        store_content_key(data["content_key"], token)
    # Never keep a token that does not verify here (bad signature, expired, bound to another machine): say so now, not at the next request.
    try:
        info = check_license()
    except LicenseError as e:
        from core.license_verifier import _delete_license
        _delete_license()
        raise HTTPException(400, f"The activation server returned a licence this installation cannot use: {e}")
    try:
        from core.license_gate import invalidate
        invalidate()                       # the gate re-checks on the next request
    except Exception:
        pass

    return {
        "activated": True,
        "tier":      info.tier,                 # what the verified licence says, not what the server's JSON says
        "customer":  customer,
        "expires":   expires,
        "license_path": str(LICENSE_PATH),
        "message":   f"Prosper {info.tier} activated successfully.",
    }


@router.delete("/deactivate")
async def deactivate():
    """Remove the local license token (does not revoke the PIN on the server)."""
    from core.license_verifier import _delete_license, _token_path
    had = _token_path().exists() or LICENSE_PATH.exists()
    _delete_license()                          # the real token lives in the hidden install directory; the old license.json path is only a legacy copy
    if LICENSE_PATH.exists():
        LICENSE_PATH.unlink()
    try:
        from core.license_gate import invalidate
        invalidate()
    except Exception:
        pass
    return {"deactivated": True, "message": "License removed from this machine."} if had else {"deactivated": False, "message": "No license found on this machine."}
