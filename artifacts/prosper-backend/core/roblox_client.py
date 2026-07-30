"""
Roblox Open Cloud Client — Prosper 3.2
========================================
Wraps the Roblox Open Cloud API for experience management,
asset uploading, DataStore access, and place publishing.

Docs: https://create.roblox.com/docs/cloud/open-cloud

Required env vars:
  ROBLOX_API_KEY        — from creator.roblox.com → Credentials → API keys
  ROBLOX_UNIVERSE_ID    — default universe (optional; can be passed per-call)
  ROBLOX_CREATOR_ID     — your Roblox user ID (for asset uploads)
"""
from __future__ import annotations

import asyncio
import os
import json
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

try:
    import httpx
    _HTTPX_AVAILABLE = True
except ImportError:
    _HTTPX_AVAILABLE = False

ROBLOX_API_KEY      = os.getenv("ROBLOX_API_KEY", "")
ROBLOX_UNIVERSE_ID  = os.getenv("ROBLOX_UNIVERSE_ID", "")
ROBLOX_CREATOR_ID   = os.getenv("ROBLOX_CREATOR_ID", "")

_BASE               = "https://apis.roblox.com"
_ASSET_BASE         = "https://apis.roblox.com/assets/v1"
_DATASTORE_BASE     = "https://apis.roblox.com/datastores/v1"
_PUBLISH_BASE       = "https://apis.roblox.com/universes/v1"
_CLOUD_BASE         = "https://apis.roblox.com/cloud/v2"

_TIMEOUT            = 30.0


def _headers(extra: Optional[Dict] = None) -> Dict[str, str]:
    h = {"x-api-key": ROBLOX_API_KEY, "Content-Type": "application/json"}
    if extra:
        h.update(extra)
    return h


def _check_configured():
    if not ROBLOX_API_KEY:
        raise RuntimeError(
            "ROBLOX_API_KEY is not set. "
            "Get one at creator.roblox.com → Credentials → API Keys."
        )


def _get_universe(universe_id: Optional[str]) -> str:
    uid = universe_id or ROBLOX_UNIVERSE_ID
    if not uid:
        raise ValueError(
            "No universe_id provided and ROBLOX_UNIVERSE_ID env var is not set."
        )
    return uid


