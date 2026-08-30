"""Tests for the design subagent service."""
import pytest
from fastapi.testclient import TestClient
from design_subagent.main import app
from design_subagent.palette import get_palette
from design_subagent.hud import get_hud_layout
from design_subagent.typography import get_typography
from design_subagent.asset_prompts import get_asset_prompt
from design_subagent.genres import SUPPORTED_GENRES, SUPPORTED_ASSET_TYPES

client = TestClient(app)

# Test API key
API_KEY = "dev-key-change-me"  # matches default in config

def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}

def test_palette_endpoint_success():
    response = client.post(
        "/palette",
        json={"genre": "fantasy"},
        headers={"X-API-Key": API_KEY},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["genre"] == "fantasy"
    assert len(data["palette"]) == 5
    assert data["description"]

def test_palette_endpoint_invalid_genre():
    response = client.post(
        "/palette",
        json={"genre": "unknown"},
        headers={"X-API-Key": API_KEY},
    )
    assert response.status_code == 400
    assert "Unsupported genre" in response.json()["detail"]

def test_palette_endpoint_missing_api_key():
    response = client.post("/palette", json={"genre": "fantasy"})
    assert response.status_code == 401

def test_hud_endpoint_success():
    response = client.post(
        "/hud",
        json={"genre": "sci-fi"},
        headers={"X-API-Key": API_KEY},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["genre"] == "sci-fi"
    assert "health_bar" in data["layout"]

def test_typography_endpoint_success():
    response = client.post(
        "/typography",
        json={"genre": "horror"},
        headers={"X-API-Key": API_KEY},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["genre"] == "horror"
    assert "font_family" in data["fonts"]

def test_asset_prompt_endpoint_success():
    response = client.post(
        "/asset-prompt",
        json={"genre": "cyberpunk", "asset_type": "character"},
        headers={"X-API-Key": API_KEY},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["genre"] == "cyberpunk"
    assert data["asset_type"] == "character"
    assert "cyberpunk" in data["prompt"]

def test_asset_prompt_invalid_asset_type():
    response = client.post(
        "/asset-prompt",
        json={"genre": "fantasy", "asset_type": "weapon"},
        headers={"X-API-Key": API_KEY},
    )
    assert response.status_code == 400
    assert "Unsupported asset type" in response.json()["detail"]

# Unit tests for pure functions
@pytest.mark.parametrize("genre", SUPPORTED_GENRES)
def test_get_palette_all_genres(genre):
    result = get_palette(genre)
    assert len(result["palette"]) == 5
    assert result["description"]

@pytest.mark.parametrize("genre", SUPPORTED_GENRES)
def test_get_hud_layout_all_genres(genre):
    layout = get_hud_layout(genre)
    assert "health_bar" in layout

@pytest.mark.parametrize("genre", SUPPORTED_GENRES)
def test_get_typography_all_genres(genre):
    fonts = get_typography(genre)
    assert "font_family" in fonts

@pytest.mark.parametrize("genre", SUPPORTED_GENRES)
@pytest.mark.parametrize("asset_type", SUPPORTED_ASSET_TYPES)
def test_get_asset_prompt_all_combinations(genre, asset_type):
    prompt = get_asset_prompt(genre, asset_type)
    assert genre in prompt
    assert asset_type in prompt

def test_invalid_genre_raises():
    with pytest.raises(ValueError):
        get_palette("invalid")
    with pytest.raises(ValueError):
        get_hud_layout("invalid")
    with pytest.raises(ValueError):
        get_typography("invalid")
    with pytest.raises(ValueError):
        get_asset_prompt("invalid", "character")