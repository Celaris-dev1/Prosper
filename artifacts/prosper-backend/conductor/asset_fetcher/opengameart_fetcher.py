"""
OpenGameArt Fetcher - Tier 1b

Fetches assets from opengameart.org.
Supports CC0 and CC-BY licenses, rejects GPL and unknown.
"""

import re
import requests
from bs4 import BeautifulSoup
from typing import Optional, List, Tuple
from urllib.parse import urljoin

from .asset_result import AssetResult
from .license_checker import check_license
from .asset_cache import AssetCache


# Configuration
OGA_BASE_URL = "https://opengameart.org"
USER_AGENT = "Prosper/1.0 Asset Router (game builder; contact: prosper@example.com)"

# License filter IDs
LICENSE_CC0 = "17526"  # CC0
LICENSE_CC_BY_3 = "2"   # CC-BY 3.0
LICENSE_CC_BY_4 = "17537"  # CC-BY 4.0


def fetch_oga_asset(entity_id: str, keywords: List[str], asset_type: str) -> Optional[AssetResult]:
    """
    Main entry point for OpenGameArt fetcher.

    Args:
        entity_id: The entity ID this asset is for
        keywords: List of keywords describing the asset
        asset_type: Type of asset ("2D", "3D", etc.)

    Returns:
        AssetResult if successful, None if no suitable asset found
    """
    # Check cache first
    cache = AssetCache()
    cached_result = cache.get(entity_id, f"{OGA_BASE_URL}/oga")
    if cached_result:
        return cached_result

    # Try license tiers in order: CC0 first, then CC-BY 3.0, then CC-BY 4.0
    license_tiers = [
        (LICENSE_CC0, "CC0"),
        (LICENSE_CC_BY_3, "CC-BY 3.0"),
        (LICENSE_CC_BY_4, "CC-BY 4.0")
    ]

    for license_id, expected_license in license_tiers:
        # Search for assets
        search_url = build_search_url(keywords, asset_type, license_id)
        search_results = search_oga(search_url)

        if search_results:
            for result_url in search_results:
                # Check license on asset page
                asset_page_url = urljoin(OGA_BASE_URL, result_url)
                license_check = check_license(asset_page_url, expected_license)

                if license_check.is_acceptable:
                    # Download the asset
                    download_url, artist_name, asset_title = extract_download_info(
                        asset_page_url, asset_type)
                    if download_url:
                        file_path, actual_filename = download_asset(download_url, entity_id, asset_type)
                        if file_path:
                            # Create result
                            attribution = build_attribution(
                                artist_name, asset_title, license_check.actual_license, asset_page_url
                            )

                            result = AssetResult(
                                entity_id=entity_id,
                                file_path=file_path,
                                license=license_check.actual_license,
                                attribution=attribution,
                                source_url=asset_page_url,
                                pack_name=asset_title,
                                tier_used=2
                            )

                            # Cache the result
                            cache.set(result)
                            return result

    return None


def build_search_url(keywords: List[str], asset_type: str, license_id: str) -> str:
    """Build OGA search URL.

    NOTE: the /art-search-advanced view does NOT return art results (it shows
    forum/community activity). The working art search is the simple
    /art-search?keys=<query> view, which returns /content/<slug> art links.
    license_id is accepted for interface compatibility; the CC0-friendly
    search sorts by the most-used art first.
    """
    # Map asset type to OGA type ID (unused by the plain view but kept for
    # future facet support)
    type_mapping = {
        "2D": "1",
        "3D": "2",
        "Audio": "3",
        "Other": "4"
    }
    type_id = type_mapping.get(asset_type, "1")  # Default to 2D

    search_url = (
        f"{OGA_BASE_URL}/art-search?"
        f"keys={'+'.join(keywords)}"
        f"&sort_by=count&sort_order=DESC"
    )
    return search_url


def search_oga(search_url: str) -> List[str]:
    """Search OGA and return list of art-page URLs (/content/<slug>).

    Filters out non-art page links (faq, irc rules, /node/add/art, etc.).
    """
    try:
        headers = {"User-Agent": USER_AGENT}
        response = requests.get(search_url, headers=headers, timeout=15)
        response.raise_for_status()

        soup = BeautifulSoup(response.text, 'html.parser')

        # Find result links: OGA art pages are /content/<slug>
        result_links = []
        for link in soup.find_all('a', href=True):
            href = link['href']
            if '/content/' not in href:
                continue
            slug = href.split('/content/', 1)[1].split('?', 1)[0].strip()
            if not slug:
                continue
            # Exclude non-art pages that live under /content/ (faq, irc chat,
            # the "get involved" pages, etc.)
            if slug in ('faq',) or slug.startswith('irc-') or any(
                k in slug for k in ('rules', 'chat', 'donate', 'about', 'community')
            ):
                continue
            result_links.append(href)

        # De-duplicate while preserving order
        seen = set()
        unique = []
        for href in result_links:
            if href not in seen:
                seen.add(href)
                unique.append(href)

        return unique
    except Exception as e:
        print(f"❌ Failed to search OGA: {e}")
        return []


