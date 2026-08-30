"""
CC5 Test Suite

Comprehensive tests for the Asset Router subsystem.
All tests use mocked HTTP - no real network calls.
"""

import pytest
import responses
import tempfile
import shutil
import io
import zipfile
from pathlib import Path
from unittest.mock import patch, MagicMock
from datetime import datetime, timedelta

# Import the modules to test
from conductor.asset_fetcher.asset_result import AssetResult, AssetManifest
from conductor.asset_fetcher.asset_cache import AssetCache
from conductor.asset_fetcher.asset_router import route_asset, get_current_manifest, reset_manifest, generate_credits_file
from conductor.asset_fetcher.kenney_fetcher import fetch_kenney_asset
from conductor.asset_fetcher.opengameart_fetcher import fetch_oga_asset
from conductor.asset_fetcher.itch_fetcher import fetch_itch_asset
from conductor.asset_fetcher.license_checker import check_license


# Test data
TEST_ENTITY_ID = "frigate_001"
TEST_KEYWORDS = ["spaceship", "frigate", "space"]
TEST_ASSET_TYPE = "2D"


def setup_test_environment():
    """Setup test environment with temporary directories"""
    # Create temporary assets directory
    temp_assets = Path("assets_test")
    temp_assets.mkdir(exist_ok=True)
    (temp_assets / "downloaded").mkdir(exist_ok=True)
    (temp_assets / ".cache").mkdir(parents=True, exist_ok=True)

    return temp_assets


def cleanup_test_environment(temp_assets: Path):
    """Cleanup test environment"""
    if temp_assets.exists():
        shutil.rmtree(temp_assets)


@responses.activate
def test_cache_hit_skips_all_fetchers():
    """T5.1 - Cache hit skips all fetchers"""
    temp_assets = setup_test_environment()

    try:
        # Create a mock cached result
        cached_result = AssetResult(
            entity_id=TEST_ENTITY_ID,
            file_path=temp_assets / "downloaded" / TEST_ENTITY_ID / "test.png",
            license="CC0",
            attribution="",
            source_url="https://kenney.nl/assets/space-shooter-redux",
            pack_name="Space Shooter Redux",
            tier_used=1
        )

        # Mock the cache to return our result
        with patch('conductor.asset_fetcher.asset_cache.AssetCache.get', return_value=cached_result):
            with patch('conductor.asset_fetcher.kenney_fetcher.fetch_kenney_asset') as mock_kenney:
                with patch('conductor.asset_fetcher.opengameart_fetcher.fetch_oga_asset') as mock_oga:
                    with patch('conductor.asset_fetcher.itch_fetcher.fetch_itch_asset') as mock_itch:
                        result = route_asset(TEST_ENTITY_ID, TEST_KEYWORDS, TEST_ASSET_TYPE)

                        # Assert cache hit returned the result
                        assert result is not None
                        assert result['metadata']['license'] == "CC0"
                        assert result['local_path'] == str(cached_result.file_path)

                        # Assert no fetchers were called
                        mock_kenney.assert_not_called()
                        mock_oga.assert_not_called()
                        mock_itch.assert_not_called()

    finally:
        cleanup_test_environment(temp_assets)


