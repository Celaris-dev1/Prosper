"""Per-customer watermark: a 20-hex-character mark compiled into core/_wm, patched in place inside a copy of the release zip.

The release is compiled once with a fixed-size placeholder. stamp_zip() copies the zip and swaps the placeholder for the customer's mark
(same length, so no offsets move), which takes seconds. find_wm() reads the mark back from a file or zip, which is how a leaked copy is traced.
Used by scripts/build_release.py, scripts/stamp_release.py and the download service in core/activation_server.py.
"""
from __future__ import annotations

import hashlib
import json
import re
import secrets
import time
import zipfile
from pathlib import Path
from typing import Optional

WM_PLACEHOLDER = "PZWM:" + "#" * 20


def make_wm(customer: str) -> str:
    return hashlib.sha256((customer + secrets.token_hex(8)).encode()).hexdigest()[:20]


def patch_wm(blob: bytes, wm: str) -> bytes:
    if len(wm) != 20 or any(c not in "0123456789abcdef" for c in wm):
        raise ValueError("the mark must be 20 hex characters")
    old = WM_PLACEHOLDER.encode()
    if blob.count(old) != 1:
        raise ValueError(f"watermark placeholder found {blob.count(old)} times in the compiled module, expected 1")
    return blob.replace(old, ("PZWM:" + wm).encode())


def find_wm(blob: bytes) -> list:
    return sorted(set(m.decode() for m in re.findall(rb"PZWM:[0-9a-f]{20}", blob)))


def ledger(path: Path, customer: str, wm: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps({"customer": customer, "wm": wm, "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}) + "\n")


def _is_wm_module(name: str) -> bool:
    n = name.replace("\\", "/")
    return "/core/_wm." in n and n.endswith((".so", ".pyd"))


def stamp_zip(src: Path, out: Path, customer: str, ledger_path: Optional[Path] = None) -> str:
    """Write a copy of src with the customer's mark in it. Returns the mark."""
    wm = make_wm(customer)
    done = False
    tmp = out.with_suffix(out.suffix + ".part")
    with zipfile.ZipFile(src) as zin, zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            data = zin.read(item.filename)
            if _is_wm_module(item.filename):
                data = patch_wm(data, wm)
                done = True
            zout.writestr(item, data)
    if not done:
        tmp.unlink(missing_ok=True)
        raise ValueError("no compiled core/_wm module in this zip: was it built with scripts/build_release.py?")
    tmp.replace(out)
    if ledger_path is not None:
        ledger(ledger_path, customer, wm)
    return wm


def find_in_zip(path: Path) -> list:
    found: set = set()
    with zipfile.ZipFile(path) as z:
        for n in z.namelist():
            if _is_wm_module(n):
                found.update(find_wm(z.read(n)))
    return sorted(found)
