"""Encrypted template pack: conductor/skill_seeds ships as one AES-256-GCM file (seeds.pak) instead of plain files, so a copied
release does not hand over the template library by itself. The key is tied to the customer's licence and is fetched from the
activation server (see core/activation_client.py) or the --content-key-file at build time; it never lives in the repo.

Pack format (simple, no external deps beyond the stdlib + cryptography, which is already a requirement):
    4 bytes   b"PZPK"
    4 bytes   format version, big-endian uint32 (2)
    12 bytes  nonce of the index
    4 bytes   length of the encrypted index, big-endian uint32
    N bytes   the index, encrypted (so template names and paths are not readable either):
              JSON {"files": [{"path": "...", "off": int, "len": int, "nonce": "hex"}, ...]}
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
VERSION = 2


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
    body_nonce = secrets.token_bytes(12)
    body = aead.encrypt(body_nonce, json.dumps({"files": index}).encode("utf-8"), b"idx")
    with open(out, "wb") as f:
        f.write(MAGIC)
        f.write(struct.pack(">I", VERSION))
        f.write(body_nonce)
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
            body_nonce = f.read(12)
            (body_len,) = struct.unpack(">I", f.read(4))
            sealed = f.read(body_len)
            self._data_start = f.tell()
        body = json.loads(_aesgcm()(self._key).decrypt(body_nonce, sealed, b"idx"))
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


def _key_path() -> Path:
    from core.license_verifier import _lic_dir
    return _lic_dir() / ".k"


def _wrap_key(token: str) -> bytes:
    import hashlib
    from core.license_verifier import _current_machine_id
    return hashlib.sha256(b"prosper-content-key|" + _current_machine_id().encode() + b"|" + token.encode()).digest()


def store_content_key(content_key_b64: str, token: str) -> bool:
    """Keep the content key the activation server handed out, encrypted with this machine's id and licence token, so the
    stored file is useless on another machine or after the licence is removed."""
    import base64
    import secrets
    try:
        key = base64.b64decode(content_key_b64)
        if len(key) != 32:
            return False
        nonce = secrets.token_bytes(12)
        blob = nonce + _aesgcm()(_wrap_key(token)).encrypt(nonce, key, b"pk1")
        p = _key_path()
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(blob)
        try:
            os.chmod(p, 0o600)
        except OSError:
            pass
        return True
    except Exception:
        return False


def delete_content_key() -> None:
    global _SEED_PAK
    _SEED_PAK = None
    try:
        _key_path().unlink(missing_ok=True)
    except OSError:
        pass


def get_cached_content_key() -> Optional[bytes]:
    try:
        from core.license_verifier import _load_token
        token = _load_token()
        p = _key_path()
        if not token or not p.is_file():
            return None
        blob = p.read_bytes()
        return _aesgcm()(_wrap_key(token)).decrypt(blob[:12], blob[12:], b"pk1")
    except Exception:
        return None


_SEED_PAK: Optional[SeedPak] = None
_SEED_DIR: Optional[Path] = None


def get_seed_pak() -> Optional[SeedPak]:
    """The opened pack when conductor/seeds.pak exists and a content key is available (the licence's key, or PROSPER_CONTENT_KEY
    for tests). None when running from source with plain skill_seeds files on disk."""
    global _SEED_PAK
    if _SEED_PAK is not None:
        return _SEED_PAK
    pak_path = Path(__file__).resolve().parents[1] / "conductor" / "seeds.pak"
    if not pak_path.is_file():
        return None
    key = _resolve_content_key()
    if key is None:
        return None
    try:
        _SEED_PAK = SeedPak(pak_path, key)
    except Exception:
        return None
    return _SEED_PAK


def seeds_dir() -> Path:
    """Where the template seeds are on disk right now. From source: conductor/skill_seeds. In a release: the pack is opened with the
    licence's key and unpacked once into a private folder that lives only while the server runs (removed at exit). Called on every
    use, not at import, because the key can arrive after the PIN is activated. With no key the folder is empty, so no templates."""
    global _SEED_DIR
    plain = Path(__file__).resolve().parents[1] / "conductor" / "skill_seeds"
    pak_path = plain.parent / "seeds.pak"
    if not pak_path.is_file():
        return plain
    if _SEED_DIR is not None and _SEED_DIR.is_dir():
        return _SEED_DIR
    pak = get_seed_pak()
    target = Path(os.environ.get("PROSPER_RUN_DIR") or (Path.home() / ".prosper" / "run")) / f"seeds-{os.getpid()}"
    if pak is None:
        return target
    import atexit
    import shutil
    shutil.rmtree(target, ignore_errors=True)
    for rel in pak.list():
        out = target / rel
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(pak.read(rel))
    try:
        os.chmod(target, 0o700)
    except OSError:
        pass
    atexit.register(shutil.rmtree, target, True)
    _SEED_DIR = target
    return target


def _resolve_content_key() -> Optional[bytes]:
    env = os.environ.get("PROSPER_CONTENT_KEY")
    if env:
        try:
            return bytes.fromhex(env)
        except ValueError:
            return None
    return get_cached_content_key()