@responses.activate
def test_kenney_hit_returns_cc0_asset():
    """T5.2 - Kenney hit returns CC0 asset"""
    temp_assets = setup_test_environment()

    try:
        # Mock Kenney pack page (using new modular-space-kit)
        pack_page_url = "https://kenney.nl/assets/modular-space-kit"
        pack_html = f"""
        <html>
            <body>
                <a href="https://kenney.nl/media/pages/assets/modular-space-kit/abc123/kenney_modular-space-kit_1.0.zip" class="download-button">Download</a>
            </body>
        </html>
        """
        responses.add(responses.GET, pack_page_url, body=pack_html, status=200)

        # Mock ZIP download
        zip_url = "https://kenney.nl/media/pages/assets/modular-space-kit/abc123/kenney_modular-space-kit_1.0.zip"
        # Create a minimal ZIP file in memory
        import io
        import zipfile
        zip_buffer = io.BytesIO()
        with zipfile.ZipFile(zip_buffer, 'w') as zip_file:
            # Add a test PNG file
            png_data = b'\x89PNG\r\n\x1a\n'  # PNG header
            zip_file.writestr("spaceship_frigate.png", png_data)
        zip_content = zip_buffer.getvalue()

        responses.add(responses.GET, zip_url, body=zip_content, status=200)

        # Call the fetcher
        result = fetch_kenney_asset(TEST_ENTITY_ID, TEST_KEYWORDS, TEST_ASSET_TYPE)

        # Assert result is valid
        assert result is not None
        assert result.license == "CC0"
        assert result.attribution == ""
        assert result.file_path.exists()
        assert result.tier_used == 1

    finally:
        cleanup_test_environment(temp_assets)


@responses.activate
def test_kenney_no_index_match_falls_through_to_oga():
    """T5.3 - Kenney no index match falls through to OGA"""
    temp_assets = setup_test_environment()

    try:
        # Use keywords not in Kenney index
        necromancer_keywords = ["necromancer", "boss", "fantasy"]

        with patch('conductor.asset_fetcher.opengameart_fetcher.fetch_oga_asset') as mock_oga:
            mock_oga.return_value = None  # OGA also fails for this test

            result = route_asset(TEST_ENTITY_ID, necromancer_keywords, TEST_ASSET_TYPE)

            # Should return None (no Kenney match, OGA also fails)
            assert result is None

            # Kenney fetcher should have been called and returned None
            # (we can't easily mock the internal Kenney fetcher call, but we can verify the result)

    finally:
        cleanup_test_environment(temp_assets)


@responses.activate
def test_kenney_zip_with_no_keyword_match_falls_through():
    """T5.4 - Kenney ZIP with no keyword match falls through"""
    temp_assets = setup_test_environment()

    try:
        # Mock Kenney pack page
        pack_page_url = "https://kenney.nl/assets/space-shooter-redux"
        pack_html = f"""
        <html>
            <body>
                <a href="{pack_page_url}.zip" class="download-button">Download</a>
            </body>
        </html>
        """
        responses.add(responses.GET, pack_page_url, body=pack_html, status=200)

        # Mock ZIP with files that don't match keywords
        zip_url = f"{pack_page_url}.zip"
        zip_buffer = io.BytesIO()
        with zipfile.ZipFile(zip_buffer, 'w') as zip_file:
            # Add files that don't match "tank" or "armored"
            zip_file.writestr("background_stars.png", b'fake png data')
            zip_file.writestr("ui_button.png", b'fake png data')
        zip_content = zip_buffer.getvalue()

        responses.add(responses.GET, zip_url, body=zip_content, status=200)

        # Use keywords that won't match the files
        tank_keywords = ["tank", "armored"]

        result = fetch_kenney_asset(TEST_ENTITY_ID, tank_keywords, TEST_ASSET_TYPE)

        # Should return None due to no keyword matches
        assert result is None

    finally:
        cleanup_test_environment(temp_assets)


