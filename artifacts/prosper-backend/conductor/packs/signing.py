"""Pack signing: the vendor signs what a pack *is* (id, version, kind, engine, content hash, licence, requirements, store terms) with an
Ed25519 private key; the app verifies with the public key. A pack whose files changed after signing fails twice: the content hash no longer
matches what was signed, and the recomputed hash no longer matches the manifest. Verification fails closed: no key, no signature, a
different key or a changed pack is a refusal.

    python -m conductor.packs keygen --out DIR        # DIR/pack_signing_private.pem (keep secret) + pack_signing_public.pem
    python -m conductor.packs sign [ID ...] --key PRIVATE.pem
    python -m conductor.packs verify [ID ...] --pub PUBLIC.pem

The public key is read from ``--pub``, ``PROSPER_PACK_PUBLIC_KEY`` (PEM text or a file path) or ``conductor/packs/pack_signing_public.pem``.
"""
from __future__ import annotations

import base64
import hashlib
import json
import os
import time
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey

ALG = "ed25519"
EMBEDDED_PUBLIC = Path(__file__).with_name("pack_signing_public.pem")


def keygen() -> Tuple[bytes, bytes]:
    """(private PEM, public PEM)."""
    k = Ed25519PrivateKey.generate()
    priv = k.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption())
    pub = k.public_key().public_bytes(serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo)
    return priv, pub


def key_id(public_pem: bytes) -> str:
    der = serialization.load_pem_public_key(public_pem).public_bytes(serialization.Encoding.DER, serialization.PublicFormat.SubjectPublicKeyInfo)
    return hashlib.sha256(der).hexdigest()[:16]


def canonical(m: Dict[str, Any]) -> bytes:
    """The bytes that are signed: only fields that define the pack, never the signature itself or run-time results."""
    body = {"id": m.get("id"), "version": m.get("version"), "kind": m.get("kind"), "engine": m.get("engine"),
            "content_hash": (m.get("content") or {}).get("hash"), "license": m.get("license"), "requires": m.get("requires"),
            "store": m.get("store") or {}}
    return json.dumps(body, sort_keys=True, separators=(",", ":")).encode("utf-8")


def sign(m: Dict[str, Any], private_pem: bytes) -> Dict[str, Any]:
    """The ``signature`` block for a manifest (the caller stores it)."""
    key = serialization.load_pem_private_key(private_pem, None)
    pub = key.public_key().public_bytes(serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo)
    return {"alg": ALG, "key_id": key_id(pub), "sig": base64.b64encode(key.sign(canonical(m))).decode(), "signed_hash": (m.get("content") or {}).get("hash", ""),
            "signed_at": int(time.time())}


def load_public(explicit: Optional[object] = None) -> Optional[bytes]:
    """The public key to verify with: explicit PEM bytes / path, the environment, or the embedded file; None when there is none."""
    try:
        from core.release import is_release
        release = is_release()
    except Exception:                      # the packs tool also runs outside the app (CI, a vendor's machine)
        release = False
    if release:                            # a release build trusts only the key shipped with it: an env var or flag must not choose who may sign paid packs
        return EMBEDDED_PUBLIC.read_bytes() if EMBEDDED_PUBLIC.is_file() else None
    cand = explicit if explicit is not None else os.getenv("PROSPER_PACK_PUBLIC_KEY")
    if cand:
        if isinstance(cand, bytes):
            return cand
        s = str(cand)
        if "BEGIN PUBLIC KEY" in s:
            return s.encode()
        p = Path(s)
        return p.read_bytes() if p.is_file() else None
    return EMBEDDED_PUBLIC.read_bytes() if EMBEDDED_PUBLIC.is_file() else None


def verify(m: Dict[str, Any], public_pem: Optional[bytes] = None, actual_hash: Optional[str] = None) -> Dict[str, Any]:
    """{ok, reason}. ``actual_hash`` is the content hash recomputed from the files on disk; when given it must match the manifest."""
    sig = m.get("signature")
    if not sig:
        return {"ok": False, "reason": "not signed"}
    pub = load_public(public_pem)
    if not pub:
        return {"ok": False, "reason": "no public key to verify with (set PROSPER_PACK_PUBLIC_KEY or pass one)"}
    if sig.get("alg") != ALG:
        return {"ok": False, "reason": f"unsupported signature algorithm {sig.get('alg')!r}"}
    try:
        if sig.get("key_id") != key_id(pub):
            return {"ok": False, "reason": "signed with a different key"}
        Ed25519PublicKey.from_public_bytes(serialization.load_pem_public_key(pub).public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)) \
            .verify(base64.b64decode(sig["sig"]), canonical(m))
    except InvalidSignature:
        return {"ok": False, "reason": "signature does not match: the pack's identity, content hash, licence or store terms changed after signing"}
    except Exception as e:
        return {"ok": False, "reason": f"unreadable signature or key: {e}"}
    if actual_hash is not None and actual_hash != (m.get("content") or {}).get("hash"):
        return {"ok": False, "reason": "the files on disk differ from the signed content hash (tampered or modified)"}
    return {"ok": True, "reason": ""}
