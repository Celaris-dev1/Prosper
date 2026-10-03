"""The store index and entitlements.

``store`` block of a manifest: ``{"price_usd": 0, "tier": "free|pro|studio", "sku": ""}``. A pack with no block is free. ``tier`` is the
licence tier a user needs to install it (the product licence token carries the user's tier); ``entitled`` is the check.

``build_index`` lists every installable pack (version, licence summary, verification, hash, size, requirements, store terms, signature) and can
sign the whole index, so a client can trust the listing before it downloads anything.

    python -m conductor.packs index --out index.json [--key PRIVATE.pem]
"""
from __future__ import annotations

import base64
import json
import time
from typing import Any, Dict, Iterable, List, Optional

from . import signing

TIERS = ["free", "pro", "studio"]          # each tier includes the ones before it


def terms(m: Dict[str, Any]) -> Dict[str, Any]:
    s = dict(m.get("store") or {})
    return {"price_usd": s.get("price_usd", 0), "tier": s.get("tier", "free"), "sku": s.get("sku", "")}


def entitled(m: Dict[str, Any], user_tier: Optional[str]) -> Dict[str, Any]:
    """{ok, reason}: may a user with this licence tier install the pack?"""
    need = terms(m)["tier"]
    if need not in TIERS:
        return {"ok": False, "reason": f"the pack names an unknown tier {need!r}"}
    have = (user_tier or "free").lower()
    if have not in TIERS:
        return {"ok": False, "reason": f"unknown licence tier {user_tier!r}"}
    if TIERS.index(have) >= TIERS.index(need):
        return {"ok": True, "reason": ""}
    return {"ok": False, "reason": f"needs the {need} tier (the licence is {have})"}


def index_entry(m: Dict[str, Any]) -> Dict[str, Any]:
    lic = m.get("license") or {}
    v = m.get("verified") or {}
    return {
        "id": m["id"], "name": m.get("name", ""), "kind": m.get("kind"), "engine": m.get("engine"), "family": m.get("family", ""), "scale": m.get("scale", ""),
        "version": m.get("version"), "summary": m.get("summary", ""), "requires": [f"{r['id']}@{r.get('range', '*')}" for r in m.get("requires") or []],
        "license": {"code": lic.get("code", ""), "assets": lic.get("assets", [])}, "verified": {"level": v.get("level", "none"), "gate": v.get("gate", ""), "at": v.get("at", 0)},
        "failing": bool(m.get("failing")), "content": m.get("content", {}), "knobs": len(m.get("knobs") or []), "store": terms(m), "signed": bool(m.get("signature")),
        "signature": m.get("signature"),
    }


def build_index(packs: Iterable[Dict[str, Any]], private_pem: Optional[bytes] = None, only_verified: bool = False,
                changelogs: Optional[Dict[str, List[Dict[str, Any]]]] = None) -> Dict[str, Any]:
    """``changelogs`` maps a pack id to its version history (conductor.packs.changelog.for_pack); it is part of the signed listing."""
    entries: List[Dict[str, Any]] = []
    for m in sorted(packs, key=lambda x: x["id"]):
        if m.get("failing") or (only_verified and (m.get("verified") or {}).get("level", "none") == "none"):
            continue
        e = index_entry(m)
        if changelogs and changelogs.get(m["id"]):
            e["changelog"] = changelogs[m["id"]]
        entries.append(e)
    index: Dict[str, Any] = {"schema": 1, "generated_at": int(time.time()), "count": len(entries), "packs": entries}
    if private_pem:
        from cryptography.hazmat.primitives import serialization
        key = serialization.load_pem_private_key(private_pem, None)
        pub = key.public_key().public_bytes(serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo)
        index["signature"] = {"alg": signing.ALG, "key_id": signing.key_id(pub), "sig": base64.b64encode(key.sign(_body(index))).decode()}
    return index


def _body(index: Dict[str, Any]) -> bytes:
    return json.dumps({k: v for k, v in index.items() if k != "signature"}, sort_keys=True, separators=(",", ":")).encode("utf-8")


def verify_index(index: Dict[str, Any], public_pem: Optional[bytes] = None) -> Dict[str, Any]:
    from cryptography.exceptions import InvalidSignature
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
    sig = index.get("signature")
    pub = signing.load_public(public_pem)
    if not sig:
        return {"ok": False, "reason": "the index is not signed"}
    if not pub:
        return {"ok": False, "reason": "no public key to verify with"}
    try:
        if sig.get("key_id") != signing.key_id(pub):
            return {"ok": False, "reason": "signed with a different key"}
        raw = serialization.load_pem_public_key(pub).public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)
        Ed25519PublicKey.from_public_bytes(raw).verify(base64.b64decode(sig["sig"]), _body(index))
    except InvalidSignature:
        return {"ok": False, "reason": "the index was changed after signing"}
    except Exception as e:
        return {"ok": False, "reason": f"unreadable signature or key: {e}"}
    return {"ok": True, "reason": ""}