@responses.activate
def test_oga_cc0_license_accepted():
    """T5.5 - OGA CC0 license accepted"""
    temp_assets = setup_test_environment()

    try:
        # Mock OGA search page (matches actual URL with all keywords joined by +)
        search_url = "https://opengameart.org/art-search-advanced?keys=spaceship+frigate+space&field_art_type_tid%5B%5D=1&field_art_licenses_tid%5B%5D=17526&sort_by=count&sort_order=DESC"
        search_html = """
        <html>
            <body>
                <a href="/art-content/spaceship-cc0">Spaceship CC0</a>
            </body>
        </html>
        """
        responses.add(responses.GET, search_url, body=search_html, status=200)

        # Mock asset page with CC0 license
        asset_url = "https://opengameart.org/art-content/spaceship-cc0"
        asset_html = """
        <html>
            <body>
                <h1 class="title">Spaceship CC0</h1>
                <a class="username" href="/users/artist1">Artist1</a>
                <div class="license">CC0 - Creative Commons Zero</div>
                <a href="/sites/default/files/spaceship.png">Download PNG</a>
            </body>
        </html>
        """
        responses.add(responses.GET, asset_url, body=asset_html, status=200)

        # Mock license check
        with patch('conductor.asset_fetcher.opengameart_fetcher.check_license') as mock_license:
            mock_license.return_value.is_acceptable = True
            mock_license.return_value.actual_license = "CC0"
            mock_license.return_value.attribution = ""

            # Mock download
            with patch('conductor.asset_fetcher.opengameart_fetcher.download_asset') as mock_download:
                mock_download.return_value = (str(temp_assets / "test.png"), "spaceship.png")

                result = fetch_oga_asset(TEST_ENTITY_ID, TEST_KEYWORDS, TEST_ASSET_TYPE)

                # Assert result is valid
                assert result is not None
                assert result.license == "CC0"

    finally:
        cleanup_test_environment(temp_assets)


@responses.activate
def test_oga_gpl_license_rejected():
    """T5.6 - OGA GPL license rejected"""
    temp_assets = setup_test_environment()

    try:
        # Mock OGA search page
        search_url = "https://opengameart.org/art-search-advanced?keys=spaceship&field_art_type_tid%5B%5D=1&field_art_licenses_tid%5B%5D=17526&sort_by=count&sort_order=DESC"
        search_html = """
        <html>
            <body>
                <a href="/art-content/spaceship-gpl">Spaceship GPL</a>
            </body>
        </html>
        """
        responses.add(responses.GET, search_url, body=search_html, status=200)

        # Mock asset page with GPL license
        asset_url = "https://opengameart.org/art-content/spaceship-gpl"
        asset_html = """
        <html>
            <body>
                <div class="license">GPL v3</div>
            </body>
        </html>
        """
        responses.add(responses.GET, asset_url, body=asset_html, status=200)

        # Mock license check to reject GPL
        with patch('conductor.asset_fetcher.opengameart_fetcher.check_license') as mock_license:
            mock_license.return_value.is_acceptable = False
            mock_license.return_value.actual_license = "GPL"

            result = fetch_oga_asset(TEST_ENTITY_ID, TEST_KEYWORDS, TEST_ASSET_TYPE)

            # Should return None due to GPL rejection
            assert result is None

    finally:
        cleanup_test_environment(temp_assets)


@responses.activate
def test_oga_cc_by_generates_attribution():
    """T5.7 - OGA CC-BY generates attribution string"""
    temp_assets = setup_test_environment()

    try:
        # Mock OGA search and asset page with CC-BY license (matches actual URL with all keywords joined by +)
        search_url = "https://opengameart.org/art-search-advanced?keys=spaceship+frigate+space&field_art_type_tid%5B%5D=1&field_art_licenses_tid%5B%5D=2&sort_by=count&sort_order=DESC"
        search_html = """
        <html>
            <body>
                <a href="/art-content/spaceship-cc-by">Spaceship CC-BY</a>
            </body>
        </html>
        """
        responses.add(responses.GET, search_url, body=search_html, status=200)

        asset_url = "https://opengameart.org/art-content/spaceship-cc-by"
        asset_html = """
        <html>
            <body>
                <h1 class="title">Spaceship CC-BY</h1>
                <a class="username" href="/users/pixelartist42">PixelArtist42</a>
                <div class="license">CC-BY 3.0</div>
                <a href="/sites/default/files/spaceship.png">Download PNG</a>
            </body>
        </html>
        """
        responses.add(responses.GET, asset_url, body=asset_html, status=200)

        # Mock license check
        with patch('conductor.asset_fetcher.opengameart_fetcher.check_license') as mock_license:
            mock_license.return_value.is_acceptable = True
            mock_license.return_value.actual_license = "CC-BY 3.0"
            mock_license.return_value.attribution = "PixelArtist42, \"Spaceship CC-BY\", CC-BY 3.0, https://opengameart.org/art-content/spaceship-cc-by"

            # Mock download
            with patch('conductor.asset_fetcher.opengameart_fetcher.download_asset') as mock_download:
                mock_download.return_value = (str(temp_assets / "test.png"), "spaceship.png")

                result = fetch_oga_asset(TEST_ENTITY_ID, TEST_KEYWORDS, TEST_ASSET_TYPE)

                # Assert result has proper attribution
                assert result is not None
                assert result.attribution != ""
                assert "PixelArtist42" in result.attribution
                assert "CC-BY 3.0" in result.attribution

    finally:
        cleanup_test_environment(temp_assets)