def extract_download_info(
        asset_page_url: str,
        asset_type: str = "") -> Tuple[Optional[str], Optional[str], Optional[str]]:
    """Extract download URL, artist name, and asset title from asset page"""
    try:
        headers = {"User-Agent": USER_AGENT}
        response = requests.get(asset_page_url, headers=headers, timeout=15)
        response.raise_for_status()

        soup = BeautifulSoup(response.text, 'html.parser')

        # Extract artist name
        artist_name = "Unknown Artist"
        artist_link = soup.find('a', class_='username')
        if artist_link:
            artist_name = artist_link.text.strip()

        # Extract asset title
        asset_title = "Unknown Asset"
        title_tag = soup.find('h1', class_='title')
        if title_tag:
            asset_title = title_tag.text.strip()

        # Find download link. Prefer archives (zip/rar/7z) whose link text is an
        # actual filename. Thumbnail <img> wrappers have empty text, and preview
        # art should not be returned as the asset. We can only EXTRACT .zip
        # (no py7zr/rarfile), so rank direct audio > .zip > .7z/.rar to avoid
        # landing on an un-extractable archive.
        # (asset_type is used to flag audio requests — SFX/MUSIC searches prefer
        # a direct .ogg/.mp3 link or a .zip over a .7z we can't open.)
        is_audio = asset_type.lower() in ("sfx", "music", "sound", "audio")
        direct_audio_exts = ('.ogg', '.mp3', '.wav', '.aiff', '.flac')
        download_link = None
        archive_link = None          # first .zip found
        other_archive_link = None    # .7z/.rar fallback
        for link in soup.find_all('a', href=True):
            href = link['href']
            hl = href.lower()
            is_direct_audio = is_audio and any(hl.endswith(e) for e in direct_audio_exts)
            is_zip = hl.endswith('.zip')
            is_image = any(ext in hl for ext in ['.png', '.jpg', '.jpeg', '.gif'])
            if is_direct_audio:
                download_link = href
                break
            if is_zip:
                if archive_link is None:
                    archive_link = href
                continue
            if hl.endswith(('.7z', '.rar', '.tar.gz')):
                if other_archive_link is None:
                    other_archive_link = href
                continue
            if is_image:
                # skip thumbnail/preview wrappers (empty text / 'preview')
                if not link.get_text().strip() or 'preview' in hl:
                    continue
                if download_link is None:
                    download_link = href
        if download_link is None:
            download_link = archive_link or other_archive_link

        if download_link:
            # Make absolute URL
            download_link = urljoin(asset_page_url, download_link)

        return download_link, artist_name, asset_title

    except Exception as e:
        print(f"❌ Failed to extract download info: {e}")
        return None, None, None


def download_asset(download_url: str, entity_id: str,
                   asset_type: str = "") -> Tuple[Optional[str], Optional[str]]:
    """Download asset file and extract if ZIP. asset_type ("sfx"/"music"/"audio")
    selects an audio file from the archive; anything else prefers an image."""
    try:
        headers = {"User-Agent": USER_AGENT}
        response = requests.get(download_url, headers=headers, stream=True, timeout=(10, 30))
        response.raise_for_status()

        # Determine filename
        content_disposition = response.headers.get('content-disposition')
        if content_disposition:
            filename_match = re.search(r'filename="([^"]+)"', content_disposition)
            if filename_match:
                filename = filename_match.group(1)
            else:
                filename = download_url.split('/')[-1]
        else:
            filename = download_url.split('/')[-1]

        # Save file
        from pathlib import Path
        DOWNLOAD_DIR = Path("assets/downloaded")
        entity_dir = DOWNLOAD_DIR / entity_id
        entity_dir.mkdir(parents=True, exist_ok=True)

        file_path = entity_dir / filename

        # Stream download
        with open(file_path, 'wb') as f:
            for chunk in response.iter_content(chunk_size=8192):
                f.write(chunk)

        # If it's a ZIP, extract the first suitable image
        if filename.lower().endswith('.zip'):
            import zipfile

            is_audio = asset_type.lower() in ("sfx", "music", "sound", "audio")
            img_exts = ('.png', '.jpg', '.jpeg', '.gif')
            aud_exts = ('.ogg', '.mp3', '.wav', '.aiff', '.flac')

            def _pick():
                if is_audio:
                    aud = [z for z in zip_ref.infolist()
                            if z.filename.lower().endswith(aud_exts)]
                    if not aud:
                        return None  # audio requests: never fall back to images
                    # Prefer OGG (small, web-friendly), then MP3, then WAV/FLAC
                    rank = {'.ogg': 0, '.mp3': 1, '.aiff': 2, '.wav': 3, '.flac': 4}
                    aud.sort(key=lambda z: (rank.get(
                        z.filename.lower().rsplit('.', 1)[-1], 9), z.file_size))
                    return aud[0]
                for z_info in zip_ref.infolist():
                    if z_info.filename.lower().endswith(img_exts):
                        return z_info
                return None

            with zipfile.ZipFile(file_path, 'r') as zip_ref:
                pick = _pick()
                if pick is not None:
                    extracted_path = entity_dir / pick.filename
                    with zip_ref.open(pick) as source, open(extracted_path, 'wb') as target:
                        target.write(source.read())
                    # Remove ZIP file
                    file_path.unlink()
                    return str(extracted_path), pick.filename

        return str(file_path), filename

    except Exception as e:
        print(f"❌ Failed to download asset: {e}")
        return None, None


def build_attribution(artist_name: str, asset_title: str, license: str, url: str) -> str:
    """Build attribution string for CC-BY assets"""
    if license == "CC0":
        return ""

    # Format: "Artist Name, Asset Title, License, URL"
    return f"{artist_name}, \"{asset_title}\", {license}, {url}"