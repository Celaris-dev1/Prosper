"""
Kenney Fetcher - Tier 1a

Fetches assets from kenney.nl asset packs.
All Kenney assets are CC0 licensed.
"""

import re
import time
import requests
import io
import zipfile
from pathlib import Path
from typing import Optional, List, Tuple

from .asset_result import AssetResult
from .kenney_index import KENNEY_INDEX
from .asset_cache import AssetCache


# Configuration
KENNEY_BASE_URL = "https://kenney.nl/assets"
USER_AGENT = "Prosper/1.0 Asset Router (game builder; contact: prosper@example.com)"
REQUEST_DELAY = 0.5  # 500ms between requests
DOWNLOAD_DIR = Path("assets/downloaded")


def fetch_kenney_asset(entity_id: str, keywords: List[str], asset_type: str) -> Optional[AssetResult]:
    """
    Main entry point for Kenney fetcher.

    Args:
        entity_id: The entity ID this asset is for
        keywords: List of keywords describing the asset
        asset_type: Type of asset ("2D", "3D", etc.)

    Returns:
        AssetResult if successful, None if no suitable asset found
    """
    # Check cache first
    cache = AssetCache()
    cached_result = cache.get(entity_id, f"{KENNEY_BASE_URL}/kenney")
    if cached_result:
        return cached_result

    # Find pack slug from keywords (type-aware so 3D models resolve to packs
    # that actually ship GLB/OBJ meshes — ships, characters, weapons)
    pack_slug = find_pack_slug(keywords, asset_type=asset_type)
    if not pack_slug:
        return None

    # Fetch the pack page
    pack_page_url = f"{KENNEY_BASE_URL}/{pack_slug}"
    pack_html = fetch_pack_page(pack_page_url)
    if not pack_html:
        return None

    # Extract download URL
    download_url = extract_download_url(pack_html)
    if not download_url:
        return None

    # Download and process ZIP
    zip_data = download_zip(download_url)
    if not zip_data:
        return None

    # Find best matching file in ZIP (image for sprite/2D, mesh for model/3D,
    # audio for sfx/music)
    best_file_data, best_filename = find_best_file_in_zip(
        zip_data, keywords,
        is_model=("3d" in asset_type.lower() or asset_type.lower() in ("model", "3d")),
        asset_type=asset_type,
    )
    if not best_file_data:
        return None

    # Save file
    output_path = save_asset_file(entity_id, best_filename, best_file_data)
    if not output_path:
        return None

    # Create result
    result = AssetResult(
        entity_id=entity_id,
        file_path=output_path,
        license="CC0",
        attribution="",
        source_url=pack_page_url,
        pack_name=pack_slug.replace("-", " ").title(),
        tier_used=1
    )

    # Cache the result
    cache.set(result)

    return result


def find_pack_slug(keywords: List[str], asset_type: str = "") -> Optional[str]:
    """
    Find Kenney pack slug from keywords.

    asset_type ("model"/"3d") selects the 3D pack index first so a requested
    ship/character/weapon mesh resolves to a pack that ships GLB/OBJ meshes
    (space-kit, blaster-kit, modular-characters) instead of a 2D-pack that
    happens to share the keyword.
    """
    from .kenney_index import KENNEY_INDEX_3D, KENNEY_INDEX, KENNEY_INDEX_AUDIO
    at = asset_type.lower()
    is_model = ("3d" in at or at in ("model", "3d", "3d model", "3d_model"))
    is_audio = at in ("sfx", "music", "sound", "audio")

    if is_audio:
        # Audio first: audio phrases like "space ambient music" contain keywords
        # (space) that would otherwise wrongly route to the 3D space pack.
        # Word-boundary match (regex) so "laser fire sound" hits "laser"/"sound"
        # even when followed by punctuation or plural forms.
        for keyword in keywords:
            kw = keyword.lower()
            for term, slug in KENNEY_INDEX_AUDIO.items():
                if re.search(rf"\b{re.escape(term)}\b", kw) or term in kw:
                    return slug
        return KENNEY_INDEX_AUDIO.get("music")

    index = KENNEY_INDEX_3D if is_model else KENNEY_INDEX
    # Exact keyword hit first (most specific).
    for keyword in keywords:
        keyword_lower = keyword.lower().strip()
        if keyword_lower in index:
            return index[keyword_lower]
    # Substring hit: the hint name / prompt may be a phrase like
    # "player spaceship model" or "enemy char"; if any index term appears as a
    # whole word inside the keyword, use it. This is what makes design-driven
    # prompts ("hero ship", "laser weapon") resolve to the right pack even when
    # the exact phrase isn't an index key. Word-boundary (regex) so "ship,"
    # "ships", "spaceship" all still hit "ship" but "category" does not hit
    # "cat".
    for keyword in keywords:
        kw = keyword.lower()
        for term, slug in index.items():
            if re.search(rf"\b{re.escape(term)}\b", kw) or kw == term:
                return slug
    return None


