"""Packs the user adds themselves: a template, an add-on, an asset set or a skill, uploaded as one zip.

A user pack lives under the user's own folder (``PROSPER_USER_PACKS_DIR``, default ``<data>/user_packs/<kind>/<slug>/``), never inside
Prosper's own pack folders, so an upload can never replace a built-in pack. Its id always starts with ``user.``.

The zip is treated as untrusted input. Nothing is written outside the staging folder until every check passes:
  - size limits (archive, file count, one file, unpacked total);
  - no absolute paths, ``..`` segments, symlinks or hidden files;
  - only file types a game needs (code, data, text, images, audio, fonts, 3D models); scripts and binaries are refused;
  - the manifest (``pack.json``, or one made from the fields given at upload) must validate, and the declared licences must pass the
    licence policy.

Prosper uses a user pack as reference material when it builds a game (see ``reference_index``) and lists it next to the built-in packs.

    import_archive(data, name=..., kind=..., engine=..., summary=..., tags=[...], license_spdx="CC0-1.0")
    listing() / remove(pack_id) / user_root()
"""
from __future__ import annotations

import io
import json
import os
import re
import shutil
import stat
import tempfile
import time
import zipfile
from pathlib import Path, PurePosixPath
from typing import Any, Dict, List, Optional

from . import licenses, manifest as mf

USER_KINDS = ("template", "addon", "asset", "skill")
MAX_ARCHIVE_BYTES = int(os.getenv("PROSPER_USER_PACK_MAX_MB", "50")) * 1024 * 1024
MAX_UNPACKED_BYTES = 4 * MAX_ARCHIVE_BYTES
MAX_FILE_BYTES = 25 * 1024 * 1024
MAX_FILES = 3000

ALLOWED_SUFFIXES = {
    ".js", ".mjs", ".ts", ".json", ".html", ".css", ".md", ".txt", ".yaml", ".yml", ".csv", ".atlas", ".glsl", ".frag", ".vert",
    ".png", ".jpg", ".jpeg", ".webp", ".gif", ".svg", ".ico",
    ".ogg", ".mp3", ".wav", ".m4a",
    ".ttf", ".otf", ".woff", ".woff2",
    ".glb", ".gltf", ".bin", ".obj", ".mtl", ".fbx",
}
_SLUG_RE = re.compile(r"[^a-z0-9]+")


def user_root() -> Path:
    override = os.getenv("PROSPER_USER_PACKS_DIR")
    if override:
        return Path(override)
    data = os.getenv("PROSPER_DATA_DIR")
    if not data:
        from . import registry
        data = str(registry.BACKEND / "data")
    return Path(data) / "user_packs"


def _slug(s: str) -> str:
    return _SLUG_RE.sub("-", (s or "").lower()).strip("-")[:48]


def _refuse(reason: str, **extra: Any) -> Dict[str, Any]:
    return {"ok": False, "reason": reason, **extra}


def _bad_member(info: zipfile.ZipInfo) -> Optional[str]:
    name = info.filename
    p = PurePosixPath(name)
    if p.is_absolute() or name.startswith(("/", "\\")) or re.match(r"^[A-Za-z]:", name):
        return f"{name}: absolute path"
    if ".." in p.parts or "\\" in name:
        return f"{name}: path escapes the pack"
    if stat.S_ISLNK(info.external_attr >> 16):
        return f"{name}: symbolic links are not allowed"
    return None


def _safe_extract(data: bytes, dest: Path) -> Optional[str]:
    """Unpack into dest, or return why not. Hidden files and __MACOSX are skipped, not refused."""
    if len(data) > MAX_ARCHIVE_BYTES:
        return f"the zip is larger than {MAX_ARCHIVE_BYTES // (1024 * 1024)} MB"
    try:
        zf = zipfile.ZipFile(io.BytesIO(data))
    except zipfile.BadZipFile:
        return "that is not a valid zip file"
    infos = [i for i in zf.infolist() if not i.is_dir()]
    if len(infos) > MAX_FILES:
        return f"more than {MAX_FILES} files"
    total = 0
    plan = []
    for info in infos:
        why = _bad_member(info)
        if why:
            return why
        parts = PurePosixPath(info.filename).parts
        if parts[0] == "__MACOSX" or any(x.startswith(".") for x in parts):
            continue
        if info.file_size > MAX_FILE_BYTES:
            return f"{info.filename}: larger than {MAX_FILE_BYTES // (1024 * 1024)} MB"
        suffix = PurePosixPath(info.filename).suffix.lower()
        if suffix not in ALLOWED_SUFFIXES:
            return f"{info.filename}: file type {suffix or '(none)'} is not allowed in a pack"
        total += info.file_size
        if total > MAX_UNPACKED_BYTES:
            return "the unpacked size is too large"
        plan.append(info)
    if not plan:
        return "the zip has no usable files"
    for info in plan:
        target = dest / PurePosixPath(info.filename)
        target.parent.mkdir(parents=True, exist_ok=True)
        with zf.open(info) as src, open(target, "wb") as out:
            shutil.copyfileobj(src, out)
    return None


