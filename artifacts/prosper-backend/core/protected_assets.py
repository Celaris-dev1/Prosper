"""Encrypted template pack: conductor/skill_seeds ships as one AES-256-GCM file (seeds.pak) instead of plain files, so a copied
release does not hand over the template library by itself. The key is tied to the customer's licence and is fetched from the
activation server (see core/activation_client.py) or the --content-key-file at build time; it never lives in the repo.

Pack format (simple, no external deps beyond the stdlib + cryptography, which is already a requirement):
    4 bytes   b"PZPK"
    4 bytes   format version, big-endian uint32 (1)
    N bytes   JSON index: {"files": [{"path": "...", "off": int, "len": int, "nonce": "hex", "tag": "hex"}, ...]}
              preceded by its own 4-byte big-endian length
    rest      concatenated ciphertexts, one per file, in index order

Each file is encrypted separately so a single corrupt/truncated entry does not take down the whole pack.
"""
from __future__ import annotations

import json
import os
import struct
from pathlib import Path
from typing import Dict, Iterable, Optional

MAGIC = b"PZPK"
VERSION = 1


def _aesgcm():
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    return AESGCM


def key_id(key: bytes) -> str:
    import hashlib
    return hashlib.sha256(key).hexdigest()[:16]


def load_or_create_content_key(path: Path) -> bytes:
    """The owner's long-lived content key for a given release line. Created once, reused on every build so old
    customer installs keep working. Never commit this file."""
    if path.is_file():
        data = path.read_bytes()
        if len(data) != 32:
            raise ValueError(f"{path} is not a 32-byte key")
        return data
    import secrets
    key = secrets.token_bytes(32)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(key)
    try:
        os.chmod(path, 0o600)
    except OSError:
        pass
    return key


def pack_dir(src: Path, out: Path, key: bytes) -> int:
    """Encrypt every file under src into one pak at out. Returns the file count."""
    import secrets
    AESGCM = _aesgcm()
    aead = AESGCM(key)
    files = sorted(p for p in src.rglob("*") if p.is_file())
    index = []
    blobs = []
    offset = 0
    for p in files:
        rel = p.relative_to(src).as_posix()
        nonce = secrets.token_bytes(12)
        ct = aead.encrypt(nonce, p.read_bytes(), rel.encode("utf-8"))  # ct includes the 16-byte GCM tag
        index.append({"path": rel, "off": offset, "len": len(ct), "nonce": nonce.hex()})
        blobs.append(ct)
        offset += len(ct)
    body = json.dumps({"files": index}).encode("utf-8")
    with open(out, "wb") as f:
        f.write(MAGIC)
        f.write(struct.pack(">I", VERSION))
        f.write(struct.pack(">I", len(body)))
        f.write(body)
        for b in blobs:
            f.write(b)
    return len(files)


class SeedPak:
    """Read-only, lazy: opens the pak once and decrypts individual files on demand. Use in place of a plain
    directory walk wherever code used to read conductor/skill_seeds/<path> straight off disk."""

    def __init__(self, pak_path: Path, key: bytes):
        self._path = pak_path
        self._key = key
        self._index: Dict[str, dict] = {}
        self._data_start = 0
        self._load_index()

    def _load_index(self) -> None:
        with open(self._path, "rb") as f:
            magic = f.read(4)
            if magic != MAGIC:
                raise ValueError(f"{self._path} is not a valid seeds pack")
            (version,) = struct.unpack(">I", f.read(4))
            if version != VERSION:
                raise ValueError(f"{self._path} has unsupported pack version {version}")
            (body_len,) = struct.unpack(">I", f.read(4))
            body = json.loads(f.read(body_len))
            self._data_start = f.tell()
        for entry in body["files"]:
            self._index[entry["path"]] = entry

    def list(self) -> Iterable[str]:
        return self._index.keys()

    def read(self, rel_path: str) -> bytes:
        rel_path = rel_path.replace("\\", "/").lstrip("/")
        entry = self._index.get(rel_path)
        if entry is None:
            raise FileNotFoundError(rel_path)
        AESGCM = _aesgcm()
        aead = AESGCM(self._key)
        with open(self._path, "rb") as f:
            f.seek(self._data_start + entry["off"])
            ct = f.read(entry["len"])
        nonce = bytes.fromhex(entry["nonce"])
        return aead.decrypt(nonce, ct, rel_path.encode("utf-8"))

    def read_text(self, rel_path: str, encoding: str = "utf-8") -> str:
        return self.read(rel_path).decode(encoding)


_SEED_PAK: Optional[SeedPak] = None


def get_seed_pak() -> Optional[SeedPak]:
    """Returns the opened pack if conductor/seeds.pak exists next to this file's package root and a content
    key is available (from the activation client's cached key, or PROSPER_CONTENT_KEY env for dev/test).
    Returns None when running from source with plain skill_seeds files on disk — callers should fall back to
    their normal directory read in that case."""
    global _SEED_PAK
    if _SEED_PAK is not None:
        return _SEED_PAK
    pak_path = Path(__file__).resolve().parents[1] / "conductor" / "seeds.pak"
    if not pak_path.is_file():
        return None
    key = _resolve_content_key()
    if key is None:
        return None
    _SEED_PAK = SeedPak(pak_path, key)
    return _SEED_PAK


def _resolve_content_key() -> Optional[bytes]:
    env = os.environ.get("PROSPER_CONTENT_KEY")
    if env:
        try:
            return bytes.fromhex(env)
        except ValueError:
            return None
    try:
        from core.activation_client import get_cached_content_key
        return get_cached_content_key()
    except Exception:
        return None
