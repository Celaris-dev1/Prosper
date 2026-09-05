"""
itch.io Fetcher - Tier 1c

Fetches assets from itch.io free asset packs.
Uses Playwright as fallback when pages require JavaScript rendering.
"""

import re
import requests
from bs4 import BeautifulSoup
from typing import Optional, List, Tuple
from pathlib import Path
from urllib.parse import urljoin

from .asset_result import AssetResult
from .license_checker import check_license
from .asset_cache import AssetCache


# Configuration
ITCH_BASE_URL = "https://itch.io"
USER_AGENT = "Prosper/1.0 Asset Router (game builder; contact: prosper@example.com)"
DOWNLOAD_DIR = Path("assets/downloaded")


def fetch_itch_asset(entity_id: str, keywords: List[str], asset_type: str) -> Optional[AssetResult]:
    """
    Main entry point for itch.io fetcher.

    Args:
        entity_id: The entity ID this asset is for
        keywords: List of keywords describing the asset
        asset_type: Type of asset ("2D", "3D", etc.)

    Returns:
        AssetResult if successful, None if no suitable asset found
    """
    # Check cache first
    cache = AssetCache()
    cached_result = cache.get(entity_id, f"{ITCH_BASE_URL}/itch")
    if cached_result:
        return cached_result

    # Build search URL
    search_url = build_search_url(keywords)

    # Try with requests first
    html = fetch_with_requests(search_url)

    # Check if it's a JS skeleton
    if is_js_skeleton(html):
        # Fallback to Playwright
        html = fetch_with_playwright(search_url)
        if not html:
            return None

    # Extract asset links
    asset_links = extract_asset_links(html)
    if not asset_links:
        return None

    # Process each asset link
    for asset_url in asset_links:
        # Check license
        license_check = check_license(asset_url, "CC0")  # Try CC0 first
        if not license_check.is_acceptable:
            # Try CC-BY
            license_check = check_license(asset_url, "CC-BY 3.0")

        if license_check.is_acceptable:
            # Download the asset
            download_url, artist_name, asset_title = extract_download_info(asset_url)
            if download_url:
                dl = download_asset(download_url, entity_id)
                if dl is None:
                    dl = (None, None)
                file_path, actual_filename = dl
                if file_path:
                    # Create result
                    attribution = build_attribution(
                        artist_name, asset_title, license_check.actual_license, asset_url
                    )

                    result = AssetResult(
                        entity_id=entity_id,
                        file_path=Path(file_path),
                        license=license_check.actual_license,
                        attribution=attribution,
                        source_url=asset_url,
                        pack_name=asset_title,
                        tier_used=3
                    )

                    # Cache the result
                    cache.set(result)
                    return result

    return None


def build_search_url(keywords: List[str]) -> str:
    """Build itch.io search URL"""
    query = '+'.join(keywords)
    return f"{ITCH_BASE_URL}/game-assets/free?q={query}"


def fetch_with_requests(url: str) -> Optional[str]:
    """Fetch URL with requests"""
    try:
        headers = {"User-Agent": USER_AGENT}
        response = requests.get(url, headers=headers, timeout=15)
        response.raise_for_status()
        return response.text
    except Exception as e:
        print(f"❌ Failed to fetch with requests: {e}")
        return None


def is_js_skeleton(html: str) -> bool:
    """Check if HTML is a JavaScript skeleton"""
    if not html:
        return True

    soup = BeautifulSoup(html, 'html.parser')

    # Heuristic: if there are very few links, it's likely a skeleton
    link_count = len(soup.find_all('a'))
    if link_count < 3:
        return True

    # Check for common skeleton indicators
    if 'Loading...' in html or 'Please enable JavaScript' in html:
        return True

    return False


def fetch_with_playwright(url: str) -> Optional[str]:
    """Fetch URL with Playwright (fallback for JS pages)"""
    try:
        from playwright.sync_api import sync_playwright

        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page()

            # Set user agent
            page.set_extra_http_headers({"User-Agent": USER_AGENT})

            # Navigate to URL
            page.goto(url, timeout=30000)

            # Wait for content to load
            page.wait_for_selector("body", timeout=10000)

            # Get page content
            html = page.content()

            browser.close()
            return html

    except Exception as e:
        print(f"❌ Failed to fetch with Playwright: {e}")
        return None


