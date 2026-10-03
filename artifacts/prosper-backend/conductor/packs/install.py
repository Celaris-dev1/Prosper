"""Install a pack from a folder, but only after every check passes. Nothing is copied unless all of them do.

1. the manifest is valid and the files on disk hash to ``content.hash`` (not modified after the manifest was written);
2. the user's licence tier covers the pack (``store.entitled``);
3. the signature: required for any paid pack (price > 0 or a tier above free) or when ``require_signed``; a signature that is present
   must always verify (a bad signature is refused even on a free pack, because it means someone changed something);
4. the licence policy passes for the pack's own licences (``licenses.check``);
5. every pack it requires is installed at a version in range;
6. it is not a downgrade, and an identical copy is left alone.

    python -m conductor.packs install DIR [--tier pro] [--require-signed] [--pub PUBLIC.pem] [--to PACKS_DIR]
"""
from __future__ import annotations

import shutil
from pathlib import Path
from typing import Any, Dict, Optional

from . import licenses, manifest as mf, registry, signing, store


def _slug(pid: str) -> str:
    return pid.replace(".", "__")


def resolve_tier(asked: Optional[str]) -> str:
    """The licence tier the installer uses. Normally the tier of this installation's real licence. A caller (a test, a vendor machine) may
    ask for a different tier, but a release build never grants a higher one than the licence: a flag cannot buy a paid pack."""
    try:
        from core.license_verifier import current_tier
        actual = current_tier()
    except Exception:
        actual = "free"
    if asked is None:
        return actual
    try:
        from core.release import is_release
        if is_release() and store.TIERS.index(str(asked).lower()) > store.TIERS.index(actual):
            return actual
    except (ValueError, ImportError):
        return actual
    return asked


def _refuse(reason: str, **extra: Any) -> Dict[str, Any]:
    return {"ok": False, "reason": reason, **extra}


def install(src: Path, *, user_tier: Optional[str] = None, require_signed: bool = False, public_key: Optional[bytes] = None,
            dest_root: Optional[Path] = None, policy: str = "commercial") -> Dict[str, Any]:
    src = Path(src)
    if not (src / mf.MANIFEST).is_file():
        return _refuse(f"{src} has no {mf.MANIFEST}")
    m = mf.read(src)
    problems = mf.validate(m)
    if problems:
        return _refuse("invalid manifest: " + "; ".join(problems[:3]))
    actual = mf.content_hash(src)["hash"]
    if actual != (m.get("content") or {}).get("hash"):
        return _refuse("the files differ from the manifest's content hash (modified or incomplete)")
    ent = store.entitled(m, resolve_tier(user_tier))
    if not ent["ok"]:
        return _refuse(ent["reason"], stage="entitlement")
    terms = store.terms(m)
    paid = terms["price_usd"] > 0 or terms["tier"] != "free"
    if m.get("signature") or paid or require_signed:
        v = signing.verify(m, public_key, actual_hash=actual)
        if not v["ok"]:
            return _refuse("signature check failed: " + v["reason"], stage="signature")
    lic = licenses.check((m.get("license") or {}).get("assets") or [], policy)
    if not lic["ok"]:
        return _refuse("licence policy: " + "; ".join(b["reason"] for b in lic["blocked"]), stage="licence")
    have = {pid: es[0].manifest for pid, es in registry.discover().items() if not pid.startswith("?")}
    for r in m.get("requires") or []:
        dep = have.get(r["id"])
        if not dep:
            return _refuse(f"requires {r['id']}, which is not installed", stage="dependency")
        if not mf.satisfies(dep["version"], r.get("range", "*")):
            return _refuse(f"requires {r['id']} {r.get('range')}, but {dep['version']} is installed", stage="dependency")
    root = Path(dest_root) if dest_root else registry.PACKS
    dest = root / m["kind"] / _slug(m["id"])
    if (dest / mf.MANIFEST).is_file():
        cur = mf.read(dest)
        c, n = mf.parse_version(cur["version"]), mf.parse_version(m["version"])
        if (cur.get("content") or {}).get("hash") == actual and c == n:
            return {"ok": True, "id": m["id"], "version": m["version"], "path": str(dest), "unchanged": True, "warnings": lic["warnings"]}
        if n < c:
            return _refuse(f"{m['id']} {cur['version']} is installed; refusing to downgrade to {m['version']}", stage="version")
    staging = dest.with_name(f".{dest.name}.staging")
    shutil.rmtree(staging, ignore_errors=True)
    staging.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(src, staging, ignore=shutil.ignore_patterns(".git", "node_modules", "__pycache__"))
    if mf.content_hash(staging)["hash"] != actual:                      # the copy itself must be faithful
        shutil.rmtree(staging, ignore_errors=True)
        return _refuse("the copy does not match the source (disk problem?)", stage="copy")
    if dest.exists():
        shutil.rmtree(dest)
    staging.rename(dest)
    return {"ok": True, "id": m["id"], "version": m["version"], "path": str(dest), "unchanged": False, "warnings": lic["warnings"], "paid": paid}
