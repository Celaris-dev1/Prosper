"""Opt-in sharing of a user's own builds, to help train Prosper's models.

Nothing leaves the machine unless the user has agreed (consent is off by default and stored locally). Two things they can do once they agree:
  * download their data as one .json file (kept on their machine);
  * donate it: the same file goes to the owner's activation service, checked against their licence at that moment, then stored with a random receipt and no link to them; the receipt stays on their machine and is used to withdraw.
Secrets, emails, home folders and IP addresses are removed before anything is written (core.training_export.user_records).
Models trained on donated builds are, by the owner's stated policy, free to Prosper users only (shown in the consent text).
"""
from __future__ import annotations

import json
import os
import time
from pathlib import Path
from typing import Optional

import httpx

from core.paths import DATA_ROOT

CONSENT_VERSION = "2026-10-1"
MAX_BYTES = 25 * 1024 * 1024
QUALITIES = ["good", "failed"]          # finished games and clear failures; builds that never reached the play gate are left out

CONSENT_TEXT = (
    "Share my builds to help train Prosper's models. What is shared: the game descriptions you typed, the code the pipeline wrote, the "
    "test results and the repair attempts for your builds. Removed first: API keys, emails, folder names with your user name, and IP "
    "addresses. Not shared: your provider keys, your PIN, your files outside builds. Sharing is optional, off until you agree, and you "
    "can withdraw at any time (your donated data is then deleted from our server using the receipt your copy of Prosper keeps). The builds contain text written by the AI "
    "providers you use: only share them if your providers' terms allow it. Models trained with shared builds will be free for Prosper "
    "users only."
)


def _state_path() -> Path:
    return Path(os.getenv("PROSPER_WORKSPACE_DIR", str(DATA_ROOT))) / "data_sharing.json"


def _load() -> dict:
    try:
        return json.loads(_state_path().read_text())
    except Exception:
        return {}


def _save(d: dict) -> None:
    p = _state_path()
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(d, indent=2))
    tmp.replace(p)


def _workspace() -> Path:
    from conductor.cli import _workspace as ws
    return ws()


def status() -> dict:
    s = _load()
    agreed = bool(s.get("agree")) and s.get("version") == CONSENT_VERSION
    out = {"agree": agreed, "consent_version": CONSENT_VERSION, "consent_text": CONSENT_TEXT, "decided_at": s.get("at"),
           "last_donation": s.get("last_donation"), "builds": None}
    try:
        from core.training_export import user_records
        recs, man = user_records(_workspace(), QUALITIES)
        out["builds"] = {"records": man["records"], "approx_tokens": man["approx_tokens"], "by_quality": man["by_quality"]}
    except FileNotFoundError:
        out["builds"] = {"records": 0, "approx_tokens": 0, "by_quality": {}}
    except Exception as e:
        out["builds"] = {"error": str(e)[:120]}
    return out


def set_consent(agree: bool) -> dict:
    s = _load()
    s.update({"agree": bool(agree), "version": CONSENT_VERSION, "at": time.time()})
    _save(s)
    return status()


def _require_consent() -> None:
    s = _load()
    if not (s.get("agree") and s.get("version") == CONSENT_VERSION):
        raise PermissionError("You have not agreed to share your builds.")


def export_payload() -> dict:
    """The file the user downloads and the body that is donated. Raises PermissionError without consent, FileNotFoundError without builds."""
    _require_consent()
    from core.training_export import user_records
    records, manifest = user_records(_workspace(), QUALITIES)
    if not records:
        raise FileNotFoundError("no finished builds to share yet")
    return {"format": "prosper-training/1", "consent_version": CONSENT_VERSION, "exported_at": int(time.time()), "manifest": manifest, "records": records}


def _license_token() -> Optional[str]:
    from core.license_verifier import _load_token
    return _load_token()


def _server() -> str:
    return os.getenv("PROSPER_ACTIVATION_SERVER_URL", "https://activation.prolu.dev").rstrip("/")


async def donate() -> dict:
    payload = export_payload()
    token = _license_token()
    if not token:
        raise PermissionError("Activate your licence first: donating is for Prosper users.")
    body = json.dumps({"token": token, "payload": payload}).encode()
    if len(body) > MAX_BYTES:
        raise ValueError(f"Your data is {len(body) // 1_000_000} MB, over the {MAX_BYTES // 1_000_000} MB limit. Download it instead and send it to us.")
    async with httpx.AsyncClient(timeout=120) as c:
        r = await c.post(f"{_server()}/donate", content=body, headers={"Content-Type": "application/json"})
    if r.status_code == 404:
        raise RuntimeError("The donation service is not available on this server yet.")
    if r.status_code >= 400:
        raise RuntimeError(r.json().get("detail", r.text[:200]) if r.headers.get("content-type", "").startswith("application/json") else r.text[:200])
    reply = r.json()
    stored = int(reply.get("stored", 0))
    s = _load()
    s["last_donation"] = {"at": time.time(), "records": stored}
    s["receipts"] = list(s.get("receipts", [])) + [reply["receipt"]]      # the only thing that can delete this donation; the server keeps no link to you
    _save(s)
    return {"donated": stored}


async def withdraw() -> dict:
    """Stop sharing and delete everything this install donated, using the receipts it kept (the server holds no link to the donor)."""
    s = _load()
    s.update({"agree": False, "version": CONSENT_VERSION, "at": time.time()})
    receipts = list(s.get("receipts", []))
    deleted: Optional[int] = None
    if receipts:
        try:
            async with httpx.AsyncClient(timeout=30) as c:
                r = await c.post(f"{_server()}/donate/withdraw", json={"receipts": receipts})
            if r.status_code >= 400:
                raise RuntimeError(r.text[:100])
            deleted = int(r.json().get("deleted", 0))
        except Exception:
            _save(s)
            raise RuntimeError("We could not reach the server to delete your donated data. Sharing is turned off; try Withdraw again later.")
        s["receipts"], s["last_donation"] = [], None
    _save(s)
    return {"agree": False, "deleted": deleted}