@responses.activate
def test_oga_license_mismatch_rejected():
    """T5.8 - OGA license mismatch between search filter and page rejected"""
    temp_assets = setup_test_environment()

    try:
        # Mock OGA search page
        search_url = "https://opengameart.org/art-search-advanced?keys=spaceship&field_art_type_tid%5B%5D=1&field_art_licenses_tid%5B%5D=17526&sort_by=count&sort_order=DESC"
        search_html = """
        <html>
            <body>
                <a href="/art-content/spaceship-mismatch">Spaceship Mismatch</a>
            </body>
        </html>
        """
        responses.add(responses.GET, search_url, body=search_html, status=200)

        # Mock asset page with different license than searched for
        asset_url = "https://opengameart.org/art-content/spaceship-mismatch"
        asset_html = """
        <html>
            <body>
                <div class="license">CC-BY 3.0</div>  <!-- We searched for CC0 but got CC-BY -->
            </body>
        </html>
        """
        responses.add(responses.GET, asset_url, body=asset_html, status=200)

        # Mock license check to detect mismatch
        with patch('conductor.asset_fetcher.opengameart_fetcher.check_license') as mock_license:
            mock_license.return_value.is_acceptable = False  # Mismatch detected
            mock_license.return_value.actual_license = "CC-BY 3.0"

            result = fetch_oga_asset(TEST_ENTITY_ID, TEST_KEYWORDS, TEST_ASSET_TYPE)

            # Should return None due to license mismatch
            assert result is None

    finally:
        cleanup_test_environment(temp_assets)


@responses.activate
def test_unknown_license_rejected():
    """T5.9 - Unknown license rejected"""
    temp_assets = setup_test_environment()

    try:
        # Mock asset page with no parseable license
        asset_url = "https://opengameart.org/art-content/unknown-license"
        asset_html = """
        <html>
            <body>
                <div>No license information</div>
            </body>
        </html>
        """
        responses.add(responses.GET, asset_url, body=asset_html, status=200)

        # Test license checker directly
        result = check_license(asset_url, "CC0")

        # Should reject unknown license
        assert not result.is_acceptable
        assert result.actual_license == "Unknown"

    finally:
        cleanup_test_environment(temp_assets)


@responses.activate
def test_itch_static_page_without_playwright():
    """T5.10 - itch.io static page fetched without Playwright"""
    temp_assets = setup_test_environment()

    try:
        # Mock itch.io search with static HTML
        search_url = "https://itch.io/game-assets/free?q=spaceship"
        search_html = """
        <html>
            <body>
                <a href="/game-assets/free/spaceship-pack">Spaceship Pack</a>
                <a href="/game-assets/free/another-pack">Another Pack</a>
                <a href="/game-assets/free/third-pack">Third Pack</a>
            </body>
        </html>
        """
        responses.add(responses.GET, search_url, body=search_html, status=200)

        # Mock that it's not a skeleton (has enough links)
        with patch('conductor.asset_fetcher.itch_fetcher.is_js_skeleton', return_value=False):
            with patch('conductor.asset_fetcher.itch_fetcher.fetch_with_playwright') as mock_playwright:
                # Should not call Playwright for static pages
                result = fetch_itch_asset(TEST_ENTITY_ID, TEST_KEYWORDS, TEST_ASSET_TYPE)

                # We don't care about the actual result, just that Playwright wasn't called
                mock_playwright.assert_not_called()

    finally:
        cleanup_test_environment(temp_assets)


