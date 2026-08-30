"""
Tests for the Design Subagent service.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fastapi.testclient import TestClient
from main import app

client = TestClient(app)

def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}

def test_palette():
    response = client.get("/palette")
    assert response.status_code == 200
    data = response.json()
    assert "palette" in data
    assert "primary" in data["palette"]
    assert "space_blue" in data["palette"]["primary"]

def test_hud():
    response = client.get("/hud")
    assert response.status_code == 200
    data = response.json()
    assert "layout" in data
    assert "top_bar" in data["layout"]

def test_typography():
    response = client.get("/typography")
    assert response.status_code == 200
    data = response.json()
    assert "typography" in data
    assert "font_family" in data["typography"]

def test_asset_prompts_valid():
    response = client.get("/asset-prompts/ship")
    assert response.status_code == 200
    data = response.json()
    assert data["asset_type"] == "ship"
    assert len(data["prompts"]) > 0

def test_asset_prompts_invalid():
    response = client.get("/asset-prompts/unknown")
    assert response.status_code == 404
    assert "Unknown asset type" in response.json()["detail"]

def test_rate_limiting():
    # Override rate limiter for test
    from main import rate_limiter
    original_max = rate_limiter.max_requests
    rate_limiter.max_requests = 2  # Set low for test
    try:
        # First two requests should be fine
        assert client.get("/palette").status_code == 200
        assert client.get("/palette").status_code == 200
        # Third should be rate limited
        assert client.get("/palette").status_code == 429
    finally:
        rate_limiter.max_requests = original_max
        rate_limiter.requests.clear()