class RobloxClient:
    """
    Async Roblox Open Cloud client.
    All methods require ROBLOX_API_KEY to be set.
    """

    def __init__(self):
        if not _HTTPX_AVAILABLE:
            raise ImportError("httpx is required: pip install httpx")
        _check_configured()
        self._client = httpx.AsyncClient(timeout=_TIMEOUT)
        self._root_place_cache = {}

    async def close(self):
        await self._client.aclose()

    # ── Universe / Experience ──────────────────────────────────────────────

    async def get_experience(self, universe_id: Optional[str] = None) -> Dict:
        """Fetch metadata for a Roblox experience (universe)."""
        uid = _get_universe(universe_id)
        url = f"{_CLOUD_BASE}/universes/{uid}"
        r = await self._client.get(url, headers=_headers())
        r.raise_for_status()
        return r.json()

    async def list_places(self, universe_id: Optional[str] = None) -> List[Dict]:
        """List all places in an experience."""
        uid = _get_universe(universe_id)
        url = f"{_CLOUD_BASE}/universes/{uid}/places"
        r = await self._client.get(url, headers=_headers())
        r.raise_for_status()
        return r.json().get("places", [])

    async def publish_place(
        self,
        rbxl_path: str,
        universe_id: Optional[str] = None,
        place_id: Optional[str] = None,
        version_type: str = "Published",
    ) -> Dict:
        """
        Upload and publish a .rbxl or .rbxlx place file to Roblox.

        Args:
            rbxl_path:    Local path to the .rbxl file.
            universe_id:  Universe ID (falls back to ROBLOX_UNIVERSE_ID).
            place_id:     Place ID within the universe. If None, uses the root place.
            version_type: "Published" (live) or "Saved" (draft).

        Returns:
            {"versionNumber": int, "placeId": str}
        """
        uid = _get_universe(universe_id)
        pid = place_id or await self._get_root_place_id(uid)
        url = f"https://apis.roblox.com/universes/v1/{uid}/places/{pid}/versions"

        place_bytes = Path(rbxl_path).read_bytes()
        headers = {
            "x-api-key": ROBLOX_API_KEY,
            "Content-Type": "application/octet-stream",
        }
        params = {"versionType": version_type}

        r = await self._client.post(url, content=place_bytes, headers=headers, params=params)
        r.raise_for_status()
        return r.json()

    async def _get_root_place_id(self, universe_id: str) -> str:
        """Retrieve the root place ID for a universe with caching."""
        if universe_id in self._root_place_cache:
            return self._root_place_cache[universe_id]
        info = await self.get_experience(universe_id)
        place_id = str(info.get("rootPlaceId", ""))
        self._root_place_cache[universe_id] = place_id
        return place_id

    # ── Assets ─────────────────────────────────────────────────────────────

    async def upload_image(
        self,
        file_path: str,
        name: str,
        description: str = "",
        creator_id: Optional[str] = None,
    ) -> Dict:
        """
        Upload an image (PNG/JPG) as a Decal asset to Roblox.
        Returns asset operation details including the asset ID.
        """
        cid = creator_id or ROBLOX_CREATOR_ID
        if not cid:
            raise ValueError("creator_id or ROBLOX_CREATOR_ID env var required.")

        url = f"{_ASSET_BASE}/assets"
        img_bytes = Path(file_path).read_bytes()
        suffix = Path(file_path).suffix.lower()
        mime = "image/png" if suffix == ".png" else "image/jpeg"

        request_data = json.dumps({
            "assetType": "Decal",
            "displayName": name,
            "description": description,
            "creationContext": {"creator": {"userId": cid}},
        })

        import httpx as _httpx
        files = {
            "request": (None, request_data, "application/json"),
            "fileContent": (Path(file_path).name, img_bytes, mime),
        }
        headers = {"x-api-key": ROBLOX_API_KEY}
        r = await self._client.post(url, files=files, headers=headers)
        r.raise_for_status()
        return r.json()

    async def upload_audio(
        self,
        file_path: str,
        name: str,
        description: str = "",
        creator_id: Optional[str] = None,
    ) -> Dict:
        """Upload an .mp3 or .ogg audio file as a Sound asset."""
        cid = creator_id or ROBLOX_CREATOR_ID
        if not cid:
            raise ValueError("creator_id or ROBLOX_CREATOR_ID env var required.")

        url = f"{_ASSET_BASE}/assets"
        audio_bytes = Path(file_path).read_bytes()
        suffix = Path(file_path).suffix.lower()
        mime = "audio/mpeg" if suffix == ".mp3" else "audio/ogg"

        request_data = json.dumps({
            "assetType": "Audio",
            "displayName": name,
            "description": description,
            "creationContext": {"creator": {"userId": cid}},
        })

        files = {
            "request": (None, request_data, "application/json"),
            "fileContent": (Path(file_path).name, audio_bytes, mime),
        }
        headers = {"x-api-key": ROBLOX_API_KEY}
        r = await self._client.post(url, files=files, headers=headers)
        r.raise_for_status()
        return r.json()

    async def poll_asset_operation(self, operation_id: str, max_wait: int = 60) -> Dict:
        """
        Poll an asset upload operation until complete.
        Returns the final operation result with assetId.
        """
        url = f"{_ASSET_BASE}/operations/{operation_id}"
        headers = {"x-api-key": ROBLOX_API_KEY}
        deadline = time.time() + max_wait

        while time.time() < deadline:
            r = await self._client.get(url, headers=headers)
            r.raise_for_status()
            data = r.json()
            if data.get("done"):
                return data
            await asyncio.sleep(2)

        raise TimeoutError(f"Asset operation {operation_id} did not complete in {max_wait}s")

    # ── DataStore ──────────────────────────────────────────────────────────

    async def list_datastores(self, universe_id: Optional[str] = None) -> List[Dict]:
        """List all DataStores in an experience."""
        uid = _get_universe(universe_id)
        url = f"{_DATASTORE_BASE}/universes/{uid}/standard-datastores"
        r = await self._client.get(url, headers=_headers())
        r.raise_for_status()
        return r.json().get("datastores", [])

    async def get_datastore_entry(
        self,
        datastore_name: str,
        entry_key: str,
        universe_id: Optional[str] = None,
    ) -> Any:
        """Read a single DataStore entry."""
        uid = _get_universe(universe_id)
        url = (
            f"{_DATASTORE_BASE}/universes/{uid}/standard-datastores/datastore/entries/entry"
        )
        params = {"datastoreName": datastore_name, "entryKey": entry_key}
        r = await self._client.get(url, headers=_headers(), params=params)
        r.raise_for_status()
        return r.json()

    async def set_datastore_entry(
        self,
        datastore_name: str,
        entry_key: str,
        value: Any,
        universe_id: Optional[str] = None,
    ) -> Dict:
        """Write a single DataStore entry."""
        uid = _get_universe(universe_id)
        url = (
            f"{_DATASTORE_BASE}/universes/{uid}/standard-datastores/datastore/entries/entry"
        )
        params = {"datastoreName": datastore_name, "entryKey": entry_key}
        r = await self._client.post(url, headers=_headers(), params=params,
                                     content=json.dumps(value))
        r.raise_for_status()
        return r.json()

    # ── Messaging ─────────────────────────────────────────────────────────

    async def publish_message(
        self,
        topic: str,
        message: str,
        universe_id: Optional[str] = None,
    ) -> Dict:
        """Publish a cross-server message to all live servers via MessagingService."""
        uid = _get_universe(universe_id)
        url = f"https://apis.roblox.com/messaging-service/v1/universes/{uid}/topics/{topic}"
        payload = {"message": message}
        r = await self._client.post(url, headers=_headers(), json=payload)
        r.raise_for_status()
        return {"published": True, "topic": topic}


# ── Sync convenience wrappers ────────────────────────────────────────────────

def is_configured() -> bool:
    """Return True if ROBLOX_API_KEY is set."""
    return bool(os.getenv("ROBLOX_API_KEY", ""))


def get_client() -> RobloxClient:
    """Create and return a configured RobloxClient instance."""
    return RobloxClient()