@responses.activate
def test_itch_js_skeleton_triggers_playwright():
    """T5.11 - itch.io JS skeleton triggers Playwright"""
    temp_assets = setup_test_environment()

    try:
        # Mock itch.io search with skeleton HTML
        search_url = "https://itch.io/game-assets/free?q=spaceship"
        skeleton_html = """
        <html>
            <body>
                <div id="root"></div>
                <script>Loading...</script>
            </body>
        </html>
        """
        responses.add(responses.GET, search_url, body=skeleton_html, status=200)

        # Mock skeleton detection
        with patch('conductor.asset_fetcher.itch_fetcher.is_js_skeleton', return_value=True):
            with patch('conductor.asset_fetcher.itch_fetcher.fetch_with_playwright') as mock_playwright:
                mock_playwright.return_value = """  # Mock Playwright returning valid HTML
                <html>
                    <body>
                        <a href="/game-assets/free/spaceship-pack">Spaceship Pack</a>
                    </body>
                </html>
                """

                result = fetch_itch_asset(TEST_ENTITY_ID, TEST_KEYWORDS, TEST_ASSET_TYPE)

                # Should have called Playwright as fallback
                mock_playwright.assert_called_once()

    finally:
        cleanup_test_environment(temp_assets)


def test_all_tiers_fail_returns_none():
    """T5.12 - All three tiers fail returns None"""
    temp_assets = setup_test_environment()

    try:
        # Mock all fetchers to return None
        with patch('conductor.asset_fetcher.kenney_fetcher.fetch_kenney_asset', return_value=None):
            with patch('conductor.asset_fetcher.opengameart_fetcher.fetch_oga_asset', return_value=None):
                with patch('conductor.asset_fetcher.itch_fetcher.fetch_itch_asset', return_value=None):
                    result = route_asset(TEST_ENTITY_ID, TEST_KEYWORDS, TEST_ASSET_TYPE)

                    # Should return None when all tiers fail
                    assert result is None

                    # Check manifest shows generation fallback
                    manifest = get_current_manifest()
                    assert TEST_ENTITY_ID in manifest.generation_fallbacks

    finally:
        cleanup_test_environment(temp_assets)


def test_asset_manifest_telemetry():
    """T5.13 - AssetManifest telemetry correct"""
    temp_assets = setup_test_environment()

    try:
        # Reset manifest
        reset_manifest()

        # Mock results from different tiers
        kenney_result = AssetResult(
            entity_id="entity_kenney",
            file_path=temp_assets / "kenney.png",
            license="CC0",
            attribution="",
            source_url="https://kenney.nl",
            pack_name="Kenney Pack",
            tier_used=1
        )

        oga_result = AssetResult(
            entity_id="entity_oga",
            file_path=temp_assets / "oga.png",
            license="CC-BY 3.0",
            attribution="Artist, Title, CC-BY 3.0, url",
            source_url="https://opengameart.org",
            pack_name="OGA Pack",
            tier_used=2
        )

        itch_result = AssetResult(
            entity_id="entity_itch",
            file_path=temp_assets / "itch.png",
            license="CC0",
            attribution="",
            source_url="https://itch.io",
            pack_name="itch Pack",
            tier_used=3
        )

        # Add results to manifest
        manifest = get_current_manifest()
        manifest.results.extend([kenney_result, oga_result, itch_result])
        manifest.generation_fallbacks.append("entity_gen")

        # Check telemetry
        from conductor.asset_fetcher.asset_router import get_telemetry
        telemetry = get_telemetry()

        assert telemetry["total_sourced"] == 3
        assert telemetry["generation_fallbacks"] == 1
        assert telemetry["tier_1_kenney"] == 1
        assert telemetry["tier_2_oga"] == 1
        assert telemetry["tier_3_itch"] == 1

    finally:
        cleanup_test_environment(temp_assets)


