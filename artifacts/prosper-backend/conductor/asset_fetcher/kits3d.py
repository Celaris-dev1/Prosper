"""3D model and audio kits (Kenney, CC0) for three.js templates.

A *kit* is a whole Kenney pack: GLB models (with their shared colour-map texture) or OGG sounds. Kits are
downloaded once into ``data/asset_kits/<slug>/`` (git-ignored cache), catalogued (model size, triangle count,
animation names, tags from the file name), and a template *picks* the few files it uses, which are copied into the
template together with a ``licenses.json`` record, so the licensing engine can prove where every file came from.

    python -m conductor.asset_fetcher.kits3d fetch space-kit
    python -m conductor.asset_fetcher.kits3d list space-kit [--tag ship]
    python -m conductor.asset_fetcher.kits3d pick space-kit craft_speederA craft_racer --to DIR
"""
from __future__ import annotations

import argparse
import io
import json
import os
import re
import shutil
import sys
import zipfile
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional

from . import kenney_fetcher as kf
from .asset_gate import inspect_model

BACKEND = Path(__file__).resolve().parents[2]
PAGE = "https://kenney.nl/assets/"

# slug -> (kind, what it is, tags). All Kenney packs are CC0 (kenney.nl/support).
KITS: Dict[str, Dict[str, Any]] = {
    "space-kit":          {"kind": "models", "tags": ["space", "ship", "sci-fi", "weapon", "astronaut", "turret"]},
    "space-station-kit":  {"kind": "models", "tags": ["space", "station", "sci-fi", "interior"]},
    "platformer-kit":     {"kind": "models", "tags": ["platformer", "level", "coin", "obstacle"]},
    "racing-kit":         {"kind": "models", "tags": ["racing", "track", "car", "road"]},
    "car-kit":            {"kind": "models", "tags": ["car", "vehicle"]},
    "nature-kit":         {"kind": "models", "tags": ["nature", "tree", "rock", "terrain"]},
    "castle-kit":         {"kind": "models", "tags": ["castle", "medieval", "wall", "tower"]},
    "tower-defense-kit":  {"kind": "models", "tags": ["tower defense", "enemy", "turret", "tile"]},
    "survival-kit":       {"kind": "models", "tags": ["survival", "tool", "tent", "resource"]},
    "mini-arena":         {"kind": "models", "tags": ["arena", "character", "weapon"]},
    "mini-dungeon":       {"kind": "models", "tags": ["dungeon", "rpg", "chest", "wall"]},
    "mini-characters":    {"kind": "models", "tags": ["character", "rigged", "animated"]},
    "hexagon-kit":        {"kind": "models", "tags": ["hex", "strategy", "tile", "city"]},
    "city-kit-roads":     {"kind": "models", "tags": ["city", "road"]},
    "pirate-kit":         {"kind": "models", "tags": ["pirate", "ship", "boat", "island", "cannon", "harbour", "water"]},
    "graveyard-kit":      {"kind": "models", "tags": ["graveyard", "crypt", "horror", "tomb", "fence", "ruins"]},
    "city-kit-commercial": {"kind": "models", "tags": ["city", "building", "skyscraper", "shop"]},
    "city-kit-suburban":  {"kind": "models", "tags": ["city", "house", "suburban", "town"]},
    "furniture-kit":      {"kind": "models", "tags": ["furniture", "interior", "room", "table", "chair"]},
    "food-kit":           {"kind": "models", "tags": ["food", "cooking", "kitchen", "fruit"]},
    "blocky-characters":  {"kind": "models", "tags": ["character", "blocky", "rigged", "animated", "npc"]},
    "fantasy-town-kit":   {"kind": "models", "tags": ["fantasy", "town", "medieval", "building", "village"]},
    "train-kit":          {"kind": "models", "tags": ["train", "rail", "station", "vehicle"]},
    "holiday-kit":        {"kind": "models", "tags": ["holiday", "snow", "winter", "tree", "gift"]},
    "modular-dungeon-kit": {"kind": "models", "tags": ["dungeon", "modular", "wall", "floor", "door"]},
    "prototype-textures": {"kind": "textures", "tags": ["texture", "prototype", "grid"]},
    "tiny-town":          {"kind": "textures", "tags": ["2d", "town", "building", "tilemap", "pixel"]},
    "tiny-dungeon":       {"kind": "textures", "tags": ["2d", "dungeon", "hero", "monster", "tilemap", "pixel"]},
    "ui-pack":            {"kind": "textures", "tags": ["2d", "ui", "button", "panel"]},
    "pixel-platformer":   {"kind": "textures", "tags": ["2d", "platformer", "pixel", "tilemap", "character"]},
    "top-down-shooter":   {"kind": "textures", "tags": ["2d", "top down", "shooter", "survivor", "character"]},
    "game-icons":         {"kind": "textures", "tags": ["2d", "icon", "ui"]},
    "particle-pack":      {"kind": "textures", "tags": ["2d", "particle", "effect", "smoke", "spark"]},
    "impact-sounds":      {"kind": "audio", "tags": ["impact", "hit", "metal", "wood", "footstep"]},
    "interface-sounds":   {"kind": "audio", "tags": ["ui", "click", "select", "confirm"]},
    "sci-fi-sounds":      {"kind": "audio", "tags": ["sci-fi", "laser", "engine", "explosion", "force field"]},
    "rpg-audio":          {"kind": "audio", "tags": ["rpg", "sword", "coin", "door", "cloth"]},
    "digital-audio":      {"kind": "audio", "tags": ["digital", "arcade", "powerup", "zap"]},
    "ui-audio":           {"kind": "audio", "tags": ["ui", "click", "switch"]},
    "music-jingles":      {"kind": "audio", "tags": ["music", "jingle", "win", "lose"]},
    "kenney-fonts":       {"kind": "fonts", "tags": ["font", "ttf", "pixel", "blocky", "future"]},
}