def fetch_pack_page(url: str) -> Optional[str]:
    """Fetch Kenney pack page HTML"""
    try:
        headers = {"User-Agent": USER_AGENT}
        response = requests.get(url, headers=headers, timeout=15)
        response.raise_for_status()
        time.sleep(REQUEST_DELAY)  # Politeness delay
        return response.text
    except Exception as e:
        print(f"❌ Failed to fetch pack page {url}: {e}")
        return None


def extract_download_url(html: str) -> Optional[str]:
    """Extract ZIP download URL from pack page HTML"""
    try:
        # New Kenney site structure - download URL is in a data attribute or JavaScript
        # Pattern 1: Direct .zip link (old structure)
        pattern1 = r'https://kenney\.nl/assets/[^\s"\']+?\.zip'
        match = re.search(pattern1, html)
        if match:
            return match.group(0)

        # Pattern 2: New media/pages structure
        # Found in: <a id='donate-text' href='https://kenney.nl/media/pages/assets/modular-space-kit/8261428a47-1771146076/kenney_modular-space-kit_1.0.zip'
        # NOTE: hrefs are single-quoted, so the content class excludes BOTH quotes
        # and is non-greedy — a greedy [^\"]+ eats 1k+ chars to the last .zip on
        # the page (breaks tag:... pages that contain another zip reference).
        pattern2 = r'https://kenney\.nl/media/pages/assets/[^\s"\']+?\.zip'
        match = re.search(pattern2, html)
        if match:
            return match.group(0)

        # Pattern 3: Download button with data attribute
        pattern3 = r'data-download-url="([^"]+\.zip)"'
        match = re.search(pattern3, html)
        if match:
            return match.group(1)

        return None
    except Exception as e:
        print(f"❌ Failed to extract download URL: {e}")
        return None


def download_zip(url: str) -> Optional[bytes]:
    """Download ZIP file from URL"""
    try:
        headers = {"User-Agent": USER_AGENT}
        response = requests.get(url, headers=headers, stream=True, timeout=(10, 30))
        response.raise_for_status()

        # Stream into memory
        zip_data = io.BytesIO()
        for chunk in response.iter_content(chunk_size=8192):
            zip_data.write(chunk)

        time.sleep(REQUEST_DELAY)  # Politeness delay
        return zip_data.getvalue()
    except Exception as e:
        print(f"❌ Failed to download ZIP from {url}: {e}")
        return None


