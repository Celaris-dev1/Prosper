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

    # Find pack slug from keywords
    pack_slug = find_pack_slug(keywords)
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

    # Find best matching file in ZIP
    best_file_data, best_filename = find_best_file_in_zip(zip_data, keywords)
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


def find_pack_slug(keywords: List[str]) -> Optional[str]:
    """Find Kenney pack slug from keywords"""
    for keyword in keywords:
        keyword_lower = keyword.lower()
        if keyword_lower in KENNEY_INDEX:
            return KENNEY_INDEX[keyword_lower]
    return None


def fetch_pack_page(url: str) -> Optional[str]:
    """Fetch Kenney pack page HTML"""
    try:
        headers = {"User-Agent": USER_AGENT}
        response = requests.get(url, headers=headers)
        response.raise_for_status()
        time.sleep(REQUEST_DELAY)  # Politeness delay
        return response.text
    except Exception as e:
        print(f"❌ Failed to fetch pack page {url}: {e}")
        return None


def extract_download_url(html: str) -> Optional[str]:
    """Extract ZIP download URL from pack page HTML"""
    try:
        # Look for download button pattern
        # Pattern: <a href="https://kenney.nl/assets/space-shooter-redux.zip" class="download-button">
        pattern = r'https://kenney\.nl/assets/[^"]+\.zip'
        match = re.search(pattern, html)
        if match:
            return match.group(0)
        return None
    except Exception as e:
        print(f"❌ Failed to extract download URL: {e}")
        return None


def download_zip(url: str) -> Optional[bytes]:
    """Download ZIP file from URL"""
    try:
        headers = {"User-Agent": USER_AGENT}
        response = requests.get(url, headers=headers, stream=True)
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


def find_best_file_in_zip(zip_data: bytes, keywords: List[str]) -> Tuple[Optional[bytes], Optional[str]]:
    """Find best matching file in ZIP based on keyword scoring"""
    try:
        with zipfile.ZipFile(io.BytesIO(zip_data)) as zip_file:
            # Get all PNG files
            png_files = [f for f in zip_file.namelist() if f.lower().endswith('.png')]

            if not png_files:
                return None, None

            # Score each file
            scored_files = []
            for filename in png_files:
                score = score_filename(filename, keywords)
                scored_files.append((score, filename))

            # Sort by score (descending)
            scored_files.sort(reverse=True, key=lambda x: x[0])

            # Get best file
            best_score, best_filename = scored_files[0]

            # If no keywords matched, return None
            if best_score == 0:
                return None, None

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

        # Save file
        output_path = entity_dir / filename
        output_path.write_bytes(file_data)

        return output_path
    except Exception as e:
        print(f"❌ Failed to save asset file: {e}")
        return None