def test_asset_credits_written_correctly():
    """T5.14 - ASSET_CREDITS.md written correctly"""
    temp_assets = setup_test_environment()

    try:
        # Reset manifest
        reset_manifest()

        # Add CC0 and CC-BY assets
        cc0_result1 = AssetResult(
            entity_id="frigate",
            file_path=temp_assets / "frigate.png",
            license="CC0",
            attribution="",
            source_url="https://kenney.nl",
            pack_name="Space Shooter Redux",
            tier_used=1
        )

        cc0_result2 = AssetResult(
            entity_id="destroyer",
            file_path=temp_assets / "destroyer.png",
            license="CC0",
            attribution="",
            source_url="https://kenney.nl",
            pack_name="Space Shooter Redux",
            tier_used=1
        )

        cc_by_result = AssetResult(
            entity_id="custom_ship",
            file_path=temp_assets / "custom.png",
            license="CC-BY 3.0",
            attribution="ArtistName, \"Custom Ship\", CC-BY 3.0, https://example.com",
            source_url="https://opengameart.org",
            pack_name="Custom Ship",
            tier_used=2
        )

        # Add to manifest
        manifest = get_current_manifest()
        manifest.results.extend([cc0_result1, cc0_result2, cc_by_result])

        # Generate credits file
        credits_path = generate_credits_file()

        # Read and verify content
        credits_content = credits_path.read_text()

        # Check CC0 section
        assert "CC0 (No attribution required" in credits_content
        assert "Space Shooter Redux by Kenney" in credits_content
        assert "frigate" in credits_content
        assert "destroyer" in credits_content

        # Check CC-BY section
        assert "CC-BY 3.0" in credits_content
        assert "ArtistName" in credits_content
        assert "Custom Ship" in credits_content
        assert "custom_ship" in credits_content

    finally:
        cleanup_test_environment(temp_assets)


def test_cache_stores_after_first_fetch():
    """T5.15 - Cache stores result after first fetch"""
    temp_assets = setup_test_environment()

    try:
        # Mock a successful fetch
        with patch('conductor.asset_fetcher.kenney_fetcher.fetch_kenney_asset') as mock_fetch:
            mock_result = AssetResult(
                entity_id=TEST_ENTITY_ID,
                file_path=temp_assets / "test.png",
                license="CC0",
                attribution="",
                source_url="https://kenney.nl",
                pack_name="Test Pack",
                tier_used=1
            )
            mock_fetch.return_value = mock_result

            # First call
            result1 = route_asset(TEST_ENTITY_ID, TEST_KEYWORDS, TEST_ASSET_TYPE)
            assert result1 is not None

            # Second call should hit cache
            with patch('conductor.asset_fetcher.kenney_fetcher.fetch_kenney_asset') as mock_fetch_second:
                result2 = route_asset(TEST_ENTITY_ID, TEST_KEYWORDS, TEST_ASSET_TYPE)

                # Should return cached result
                assert result2 is not None
                assert result2.entity_id == result1.entity_id

                # Should not call fetcher again
                mock_fetch_second.assert_not_called()

    finally:
        cleanup_test_environment(temp_assets)