MODEL_EXT = {".glb"}
AUDIO_EXT = {".ogg"}
TEXTURE_EXT = {".png", ".jpg"}
FONT_EXT = {".ttf", ".otf"}


def cache_dir() -> Path:
    return Path(os.getenv("PROSPER_ASSET_KITS_DIR") or BACKEND / "data" / "asset_kits")


def kit_dir(slug: str) -> Path:
    return cache_dir() / slug


def _download(slug: str) -> bytes:
    html = kf.fetch_pack_page(PAGE + slug)
    url = kf.extract_download_url(html or "")
    if not url:
        raise RuntimeError(f"{slug}: no download link on {PAGE}{slug}")
    data = kf.download_zip(url)
    if not data:
        raise RuntimeError(f"{slug}: download failed ({url})")
    return data


def _keep(name: str, kind: str) -> bool:
    low = name.lower()
    if low.endswith("/") or "__macosx" in low or "/preview" in low or low.startswith("sample") or "/samples/" in low:
        return False
    ext = Path(low).suffix
    if kind == "models":
        if ext in MODEL_EXT:
            return True
        # the colour map the .glb files share (Textures/colormap.png), but not preview renders
        return ext in TEXTURE_EXT and "/textures/" in low
    if kind == "audio":
        return ext in AUDIO_EXT
    if kind == "textures":
        return ext in TEXTURE_EXT
    if kind == "fonts":
        return ext in FONT_EXT
    return False