def extract_asset_links(html: str) -> List[str]:
    """Extract links to ACTUAL itch.io asset pages.

    itch.io's game-assets *listing* page contains sidebar filter links
    (/game-assets/free, /game-assets/5-dollars-or-less, genre/tag filters)
    and user collection pages. Those are NOT assets. A real asset page is
    <creator>.itch.io/<asset-slug> (e.g. https://0x72.itch.io/dungeontileset-ii),
    which comes from the game-card title anchors. We must never treat a
    listing/filter/collection page as an asset — that's what caused the
    "download-later" placeholder HTML bug.
    """
    try:
        soup = BeautifulSoup(html, 'html.parser')
        links = []

        # Real asset cards carry their href on a <div class="game_title"> link.
        for title_div in soup.find_all('div', class_='game_title'):
            a = title_div.find('a', href=True)
            if not a:
                continue
            href = a.get('href', '')
            if 'itch.io/' not in href:
                continue
            # Skip any itch chrome/navigation URLs
            if any(skip in href for skip in (
                '/game-assets', '/games/', '/tags/', '/game-development/',
                '/search', '/login', '/register', '/browse', '/collections',
            )):
                continue
            links.append(href)

        return links
    except Exception as e:
        print(f"❌ Failed to extract asset links: {e}")
        return []


def extract_download_info(asset_url: str) -> Tuple[Optional[str], Optional[str], Optional[str]]:
    """Extract download URL, artist name, and asset title from asset page"""
    try:
        headers = {"User-Agent": USER_AGENT}
        response = requests.get(asset_url, headers=headers, timeout=15)
        response.raise_for_status()

        soup = BeautifulSoup(response.text, 'html.parser')

        # Extract artist name
        artist_name = "Unknown Artist"
        artist_link = soup.find('a', class_='user_name')
        if artist_link:
            artist_name = artist_link.text.strip()

        # Extract asset title
        asset_title = "Unknown Asset"
        title_tag = soup.find('h1', class_='game_title')
        if title_tag:
            asset_title = title_tag.text.strip()

        # Find download link. Prefer an actual archive/media href. itch pages
        # have a JS-gated /download POST, but old-style direct <a> links still
        # work. Skip "how to download"/collection URLs that merely mention
        # "download".
        download_link = None
        for link in soup.find_all('a', href=True):
            href = link['href']
            hl = href.lower()
            if any(ext in hl for ext in ('.zip', '.png', '.jpg', '.jpeg',
                                          '.wav', '.ogg', '.mp3', '.glb', '.obj', '.fbx')):
                download_link = href
                break
        if download_link is None:
            for link in soup.find_all('a', href=True):
                href = link['href']
                # only a direct download path, not prose links
                if '/download' in href.lower() or href.lower().endswith('/download'):
                    download_link = href
                    break

        if download_link:
            # Make absolute URL
            download_link = urljoin(asset_url, download_link)

        return download_link, artist_name, asset_title

    except Exception as e:
        print(f"❌ Failed to extract download info: {e}")
        return None, None, None


def download_asset(download_url: str, entity_id: str) -> Tuple[Optional[str], Optional[str]]:
    """Download asset file and extract if ZIP.

    Guard: if the response is HTML (a listing/collection/filter page pulled
    as a "download"), abort and report failure rather than saving a useless
    HTML placeholder named after the URL tail (the "download-later" bug).
    """
    try:
        headers = {"User-Agent": USER_AGENT}
        with requests.get(download_url, headers=headers, stream=True, timeout=(10, 30)) as response:
            response.raise_for_status()

            content_type = response.headers.get('content-type', '').lower()
            # Bail if the target is a web page, not a media/archive file
            if 'text/html' in content_type or (
                not content_type and not any(x in download_url.lower() for x in
                    ('.zip', '.png', '.jpg', '.jpeg', '.wav', '.ogg', '.mp3', '.glb', '.obj', '.fbx'))
            ):
                print(f"❌ Refusing to save HTML as asset: {content_type or 'no-content-type'} {download_url}")
                return None, None

            # Determine filename
            content_disposition = response.headers.get('content-disposition') or ''
            filename_match = re.search(r'filename="([^"]+)"', content_disposition)
            if filename_match:
                filename = filename_match.group(1)
            else:
                filename = download_url.split('/')[-1].split('?')[0]

            # Save file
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

                with zipfile.ZipFile(file_path, 'r') as zip_ref:
                    # Find first image file
                    for zip_info in zip_ref.infolist():
                        if zip_info.filename.lower().endswith(('.png', '.jpg', '.jpeg')):
                            # Extract to same directory
                            extracted_path = entity_dir / zip_info.filename
                            with zip_ref.open(zip_info) as source, open(extracted_path, 'wb') as target:
                                target.write(source.read())

                                # Remove ZIP file
                                file_path.unlink()
                                return str(extracted_path), zip_info.filename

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