def _content_root(staging: Path) -> Path:
    """A zip often holds one top-level folder; use it when pack.json is not at the top."""
    if (staging / mf.MANIFEST).is_file():
        return staging
    kids = [p for p in staging.iterdir() if not p.name.startswith(".")]
    if len(kids) == 1 and kids[0].is_dir():
        return kids[0]
    return staging


def _unique_id(base: str) -> str:
    have = {e.name for kind in USER_KINDS for e in (user_root() / kind).glob("*")} if user_root().is_dir() else set()
    slug = base
    n = 2
    while slug in have:
        slug = f"{base}-{n}"
        n += 1
    return slug


def import_archive(data: bytes, *, name: str = "", kind: str = "", engine: str = "", summary: str = "", family: str = "",
                   tags: Optional[List[str]] = None, license_spdx: str = "", policy: str = "commercial",
                   replace: str = "") -> Dict[str, Any]:
    """Validate and store one uploaded zip. Returns {"ok": True, "id", "path", "warnings"} or {"ok": False, "reason"}."""
    tmp = Path(tempfile.mkdtemp(prefix="prosper-userpack-"))
    try:
        why = _safe_extract(data, tmp)
        if why:
            return _refuse(why)
        root = _content_root(tmp)
        given: Dict[str, Any] = {}
        if (root / mf.MANIFEST).is_file():
            try:
                given = mf.read(root)
            except Exception as e:
                return _refuse(f"pack.json is not readable: {e}")
        kind = (kind or given.get("kind") or "").strip().lower()
        if kind not in USER_KINDS:
            return _refuse(f"kind must be one of {', '.join(USER_KINDS)}")
        title = (name or given.get("name") or "").strip()
        if not title:
            return _refuse("give the pack a name")
        base = _slug(title)
        if not base:
            return _refuse("the name needs letters or digits")
        if replace:
            slug = replace.replace("user.", "", 1)
            if not (user_root() / kind / slug / mf.MANIFEST).is_file():
                return _refuse(f"nothing to replace: {replace}")
        else:
            slug = _unique_id(base)
        tag_list = [str(t).strip().lower() for t in (tags if tags is not None else given.get("tags") or []) if str(t).strip()][:20]
        assets = list((given.get("license") or {}).get("assets") or [])
        if license_spdx.strip():
            assets = [license_spdx.strip()]
        lic = licenses.check(assets, policy) if assets else {"ok": True, "blocked": [], "warnings": []}
        if not lic["ok"]:
            return _refuse("licence policy: " + "; ".join(b["reason"] for b in lic["blocked"]))
        warnings = list(lic.get("warnings") or [])
        if not assets:
            warnings.append("no licence declared: you are responsible for having the right to use these files")
        m = mf.new_manifest(
            id=f"user.{slug}", name=title, kind=kind, version=str(given.get("version") or "1.0.0"),
            engine=(engine or given.get("engine") or "any").strip().lower(), family=family or given.get("family") or "",
            scale=given.get("scale") or "", summary=(summary or given.get("summary") or "")[:300],
            requires=[], provides=list(given.get("provides") or []), needs=[], knobs=list(given.get("knobs") or []),
            license={"code": "LicenseRef-User", "assets": assets}, source={"origin": "external", "ref": "user-upload"},
        )
        m["tags"] = tag_list
        m["added_at"] = int(time.time())
        problems = mf.validate(m)
        if problems:
            return _refuse("invalid pack: " + "; ".join(problems[:3]))
        m["content"] = mf.content_hash(root)
        if not m["content"]["files"]:
            return _refuse("the pack has no files")
        dest = user_root() / kind / slug
        staging = dest.with_name(f".{dest.name}.staging")
        shutil.rmtree(staging, ignore_errors=True)
        staging.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(root, staging, ignore=shutil.ignore_patterns(".*", "__MACOSX", mf.MANIFEST))
        mf.write(staging, m)
        if dest.exists():
            shutil.rmtree(dest)
        staging.rename(dest)
        try:
            from . import reference_index
            reference_index.reset_cache()
        except Exception:
            pass
        return {"ok": True, "id": m["id"], "kind": kind, "path": str(dest), "files": m["content"]["files"], "warnings": warnings}
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