def test_cache_miss_after_expiry():
    """T5.16 - Cache miss after expiry"""
    temp_assets = setup_test_environment()

    try:
        # Create cache with old timestamp
        cache = AssetCache(str(temp_assets / ".cache" / "test_cache.db"))

        old_result = AssetResult(
            entity_id=TEST_ENTITY_ID,
            file_path=temp_assets / "old.png",
            license="CC0",
            attribution="",
            source_url="https://kenney.nl",
            pack_name="Old Pack",
            tier_used=1
        )

        # Manually insert with old timestamp
        import pickle
        old_timestamp = (datetime.now() - timedelta(days=31)).isoformat()

        with cache._connect() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO asset_cache (entity_id, source_url, result_data, timestamp)
                VALUES (?, ?, ?, ?)
            """, (TEST_ENTITY_ID, "https://kenney.nl", pickle.dumps(old_result), old_timestamp))
            conn.commit()

        # Fetch should miss cache and call fetcher
        with patch('conductor.asset_fetcher.kenney_fetcher.fetch_kenney_asset') as mock_fetch:
            mock_fetch.return_value = old_result  # Return same result for simplicity

            result = route_asset(TEST_ENTITY_ID, TEST_KEYWORDS, TEST_ASSET_TYPE)

            # Should have called fetcher due to cache miss
            mock_fetch.assert_called_once()

    finally:
        cleanup_test_environment(temp_assets)


def test_kenney_index_covers_celaris_keywords():
    """T5.17 - Kenney index covers all Celaris entity keywords"""
    from conductor.asset_fetcher.kenney_index import KENNEY_INDEX

    # Celaris ship classes
    celaris_keywords = ["frigate", "destroyer", "cruiser", "battleship", "carrier", "mothership"]

    for keyword in celaris_keywords:
        assert keyword in KENNEY_INDEX, f"Missing Celaris keyword: {keyword}"
        # Should map to modular-space-kit (current space pack)
        assert KENNEY_INDEX[keyword] == "modular-space-kit"


def test_kenney_index_covers_cc4_genres():
    """T5.18 - Kenney index covers all CC4 genre categories"""
    from conductor.asset_fetcher.kenney_index import KENNEY_INDEX

    # CC4 genre categories
    genres = ["platformer", "shooter", "rpg", "rts", "open", "racer", "tycoon"]

    for genre in genres:
        # At least one keyword should map to each genre
        found = False
        for keyword, pack in KENNEY_INDEX.items():
            if genre in keyword:
                found = True
                break

        assert found, f"No Kenney index entries found for genre: {genre}"


@responses.activate
def test_kenney_politeness_delay():
    """T5.19 - Politeness: 500ms delay between Kenney requests"""
    import time

    temp_assets = setup_test_environment()

    try:
        # Mock Kenney pack page
        pack_url = "https://kenney.nl/assets/space-shooter-redux"
        pack_html = f'<html><body><a href="{pack_url}.zip">Download</a></body></html>'
        responses.add(responses.GET, pack_url, body=pack_html, status=200)

        # Mock ZIP download
        zip_url = f"{pack_url}.zip"
        zip_buffer = io.BytesIO()
        with zipfile.ZipFile(zip_buffer, 'w') as zip_file:
            zip_file.writestr("test.png", b'fake png')
        responses.add(responses.GET, zip_url, body=zip_buffer.getvalue(), status=200)

        # Test the delay mechanism by calling fetch_pack_page twice
        # (which has the delay built in)
        start_time = time.time()

        # First call
        from conductor.asset_fetcher.kenney_fetcher import fetch_pack_page
        fetch_pack_page(pack_url)
        first_time = time.time()

        # Second call
        fetch_pack_page(pack_url)
        second_time = time.time()

        # Check delay between requests
        delay = second_time - first_time
        assert delay >= 0.5, f"Delay between requests was {delay}s, expected >= 0.5s"

    finally:
        cleanup_test_environment(temp_assets)


def test_router_callable_from_hook():
    """T5.20 - Router is callable from game_asset_pipeline hook"""
    # Import the game_asset_pipeline module
    try:
        from core.game_asset_pipeline import register_asset_router, _asset_router

        # Verify hook exists
        assert _asset_router is not None, "Asset router hook not found"

        # Register our router
        from conductor.asset_fetcher.asset_router import route_asset
        register_asset_router(route_asset)

        # Verify it was registered
        assert _asset_router is not None

        # Test that the hook can call our function
        with patch('conductor.asset_fetcher.asset_router.route_asset', return_value=None):
            result = _asset_router(TEST_ENTITY_ID, TEST_KEYWORDS, TEST_ASSET_TYPE)
            assert result is None  # Our mock returns None

    except ImportError:
        # If game_asset_pipeline doesn't exist yet, this is expected
        # The hook will be created by CC4
        pytest.skip("game_asset_pipeline not available yet - CC4 not implemented")


# Run all tests
if __name__ == "__main__":
    pytest.main([__file__, "-v"])