"""Backends that generate assets with local models, and the licence policy that decides which of them may be used.

A model is usable only when its own licence passes the distribution policy (``conductor.packs.licenses``): the games Prosper
builds are sold, so a model under a non-commercial, custom or unknown licence is refused before anything is generated.
Declared licences below were read from each model's Hugging Face card; ``verify_online`` re-reads them.
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional

from conductor.packs import licenses

BACKENDS: Dict[str, Dict[str, Any]] = {
    "sdxs-512": {
        "kind": "image", "repo": "IDKiro/sdxs-512-dreamshaper", "license": "OpenRAIL++", "code_license": "Apache-2.0",
        "needs": ["torch", "diffusers", "transformers", "PIL"], "seconds": 3, "module": "image_diffusers",
        "summary": "One-step 512px text-to-image (SDXS DreamShaper); ~3 s on a 4-core CPU.",
    },
    "tiny-sd": {
        "kind": "image", "repo": "segmind/tiny-sd", "license": "CreativeML-OpenRAIL-M", "code_license": "Apache-2.0",
        "needs": ["torch", "diffusers", "transformers", "PIL"], "seconds": 40, "module": "image_diffusers", "steps": 20,
        "summary": "Distilled Stable Diffusion 1.x (0.5B); slower than sdxs but a different look.",
    },
    "triposr": {
        "kind": "mesh", "repo": "stabilityai/TripoSR", "license": "MIT", "code_license": "MIT",
        "needs": ["torch", "transformers", "omegaconf", "einops", "trimesh", "skimage", "PIL"], "seconds": 20, "module": "mesh_triposr",
        "summary": "Single image to a vertex-coloured 3D mesh (GLB); ~20 s on a 4-core CPU.",
    },
    # recorded so the refusal is explainable: these were tried and are not allowed for sold games
    "sd-turbo": {
        "kind": "image", "repo": "stabilityai/sd-turbo", "license": "LicenseRef-Unknown", "code_license": "",
        "needs": [], "seconds": 13, "module": None,
        "summary": "Stability AI community licence (not a recognised open licence): refused by policy until the owner approves it.",
    },
}


def usable(backend: str, policy: str = "commercial") -> Dict[str, Any]:
    """{ok, reason, warnings}: whether a backend may be used for a game distributed under ``policy``."""
    b = BACKENDS.get(backend)
    if not b:
        return {"ok": False, "reason": f"unknown backend {backend!r}", "warnings": []}
    if not b["module"]:
        return {"ok": False, "reason": b["summary"], "warnings": []}
    verdict = licenses.check([b["license"]], policy)
    if not verdict["ok"]:
        return {"ok": False, "reason": "; ".join(x["reason"] for x in verdict["blocked"]), "warnings": verdict["warnings"]}
    return {"ok": True, "reason": "", "warnings": verdict["warnings"]}


def available(backend: str) -> Dict[str, Any]:
    """{ok, missing}: whether the Python packages a backend needs can be imported here."""
    import importlib.util
    missing = [m for m in BACKENDS[backend]["needs"] if importlib.util.find_spec(m) is None]
    return {"ok": not missing, "missing": missing}


def choose(kind: str, policy: str = "commercial", prefer: Optional[str] = None) -> Optional[str]:
    """The fastest policy-approved, installed backend of a kind (or ``prefer`` when it qualifies)."""
    order: List[str] = sorted((k for k, b in BACKENDS.items() if b["kind"] == kind), key=lambda k: BACKENDS[k]["seconds"])
    if prefer:
        order = [prefer] + [k for k in order if k != prefer]
    for k in order:
        if k in BACKENDS and usable(k, policy)["ok"] and available(k)["ok"]:
            return k
    return None


def verify_online(backend: str) -> Dict[str, Any]:
    """Re-read the model card's licence from the Hub (network) and compare it with the declared one."""
    import json
    import urllib.request
    repo = BACKENDS[backend]["repo"]
    with urllib.request.urlopen(f"https://huggingface.co/api/models/{repo}", timeout=20) as r:
        card = json.load(r)
    declared = licenses.normalize((card.get("cardData") or {}).get("license") or "")
    return {"backend": backend, "repo": repo, "hub_license": (card.get("cardData") or {}).get("license"), "normalized": declared,
            "matches": declared == licenses.normalize(BACKENDS[backend]["license"]), "revision": card.get("sha")}
