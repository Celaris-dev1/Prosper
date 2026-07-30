#!/usr/bin/env python3
"""
Basic functionality test for CC5 Asset Router
Tests the core routing logic without complex mocking
"""

import tempfile
import shutil
from pathlib import Path

# Test the basic imports and functionality
def test_basic_imports():
    """Test that all modules can be imported"""
    try:
        from conductor.asset_fetcher.asset_result import AssetResult, AssetManifest
        from conductor.asset_fetcher.asset_cache import AssetCache
        from conductor.asset_fetcher.asset_router import route_asset, reset_manifest
        from conductor.asset_fetcher.kenney_fetcher import fetch_kenney_asset
        from conductor.asset_fetcher.kenney_index import KENNEY_INDEX

        print("✅ All imports successful")
        return True
    except Exception as e:
        print(f"❌ Import failed: {e}")
        return False


def test_kenney_index():
    """Test that Kenney index has required entries"""
    from conductor.asset_fetcher.kenney_index import KENNEY_INDEX

    required_keywords = ["frigate", "destroyer", "cruiser", "battleship", "carrier", "mothership"]

    for keyword in required_keywords:
        if keyword not in KENNEY_INDEX:
            print(f"❌ Missing keyword in Kenney index: {keyword}")
            return False

    print(f"✅ Kenney index has {len(KENNEY_INDEX)} entries")
    print(f"✅ All required Celaris keywords present")
    return True


def test_asset_result_creation():
    """Test AssetResult dataclass creation"""
    from conductor.asset_fetcher.asset_result import AssetResult
    from pathlib import Path

    try:
        result = AssetResult(
            entity_id="test_entity",
            file_path=Path("/tmp/test.png"),
            license="CC0",
            attribution="",
            source_url="https://kenney.nl",
            pack_name="Test Pack",
            tier_used=1
        )

        assert result.entity_id == "test_entity"
        assert result.license == "CC0"
        assert result.tier_used == 1

        print("✅ AssetResult creation works correctly")
        return True
    except Exception as e:
        print(f"❌ AssetResult creation failed: {e}")
        return False


def test_asset_manifest_creation():
    """Test AssetManifest creation"""
    from conductor.asset_fetcher.asset_result import AssetResult, AssetManifest
    from pathlib import Path

    try:
        manifest = AssetManifest(
            results=[],
            generation_fallbacks=[],
            placeholder_fallbacks=[],
            credits_path=Path("ASSET_CREDITS.md")
        )

        assert len(manifest.results) == 0
        assert len(manifest.generation_fallbacks) == 0

        print("✅ AssetManifest creation works correctly")
        return True
    except Exception as e:
        print(f"❌ AssetManifest creation failed: {e}")
        return False


def test_cache_functionality():
    """Test basic cache functionality"""
    from conductor.asset_fetcher.asset_cache import AssetCache
    from conductor.asset_fetcher.asset_result import AssetResult
    from pathlib import Path

    try:
        # Use temporary cache
        with tempfile.TemporaryDirectory() as temp_dir:
            cache = AssetCache(db_path=Path(temp_dir) / "test_cache.db")

            # Create a test result
            result = AssetResult(
                entity_id="test_entity",
                file_path=Path("/tmp/test.png"),
                license="CC0",
                attribution="",
                source_url="https://kenney.nl",
                pack_name="Test Pack",
                tier_used=1
            )

            # Test cache set and get
            cache.set(result)
            cached_result = cache.get("test_entity", "https://kenney.nl")

            assert cached_result is not None
            assert cached_result.entity_id == "test_entity"

            print("✅ Cache functionality works correctly")
            return True
    except Exception as e:
        print(f"❌ Cache functionality failed: {e}")
        return False


def test_router_fallback():
    """Test that router returns None when all tiers fail"""
    from conductor.asset_fetcher.asset_router import route_asset, reset_manifest

    try:
        # Reset manifest
        reset_manifest()

        # Test with keywords that won't match anything
        result = route_asset("nonexistent_entity", ["nonexistent_keyword"], "2D")

        # Should return None (fall back to generation)
        assert result is None

        print("✅ Router fallback works correctly")
        return True
    except Exception as e:
        print(f"❌ Router fallback failed: {e}")
        return False


def main():
    """Run all basic functionality tests"""
    print("🧪 Running CC5 Basic Functionality Tests")
    print("=" * 50)

    tests = [
        test_basic_imports,
        test_kenney_index,
        test_asset_result_creation,
        test_asset_manifest_creation,
        test_cache_functionality,
        test_router_fallback,
    ]

    passed = 0
    total = len(tests)

    for test in tests:
        if test():
            passed += 1
        print()

    print("=" * 50)
    print(f"📊 Results: {passed}/{total} tests passed")

    if passed == total:
        print("🎉 All basic functionality tests passed!")
        return 0
    else:
        print("❌ Some tests failed")
        return 1


if __name__ == "__main__":
    exit(main())