def find_best_file_in_zip(zip_data: bytes, keywords: List[str],
                          is_model: bool = False,
                          asset_type: str = "") -> Tuple[Optional[bytes], Optional[str]]:
    """Find best matching file in ZIP based on keyword scoring.

    is_model=True selects a 3D mesh (.glb/.obj/.fbx) instead of an image.
    asset_type=("sfx"/"music"/"audio") selects an audio file (.ogg/.mp3/.wav);
    Kenney packs (e.g. desert-shooter-pack) ship 40+ CC0 OGG music/sfx tracks.
    """
    try:
        with zipfile.ZipFile(io.BytesIO(zip_data)) as zip_file:
            is_audio = asset_type.lower() in ("sfx", "sound", "audio", "music")
            if is_audio:
                # ── Audio path ───────────────────────────────────────────
                audio_types = ('.ogg', '.mp3', '.wav', '.aiff', '.flac')
                audio_files = [f for f in zip_file.namelist()
                               if f.lower().endswith(audio_types)]
                if not audio_files:
                    return None, None
                # Score by keyword, prefer OGG (small, web-friendly), then mp3.
                scored = []
                for name in audio_files:
                    low = name.lower()
                    score = score_filename(name, keywords) * 10
                    if low.endswith('.ogg'):
                        score += 3
                    elif low.endswith('.mp3'):
                        score += 2
                    elif low.endswith('.wav'):
                        score += 1
                    info = zip_file.getinfo(name)
                    size = info.file_size
                    if 20000 <= size <= 800000:  # 20KB–800KB = real loop/effect
                        score += 2
                    elif size > 3000000:
                        score -= 2
                    scored.append((score, name, size))
                scored.sort(key=lambda x: (-x[0], x[2]))
                with zip_file.open(scored[0][1]) as f:
                    return f.read(), scored[0][1]

            if is_model:
                # 3D formats in preference order (GLB is game-ready)
                mesh_types = ('.glb', '.obj', '.fbx')
                meshes = []
                for name in zip_file.namelist():
                    low = name.lower()
                    if low.endswith(mesh_types) and not low.endswith(('.mtl',)):
                        meshes.append(name)
                if not meshes:
                    return None, None

                # Score by keyword match first, then GLB (game-ready) over
                # OBJ/FBX, then preferred size band. Mesh pick favors real
                # geometry: keyword hits win, otherwise a medium-size mesh
                # (10KB–60KB, actual built objects) over tiny stubs or huge
                # 300KB+ rooms.
                scored = []
                for name in meshes:
                    score = score_filename(name, keywords) * 10
                    low = name.lower()
                    # Favor vehicle/craft/character-like names when the pack is
                    # a model pack but GLB names don't contain the keyword
                    # (space-kit ships are craft_*.glb). Do NOT boost static
                    # props (walls/corridor/furniture) for a ship request.
                    if any(k in low for k in ("craft", "ship", "vehicle", "tank",
                                              "car", "character", "char")):
                        score += 2
                    # Prefer a mesh whose NAME matches a keyword word (craft,
                    # ship, fighter, asteroid) so distinct ship requests get
                    # DIFFERENT files instead of always the first craft_*.glb.
                    # Tokens: "enemy_fighter" -> "enemy","fighter" -> match
                    # names containing "fighter"/"craft"/"ship".
                    for kw in keywords:
                        for w in re.sub(r"[_\-]+", " ", kw).split():
                            if re.search(rf"\b{re.escape(w)}\b", low.replace("_", " ")):
                                score += 3
                                break
                    if any(k in low for k in ("wall", "corridor", "floor",
                                              "furniture", "prop")):
                        score -= 2
                    if low.endswith('.glb'):
                        score += 3
                    elif low.endswith('.obj'):
                        score += 1
                    info = zip_file.getinfo(name)
                    size = info.file_size
                    if 10000 <= size <= 60000:
                        score += 2
                    elif size < 5000:
                        score -= 2
                    elif size > 300000:
                        score -= 1
                    scored.append((score, name, size))
                scored.sort(key=lambda x: (-x[0], x[2]))
                best = scored[0]
                # Distinct ship requests should yield DISTINCT craft GLBs, not
                # always the alphabetically-first craft_cargoA. When the pack is
                # a generic vehicle/craft pack and the request has no specific
                # mesh name, deterministically offset into the craft_* pool by
                # the request's keywords so player_ship / enemy_fighter / boss
                # each get a different real ship.
                if best[1].endswith('.glb') and any(
                        k in best[1].lower() for k in ("craft_", "ship_")):
                    craft = [m for m in meshes
                             if m.lower().endswith('.glb')
                             and any(x in m.lower() for x in ("craft_", "ship_"))]
                    if len(craft) > 1:
                        key = " ".join(keywords).lower()
                        seed = sum(ord(c) for c in key)
                        best1 = craft[seed % len(craft)]
                        scored_idx = {m[1]: i for i, m in enumerate(scored)}
                        if best1 in scored_idx:
                            best = scored[scored_idx[best1]]
                with zip_file.open(best[1]) as f:
                    return f.read(), best[1]

            # ── 2D image path ─────────────────────────────────────────────
            # Get all PNG files
            png_files = [f for f in zip_file.namelist() if f.lower().endswith('.png')]

            if not png_files:
                return None, None

            # Score each file. Prefer actual game sprites over texture maps
            # and massive previews: a mid-size flat sprite is what the build
            # will actually use, not an FBX colormap or a 700KB hero preview.
            scored_files = []
            for filename in png_files:
                score = score_filename(filename, keywords)
                lower = filename.lower()
                # Token-aware boost: "asteroid" keyword -> match a PNG whose
                # name/path contains "asteroid" (or its word tokens), so we
                # don't pick leading "cables.png" every time. Underscored /
                # dashed names are word-separated for the boundary match.
                for kw in keywords:
                    for w in re.sub(r"[_\-]+", " ", kw).split():
                        if re.search(rf"\b{re.escape(w)}\b", lower.replace("_", " ")):
                            score += 2
                            break
                # Prefer lightweight per-object art over textures/previews
                if "/textures/" in lower or "colormap" in lower:
                    score -= 4
                if "/preview" in lower or lower.startswith("preview"):
                    score -= 3
                if lower.count('/') > 3:
                    score -= 2
                info = zip_file.getinfo(filename)
                size = info.file_size
                if 1000 <= size <= 30000:  # sprite-sized
                    score += 3
                elif size > 100000:        # texture atlas / big preview
                    score -= 3
                scored_files.append((score, filename))

            # Sort by score (descending)
            scored_files.sort(key=lambda x: -x[0])

            # Get best file
            best_score, best_filename = scored_files[0]

            # If nothing scored positively, still pick the best available file.
            # The Kenney pack itself is CC0 and matched by the entity's
            # keywords, so any file inside is legally usable.
            if best_score < 0:
                best_filename = scored_files[0][-1] if scored_files else png_files[0]

            # Read file data
            with zip_file.open(best_filename) as file:
                file_data = file.read()

            return file_data, best_filename

    except Exception as e:
        print(f"❌ Failed to process ZIP: {e}")
        return None, None


def score_filename(filename: str, keywords: List[str]) -> int:
    """Score filename based on keyword matches"""
    score = 0
    filename_lower = filename.lower()

    for keyword in keywords:
        keyword_lower = keyword.lower()
        if keyword_lower in filename_lower:
            score += 1

    return score


def save_asset_file(entity_id: str, filename: str, file_data: bytes) -> Optional[Path]:
    """Save asset file to disk"""
    try:
        # Create entity-specific directory
        entity_dir = DOWNLOAD_DIR / entity_id
        entity_dir.mkdir(parents=True, exist_ok=True)

        # Save file - handle nested paths from ZIP
        output_path = entity_dir / filename
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_bytes(file_data)

        return output_path
    except Exception as e:
        print(f"❌ Failed to save asset file: {e}")
        return None