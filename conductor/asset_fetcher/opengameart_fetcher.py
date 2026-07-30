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
                    download_url, artist_name, asset_title = extract_download_info(asset_page_url)
                    if download_url:
                        file_path, actual_filename = download_asset(download_url, entity_id)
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
    """Build OGA search URL"""
    # Map asset type to OGA type ID
    type_mapping = {
        "2D": "1",
        "3D": "2",
        "Audio": "3",
        "Other": "4"
    }
    type_id = type_mapping.get(asset_type, "1")  # Default to 2D

    # Build search URL
    search_url = (
        f"{OGA_BASE_URL}/art-search-advanced?"
        f"keys={'+'.join(keywords)}&"
        f"field_art_type_tid[]={type_id}&"
        f"field_art_licenses_tid[]={license_id}&"
        f"sort_by=count&sort_order=DESC"
    )
    return search_url


def search_oga(search_url: str) -> List[str]:
    """Search OGA and return list of result URLs"""
    try:
        headers = {"User-Agent": USER_AGENT}
        response = requests.get(search_url, headers=headers)
        response.raise_for_status()

        soup = BeautifulSoup(response.text, 'html.parser')

        # Find result links
        result_links = []
        for link in soup.find_all('a', href=True):
            href = link['href']
            # Look for art content URLs
            if '/art-content/' in href or '/node/' in href:
                result_links.append(href)

        return result_links
    except Exception as e:
        print(f"❌ Failed to search OGA: {e}")
        return []


def extract_download_info(asset_page_url: str) -> Tuple[Optional[str], Optional[str], Optional[str]]:
    """Extract download URL, artist name, and asset title from asset page"""
    try:
        headers = {"User-Agent": USER_AGENT}
        response = requests.get(asset_page_url, headers=headers)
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

        # Find download link
        download_link = None
        for link in soup.find_all('a', href=True):
            href = link['href']
            if any(ext in href.lower() for ext in ['.zip', '.png', '.jpg', '.jpeg']):
                download_link = href
                break

        if download_link:
            # Make absolute URL
            download_link = urljoin(asset_page_url, download_link)

        return download_link, artist_name, asset_title

    except Exception as e:
        print(f"❌ Failed to extract download info: {e}")
        return None, None, None


def download_asset(download_url: str, entity_id: str) -> Tuple[Optional[str], Optional[str]]:
    """Download asset file and extract if ZIP"""
    try:
        headers = {"User-Agent": USER_AGENT}
        response = requests.get(download_url, headers=headers, stream=True)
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
            import io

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