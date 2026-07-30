#!/usr/bin/env python3
"""
Regression Tests for CC3-SA1 — Roblox Ecosystem
===============================================
Tests the Roblox Open Cloud integration endpoints.
"""
import os
import sys
import json
import asyncio
from pathlib import Path

# Add the backend to path
sys.path.insert(0, '/home/prosper/Desktop/Prosper/artifacts/prosper-backend')

# Mock environment for testing
os.environ['PROSPER_DEV_MODE'] = 'true'
os.environ['PROSPER_SECRET_KEY'] = 'test-secret'

from fastapi.testclient import TestClient
from main import app

# Create test client with authentication headers
class AuthTestClient(TestClient):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.headers.update({"X-Prosper-Secret": "test-secret"})

client = AuthTestClient(app)


def test_roblox_status_without_key():
    """Test /roblox/status without API key configured."""
    # Ensure no key is set
    if 'ROBLOX_API_KEY' in os.environ:
        del os.environ['ROBLOX_API_KEY']

    response = client.get("/roblox/status")
    assert response.status_code == 200
    data = response.json()
    assert data['configured'] == False
    assert data['api_key_set'] == False
    assert 'setup_url' in data
    print("✅ test_roblox_status_without_key passed")


def test_roblox_status_with_key():
    """Test /roblox/status with API key configured."""
    os.environ['ROBLOX_API_KEY'] = 'test-key-123'

    response = client.get("/roblox/status")
    assert response.status_code == 200
    data = response.json()
    assert data['configured'] == True
    assert data['api_key_set'] == True
    print("✅ test_roblox_status_with_key passed")


def test_roblox_build_endpoint():
    """Test /roblox/build endpoint creates a job."""
    os.environ['ROBLOX_API_KEY'] = 'test-key-123'

    response = client.post(
        "/roblox/build",
        json={
            "description": "A simple Roblox obby game",
            "auto_publish": False,
            "generate_assets": False
        }
    )

    assert response.status_code == 200
    data = response.json()
    assert 'job_id' in data
    assert 'spec' in data
    assert 'message' in data
    print("✅ test_roblox_build_endpoint passed")


def test_monetization_preview():
    """Test /roblox/monetization/preview endpoint."""
    response = client.post(
        "/roblox/monetization/preview",
        json={
            "game_spec": {
                "title": "Test Game",
                "genre": "rpg",
                "monetization": {
                    "channels": ["GAMEPASS", "DEVELOPER_PRODUCT"]
                }
            }
        }
    )

    assert response.status_code == 200
    data = response.json()
    assert 'channels' in data
    assert 'gamepasses' in data
    assert 'products' in data
    assert 'files' in data
    assert len(data['files']) > 0
    print("✅ test_monetization_preview passed")


def test_datastore_generate():
    """Test /roblox/datastore/generate endpoint."""
    response = client.post(
        "/roblox/datastore/generate",
        json={
            "game_spec": {
                "title": "Test RPG",
                "genre": "rpg"
            },
            "enable_backup_store": True,
            "auto_save_interval": 60,
            "session_lock": True
        }
    )

    assert response.status_code == 200
    data = response.json()
    assert 'datastore_name' in data
    assert 'schema_version' in data
    assert 'files' in data
    assert len(data['files']) > 0
    print("✅ test_datastore_generate passed")


def test_regional_pricing():
    """Test /roblox/pricing/regional endpoint."""
    response = client.post(
        "/roblox/pricing/regional",
        json={
            "base_robux_price": 100,
            "game_spec": {
                "title": "Test Game"
            }
        }
    )

    assert response.status_code == 200
    data = response.json()
    assert 'base_price_robux' in data
    assert 'pricing_table' in data
    assert 'lua_module' in data
    assert 'report_markdown' in data
    print("✅ test_regional_pricing passed")


def test_subscription_generate():
    """Test /roblox/subscription/generate endpoint."""
    response = client.post(
        "/roblox/subscription/generate",
        json={
            "game_spec": {
                "title": "Test Game"
            }
        }
    )

    assert response.status_code == 200
    data = response.json()
    assert 'tiers' in data
    assert 'files' in data
    assert len(data['files']) > 0
    print("✅ test_subscription_generate passed")


def test_creator_rewards_analyze():
    """Test /roblox/creator-rewards/analyze endpoint."""
    response = client.post(
        "/roblox/creator-rewards/analyze",
        json={
            "game_spec": {
                "title": "Test Game",
                "genre": "rpg"
            },
            "current_session_minutes": 8.0,
            "ccu": 100,
            "paying_ratio": 0.05
        }
    )

    assert response.status_code == 200
    data = response.json()
    # Should return analysis data
    assert isinstance(data, dict)
    print("✅ test_creator_rewards_analyze passed")


def test_ugc_generate():
    """Test /roblox/ugc/generate endpoint."""
    response = client.post(
        "/roblox/ugc/generate",
        json={
            "game_spec": {
                "title": "Test Game",
                "genre": "rpg"
            },
            "num_items": 3
        }
    )

    assert response.status_code == 200
    data = response.json()
    assert 'concepts' in data
    assert 'files' in data
    print("✅ test_ugc_generate passed")


def test_live_ops_plan():
    """Test /roblox/live-ops/plan endpoint."""
    response = client.post(
        "/roblox/live-ops/plan",
        json={
            "game_spec": {
                "title": "Test Game"
            },
            "weeks": 12
        }
    )

    assert response.status_code == 200
    data = response.json()
    assert 'game_title' in data
    assert 'weeks' in data
    assert 'events' in data
    print("✅ test_live_ops_plan passed")


if __name__ == "__main__":
    print("Running CC3-SA1 Roblox Ecosystem Regression Tests...")
    print("=" * 60)

    tests = [
        test_roblox_status_without_key,
        test_roblox_status_with_key,
        test_roblox_build_endpoint,
        test_monetization_preview,
        test_datastore_generate,
        test_regional_pricing,
        test_subscription_generate,
        test_creator_rewards_analyze,
        test_ugc_generate,
        test_live_ops_plan,
    ]

    passed = 0
    failed = 0

    for test in tests:
        try:
            test()
            passed += 1
        except Exception as e:
            print(f"❌ {test.__name__} failed: {e}")
            failed += 1

    print("=" * 60)
    print(f"Results: {passed} passed, {failed} failed")

    # Write results to JSON
    results = {
        "total": len(tests),
        "passed": passed,
        "failed": failed,
        "tests": [
            {
                "name": test.__name__,
                "status": "passed" if test in [t for t in tests[:passed]] else "failed"
            }
            for test in tests
        ]
    }

    with open('/home/prosper/Desktop/Prosper/TEST_RESULTS_CC3_SA1.json', 'w') as f:
        json.dump(results, f, indent=2)

    sys.exit(0 if failed == 0 else 1)
