import json
import os
import tempfile
import pytest
from asset_manifest import AssetManifest

class TestAssetManifest:
    def test_create_manifest(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            manifest_path = os.path.join(tmpdir, "manifest.json")
            am = AssetManifest(manifest_path)
            am.add_asset("ship", "sprites/ship.png")
            am.add_asset("laser", "audio/laser.wav")
            am.save()
            assert os.path.exists(manifest_path)
            with open(manifest_path, "r") as f:
                data = json.load(f)
            assert data["assets"]["ship"] == "sprites/ship.png"
            assert data["assets"]["laser"] == "audio/laser.wav"

    def test_load_manifest(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            manifest_path = os.path.join(tmpdir, "manifest.json")
            am = AssetManifest(manifest_path)
            am.add_asset("ship", "sprites/ship.png")
            am.save()
            am2 = AssetManifest(manifest_path)
            am2.load()
            assert am2.get_asset("ship") == "sprites/ship.png"

    def test_missing_asset_raises(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            manifest_path = os.path.join(tmpdir, "manifest.json")
            am = AssetManifest(manifest_path)
            with pytest.raises(KeyError):
                am.get_asset("nonexistent")