def fetch_kit(slug: str, data: Optional[bytes] = None, force: bool = False) -> Path:
    """Download (or take ``data``) and extract a kit into the cache. Idempotent. Returns the kit folder."""
    if slug not in KITS:
        raise KeyError(f"unknown kit {slug!r}; known: {', '.join(sorted(KITS))}")
    dest = kit_dir(slug)
    if (dest / "kit.json").is_file() and not force:
        return dest
    data = data or _download(slug)
    kind = KITS[slug]["kind"]
    shutil.rmtree(dest, ignore_errors=True)
    dest.mkdir(parents=True)
    license_text = ""
    names: List[str] = []
    with zipfile.ZipFile(io.BytesIO(data)) as zf:
        for info in zf.infolist():
            base = Path(info.filename).name
            if re.match(r"^licen[sc]e(\.txt)?$", base, re.I):
                license_text = zf.read(info).decode("utf-8", "replace")
                continue
            if info.is_dir() or not _keep(info.filename, kind):
                continue
            # flatten: models/<name>.glb, audio/<name>.ogg, textures/<name>; the glTF format folder is the one used
            low = info.filename.lower()
            if kind == "models" and low.endswith(".glb") and "gltf" not in low and "glb" not in low:
                continue                                    # keep one format (GLB) not OBJ/FBX duplicates
            sub = {"models": "models", "audio": "audio", "textures": "textures", "fonts": "fonts"}[kind]
            if kind == "models" and Path(low).suffix in TEXTURE_EXT:
                sub = "models/Textures"
            target = dest / sub / base
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(zf.read(info))
            names.append(f"{sub}/{base}")
    if not license_text:
        raise RuntimeError(f"{slug}: the archive has no License file; refusing to use it")
    if not re.search(r"CC0|creative commons zero|public domain", license_text, re.I):
        raise RuntimeError(f"{slug}: License file does not say CC0:\n{license_text[:300]}")
    (dest / "LICENSE.txt").write_text(license_text, encoding="utf-8")
    meta = {"slug": slug, "kind": kind, "license": "CC0-1.0", "source": PAGE + slug, "attribution": "Kenney (www.kenney.nl)",
            "tags": KITS[slug]["tags"], "files": sorted(names)}
    (dest / "kit.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    return dest


def _png_size(p: Path) -> Optional[List[int]]:
    """[width, height] from the PNG header (None when it is not a PNG)."""
    import struct
    with open(p, "rb") as f:
        head = f.read(24)
    return list(struct.unpack(">II", head[16:24])) if head[:8] == b"\x89PNG\r\n\x1a\n" else None


def _tags_of(name: str) -> List[str]:
    return [t for t in re.split(r"[_\-\s.]+|(?<=[a-z])(?=[A-Z])|(?<=\D)(?=\d)", Path(name).stem) if t]


def catalog(slug: str, tag: Optional[str] = None, inspect: bool = True) -> List[Dict[str, Any]]:
    """Every file in a kit with name, tags and (models) size/triangles/animations."""
    d = fetch_kit(slug)
    meta = json.loads((d / "kit.json").read_text(encoding="utf-8"))
    out: List[Dict[str, Any]] = []
    for rel in meta["files"]:
        p = d / rel
        ext = p.suffix.lower()
        if ext not in (MODEL_EXT | AUDIO_EXT | FONT_EXT) and not (meta["kind"] == "textures" and ext in TEXTURE_EXT):
            continue
        if p.stem.lower() == "preview":
            continue
        row = {"name": p.stem, "file": rel, "tags": [t.lower() for t in _tags_of(p.name)], "bytes": p.stat().st_size}
        if ext == ".png":
            row.update(size=_png_size(p))
        if inspect and p.suffix.lower() in MODEL_EXT:
            i = inspect_model(p)
            row.update(size=i.get("size"), triangles=i.get("triangles"), animations=i.get("animations"), problems=i["problems"])
        out.append(row)
    if tag:
        out = [r for r in out if tag.lower() in r["name"].lower() or tag.lower() in r["tags"]]
    return out


def retarget_glb_image(glb: Path, old_uri: str, new_uri: str) -> bool:
    """Rewrite an image uri inside a binary glTF's JSON chunk (padded back to 4 bytes). Returns True if changed."""
    import struct
    b = Path(glb).read_bytes()
    if b[:4] != b"glTF":
        return False
    n = struct.unpack("<I", b[12:16])[0]
    j = json.loads(b[20:20 + n])
    hit = False
    for im in j.get("images", []):
        if im.get("uri") == old_uri:
            im["uri"] = new_uri
            hit = True
    if not hit:
        return False
    js = json.dumps(j, separators=(",", ":")).encode()
    js += b" " * (-len(js) % 4)
    rest = b[20 + n:]
    out = b[:8] + struct.pack("<I", 12 + 8 + len(js) + len(rest)) + struct.pack("<I", len(js)) + b"JSON" + js + rest
    Path(glb).write_bytes(out)
    return True


def pick(slug: str, names: Iterable[str], dest: Path, subdir: str = "assets3d") -> Dict[str, Any]:
    """Copy the named files of a kit into ``dest/<subdir>/`` (models also bring the shared Textures folder) and write
    ``dest/<subdir>/licenses.json`` so the licensing engine covers them. Returns {"copied": [...], "missing": [...]}."""
    d = fetch_kit(slug)
    meta = json.loads((d / "kit.json").read_text(encoding="utf-8"))
    dest = Path(dest)
    out = dest / subdir
    out.mkdir(parents=True, exist_ok=True)
    by_stem = {Path(f).stem: f for f in meta["files"]}
    copied, missing, in_out = [], [], []          # in_out: the same files relative to the picked folder (what licenses.json lists)
    for n in names:
        rel = by_stem.get(n) or by_stem.get(Path(n).stem)
        if not rel:
            missing.append(n)
            continue
        t = out / Path(rel).name
        shutil.copyfile(d / rel, t)
        copied.append(t.relative_to(dest).as_posix())
        in_out.append(t.name)
    if meta["kind"] == "models" and copied and (d / "models" / "Textures").is_dir():
        (out / "Textures").mkdir(exist_ok=True)
        glbs = [out / n for n in in_out if n.lower().endswith(".glb")]
        for tex in (d / "models" / "Textures").iterdir():
            t = out / "Textures" / tex.name
            if t.is_file() and t.read_bytes() != tex.read_bytes():
                # another kit already put a different file here (every Kenney kit names its atlas colormap.png):
                # keep both, and point this kit's models at its own copy, or they sample the other kit's colours
                t = out / "Textures" / f"{slug}-{tex.name}"
                for g in glbs:
                    retarget_glb_image(g, f"Textures/{tex.name}", f"Textures/{t.name}")
                in_out.append(f"Textures/{t.name}")
            shutil.copyfile(tex, t)
        copied.append(f"{subdir}/Textures/*")
        in_out.append("Textures/*")
    lic_p = out / "licenses.json"
    cur = json.loads(lic_p.read_text(encoding="utf-8")) if lic_p.is_file() else {"records": []}
    # the record names exactly the files picked from this kit (a file added later is not covered by it)
    # paths are relative to licenses.json itself (the picked folder), so the record still matches when the template
    # is nested under a unit directory
    covered = in_out + [f"LICENSE-{slug}.txt"]       # not sliced from `copied`: a subdir of "." made that cut two characters off every name
    prior = next((r for r in cur["records"] if r.get("pack") == f"Kenney {slug.replace('-', ' ').title()}"), None)
    if prior:
        covered = sorted(set(prior["paths"]) | set(covered))
    rec = {"paths": covered, "license": "CC0", "pack": f"Kenney {slug.replace('-', ' ').title()}",
           "attribution": meta["attribution"], "source": meta["source"], "confidence": "proven",
           "evidence": f"Archive License.txt ({PAGE}{slug}) states CC0; stored as {kit_dir(slug).name}/LICENSE.txt in the kit cache"}
    cur["records"] = [r for r in cur["records"] if r.get("pack") != rec["pack"]] + [rec]
    lic_p.write_text(json.dumps(cur, indent=2) + "\n", encoding="utf-8")
    shutil.copyfile(d / "LICENSE.txt", out / f"LICENSE-{slug}.txt")
    return {"copied": copied, "missing": missing}


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m conductor.asset_fetcher.kits3d")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("fetch"); p.add_argument("slug", nargs="+")
    p = sub.add_parser("list"); p.add_argument("slug"); p.add_argument("--tag")
    p = sub.add_parser("pick"); p.add_argument("slug"); p.add_argument("names", nargs="+"); p.add_argument("--to", required=True); p.add_argument("--subdir", default="")
    p = sub.add_parser("summary", help="write a markdown catalogue of every kit (fetches any that are missing)"); p.add_argument("--out", default="")
    a = ap.parse_args(argv)
    if a.cmd == "summary":
        rows = ["# Asset kits", "", "Whole Kenney packs (all CC0-1.0, https://kenney.nl/support). A template picks the few files it uses with",
                "`python -m conductor.asset_fetcher.kits3d pick <slug> <names...> --to DIR`; the picked files carry a licence record.", "",
                "| kit | kind | files | what is in it |", "|---|---|---|---|"]
        for slug, meta in KITS.items():
            c = catalog(slug, inspect=False)
            rows.append(f"| [{slug}]({PAGE}{slug}) | {meta['kind']} | {len(c)} | {', '.join(meta['tags'])} |")
        text = "\n".join(rows) + "\n\n_Generated by `python -m conductor.asset_fetcher.kits3d summary`; do not edit by hand._\n"
        Path(a.out).write_text(text, encoding="utf-8") if a.out else print(text)
        return 0
    if a.cmd == "fetch":
        for s in a.slug:
            d = fetch_kit(s)
            print(f"{s}: {len(json.loads((d / 'kit.json').read_text())['files'])} files in {d}")
    elif a.cmd == "list":
        for r in catalog(a.slug, a.tag):
            extra = f" size={r.get('size')} tris={r.get('triangles')} anim={len(r.get('animations') or [])}" if "triangles" in r else ""
            print(f"{r['name']:34s}{extra}")
    elif a.cmd == "pick":
        kind = KITS.get(a.slug, {}).get("kind", "models")
        print(pick(a.slug, a.names, Path(a.to), a.subdir or {"audio": "audio", "fonts": "fonts"}.get(kind, "assets3d")))
    return 0


if __name__ == "__main__":
    sys.exit(main())