# ── settings: what Prosper may use ───────────────────────────────────────

def _settings_path() -> Path:
    return user_root() / "settings.json"


def get_settings() -> Dict[str, Any]:
    """{"use_in_builds": bool, "start_from_templates": bool, "disabled": [ids], "start_off": [ids]}.
    use_in_builds: user packs are shown to builds as references. start_from_templates: a user template that fits the brief may be
    the starting point of a template-first build. disabled / start_off turn one pack off for either use."""
    out: Dict[str, Any] = {"use_in_builds": True, "start_from_templates": True, "disabled": [], "start_off": []}
    try:
        out.update(json.loads(_settings_path().read_text()))
    except (OSError, ValueError):
        pass
    if os.getenv("PROSPER_USER_PACKS", "") == "0":
        out["use_in_builds"] = False
    return out


def set_settings(**changes: Any) -> Dict[str, Any]:
    cur = get_settings()
    for k in ("use_in_builds", "start_from_templates"):
        if k in changes and changes[k] is not None:
            cur[k] = bool(changes[k])
    for k in ("disabled", "start_off"):
        if k in changes and changes[k] is not None:
            cur[k] = sorted({str(x) for x in changes[k]})
    _settings_path().parent.mkdir(parents=True, exist_ok=True)
    _settings_path().write_text(json.dumps({k: cur[k] for k in ("use_in_builds", "start_from_templates", "disabled", "start_off")}, indent=2))
    try:
        from . import reference_index
        reference_index.reset_cache()
    except Exception:
        pass
    return get_settings()


def set_pack(pack_id: str, *, enabled: Optional[bool] = None, start: Optional[bool] = None) -> bool:
    """Turn one pack on or off for references (enabled) and for being a build's starting point (start)."""
    if not any(p["id"] == pack_id for p in listing()):
        return False
    cur = get_settings()
    dis, off = set(cur["disabled"]), set(cur["start_off"])
    if enabled is not None:
        (dis.discard if enabled else dis.add)(pack_id)
    if start is not None:
        (off.discard if start else off.add)(pack_id)
    set_settings(disabled=dis, start_off=off)
    return True


def is_active(pack_id: str) -> bool:
    st = get_settings()
    return st["use_in_builds"] and pack_id not in st["disabled"]


def start_templates(engine: str) -> List[Dict[str, Any]]:
    """User templates (a whole game with an index.html) that may start a template-first build for this engine."""
    st = get_settings()
    if not (st["use_in_builds"] and st["start_from_templates"]):
        return []
    out = []
    for p in listing():
        if p["kind"] != "template" or p["id"] in st["disabled"] or p["id"] in st["start_off"]:
            continue
        if p["engine"] not in ("any", engine):
            continue
        d = user_root() / "template" / p["id"][len("user."):]
        if (d / "index.html").is_file() or (d / "units" / "index.html").is_file():
            out.append({**p, "path": d})
    return out


def listing() -> List[Dict[str, Any]]:
    out: List[Dict[str, Any]] = []
    root = user_root()
    for kind in USER_KINDS:
        for d in sorted((root / kind).glob("*")) if (root / kind).is_dir() else []:
            if d.name.startswith(".") or not (d / mf.MANIFEST).is_file():
                continue
            try:
                m = mf.read(d)
            except Exception:
                continue
            out.append({"id": m["id"], "name": m.get("name"), "kind": m.get("kind"), "engine": m.get("engine"),
                        "summary": m.get("summary", ""), "tags": m.get("tags", []), "files": (m.get("content") or {}).get("files", 0),
                        "bytes": (m.get("content") or {}).get("bytes", 0), "license": (m.get("license") or {}).get("assets", []),
                        "added_at": m.get("added_at", 0), "knobs": m.get("knobs", [])})
    return out


def remove(pack_id: str) -> bool:
    if not pack_id.startswith("user."):
        return False
    slug = pack_id[len("user."):]
    for kind in USER_KINDS:
        d = user_root() / kind / slug
        if (d / mf.MANIFEST).is_file():
            shutil.rmtree(d)
            try:
                from . import reference_index
                reference_index.reset_cache()
            except Exception:
                pass
            return True
    return False
