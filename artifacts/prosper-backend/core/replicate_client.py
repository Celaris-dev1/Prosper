"""
Replicate client — text-to-music / TTS / 3D generation.

The backbone generation tier used by game_asset_pipeline when the
REPLICATE_API_TOKEN is configured. Replicate is preferred over the
dead/invalid Stable Audio, Freesound and Meshy/Sloyd tiers because the
token is actually provisioned and verified against the live API.

Models pinned at deploy-checked versions:
  - music:  meta/musicgen            (stereo-melody-large)
  - voice:  jaaari/kokoro-82m        (fast, low-footprint TTS)
  - voice2: lucataco/xtts-v2         (Zeroshot cloning)
  - 3d:     tencent/hunyuan3d-2      (text-or-image -> glb)
"""

from __future__ import annotations

import json
import os
import time
import urllib.request
import urllib.parse
import uuid
from pathlib import Path
from typing import Any, Dict, Optional


API_BASE = "https://api.replicate.com/v1"
TOKEN = os.getenv("REPLICATE_API_TOKEN", "")

# Model owner/model (+ pinned version). Sufficient for music/sfx/tts/3d.
MODELS = {
    "music":  ("meta/musicgen", "671ac645"),
    "voice":  ("jaaari/kokoro-82m", "f559560e"),
    "voice2": ("lucataco/xtts-v2", "684bc385"),
    "3d":     ("tencent/hunyuan3d-2", "b1b9449a"),
}

# Where generated media lands (matches game_asset_pipeline's ASSET_OUTPUT_DIR)
OUTPUT_DIR = Path(os.getenv("PROSPER_DATA_DIR", "data")) / "game_assets"


class ReplicateError(RuntimeError):
    """Raised when a Replicate prediction fails or the token is missing."""


def _headers() -> Dict[str, str]:
    if not TOKEN:
        raise ReplicateError("REPLICATE_API_TOKEN not configured")
    return {
        "Authorization": f"Token {TOKEN}",
        "Content-Type": "application/json",
        "Prefer": "wait",
    }


def _request(method: str, url: str, payload: Optional[Dict] = None,
             read_timeout: int = 120) -> Dict[str, Any]:
    body = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(url, data=body, headers=_headers(), method=method)
    with urllib.request.urlopen(req, timeout=read_timeout) as resp:
        return json.loads(resp.read().decode())


def _download(url: str, dest: Path) -> Path:
    dest.parent.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request(url, headers={"User-Agent": "Prosper/1.0"})
    with urllib.request.urlopen(req, timeout=180) as resp, open(dest, "wb") as f:
        while True:
            chunk = resp.read(65536)
            if not chunk:
                break
            f.write(chunk)
    return dest


def _poll(prediction_id: str, timeout_s: int = 300, interval_s: int = 2.5) -> Dict[str, Any]:
    """Wait for a Replicate prediction to finish and return its output."""
    deadline = time.monotonic() + timeout_s
    while True:
        pred = _request("GET", f"{API_BASE}/predictions/{prediction_id}", read_timeout=60)
        status = pred.get("status")
        if status in ("succeeded",):
            return pred
        if status in ("failed", "canceled"):
            err = pred.get("error") or pred.get("status")
            raise ReplicateError(f"Replicate {status}: {err}")
        if time.monotonic() > deadline:
            raise ReplicateError(f"Replicate prediction timed out after {timeout_s}s")
        time.sleep(interval_s)


def generate(
    model_key: str,
    inputs: Dict[str, Any],
    *,
    output_suffix: Optional[str] = None,
    timeout_s: int = 300,
    dest_subdir: Optional[str] = None,
) -> Path:
    """
    Run a Replicate model synchronously and return the local output file.

    model_key: one of MODELS keys ("music", "voice", "voice2", "3d").
    inputs:    model input dict (see schemas).
    output_suffix: e.g. ".mp3" or ".glb". Single-output models ignore it if the
        prediction returns a URL directly.
    """
    owner_model, version = MODELS[model_key]
    prediction = _request(
        "POST",
        f"{API_BASE}/models/{owner_model}/predictions",
        payload={
            "version": version,
            "input": inputs,
        },
        read_timeout=30,
    )

    pid = prediction.get("id")
    if not pid:
        raise ReplicateError(f"Replicate did not return a prediction id: {prediction}")

    done = _poll(pid, timeout_s=timeout_s)
    output = done.get("output")
    if output is None:
        raise ReplicateError(f"Replicate prediction completed with no output: {done}")

    # 'Prefer: wait' may stream the final output directly in the response.
    # Otherwise output is a URL (most models) or a list of URLs (multi-output).
    url = output if isinstance(output, str) else None
    if url is None and isinstance(output, list) and output:
        url = output[0] if isinstance(output[0], str) else None

    if url is None:
        raise ReplicateError(f"Unsupported Replicate output shape: {type(output).__name__}")

    # Pick a sensible local filename
    ext = output_suffix or Path(urllib.parse.urlparse(url).path).suffix or ".bin"
    sub = dest_subdir or model_key
    out_root = OUTPUT_DIR / "replicate" / sub
    dest = out_root / f"gen_{uuid.uuid4().hex[:10]}{ext}"
    return _download(url, dest)
