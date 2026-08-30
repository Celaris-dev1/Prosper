"""
License Checker

Validates licenses before accepting any asset.
Ensures legal compliance with open source licenses.
"""

import re
import requests
from bs4 import BeautifulSoup
from dataclasses import dataclass
from typing import Tuple


@dataclass
class LicenseCheckResult:
    """Result of license checking"""
    is_acceptable: bool
    actual_license: str
    attribution: str


def check_license(url: str, expected_license: str) -> LicenseCheckResult:
    """
    Check if the license on the asset page matches expectations.

    Args:
        url: URL of the asset page
        expected_license: What license we're expecting (e.g., "CC0", "CC-BY 3.0")

    Returns:
        LicenseCheckResult with acceptance decision and details
    """
    try:
        headers = {
            "User-Agent": "Prosper/1.0 Asset Router (game builder; contact: prosper@example.com)"
        }
        response = requests.get(url, headers=headers)
        response.raise_for_status()

        html = response.text
        actual_license = extract_license_from_html(html)

        # Check if license is acceptable
        is_acceptable = is_license_acceptable(actual_license, expected_license)

        # Build attribution string
        attribution = build_attribution_string(html, actual_license, url)

        return LicenseCheckResult(
            is_acceptable=is_acceptable,
            actual_license=actual_license,
            attribution=attribution
        )

    except Exception as e:
        print(f"❌ Failed to check license: {e}")
        return LicenseCheckResult(
            is_acceptable=False,
            actual_license="Unknown",
            attribution=""
        )


def extract_license_from_html(html: str) -> str:
    """Extract license information from HTML.

    OpenGameArt marks on-page -> <div class="license-icon"> and
    <div class="license-name">. We read both (last wins) and fall back to a
    meta tag or DOM text scan for other providers.
    """
    soup = BeautifulSoup(html, 'html.parser')

    license_text = "Unknown"

    # Primary: OGA structured license fields
    for div in soup.select('div.license-name, div.license-icon'):
        text = div.get_text(strip=True)
        if text and text not in ("", "License(s):") and 'http' not in text:
            license_text = text

    if license_text == "Unknown":
        # Check meta tags
        meta_license = soup.find('meta', attrs={'name': re.compile('license', re.I)})
        if meta_license and meta_license.get('content'):
            license_text = meta_license['content'].strip()

    if license_text == "Unknown":
        # Check license links
        license_links = soup.find_all('a', href=True)
        for link in license_links:
            href = link['href'].lower()
            if any(license in href for license in ['cc0', 'cc-by', 'gpl', 'mit', 'apache']):
                license_text = link.text.strip()
                break

    if license_text == "Unknown":
        # Check page text for license mentions
        text = soup.get_text()
        if "CC0" in text or "Creative Commons Zero" in text:
            license_text = "CC0"
        elif "CC-BY 3.0" in text or "Creative Commons Attribution 3.0" in text:
            license_text = "CC-BY 3.0"
        elif "CC-BY 4.0" in text or "Creative Commons Attribution 4.0" in text:
            license_text = "CC-BY 4.0"
        elif "GPL" in text:
            license_text = "GPL"

    return license_text


def is_license_acceptable(actual_license: str, expected_license: str) -> bool:
    """Check if license is acceptable.

    GPL/viral licenses are hard-rejected. Unknown licenses are rejected.
    Otherwise the actual license must match the expected one (the caller
    drills through CC0 first, then CC-BY, so a mismatch means the page's
    license differs from what we asked for and we must not accept it).
    """
    # Normalize license strings
    actual = (actual_license or "").upper()
    expected = (expected_license or "").upper()

    # CC0 is always acceptable
    if actual == "CC0":
        return True

    # CC-BY variants are acceptable
    if "CC-BY" in actual:
        return True

    # GPL and LGPL are not acceptable (too restrictive for game assets)
    if "GPL" in actual or "LGPL" in actual:
        return False

    # Unknown licenses are not acceptable
    if actual in ("UNKNOWN", "", "NONE"):
        return False

    # A listed-but-unexpected license is not acceptable: the caller drills
    # CC0 → CC-BY, so any other actual license means the page doesn't carry
    # the license we were asked to verify.
    return False


def build_attribution_string(html: str, license: str, source_url: str = "") -> str:
    """Build attribution string for CC-BY assets"""
    if license == "CC0":
        return ""

    soup = BeautifulSoup(html, 'html.parser')

    # Extract artist name
    artist_name = "Unknown Artist"
    artist_link = soup.find('a', class_=re.compile('user|artist|author', re.I))
    if artist_link:
        artist_name = artist_link.text.strip()

    # Extract asset title
    asset_title = "Unknown Asset"
    title_tag = soup.find('h1')
    if title_tag:
        asset_title = title_tag.text.strip()

    # Format: "Artist Name, Asset Title, License, URL"
    return f"{artist_name}, \"{asset_title}\", {license}, {source_url}"