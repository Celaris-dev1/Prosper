import pytest
from fastapi.testclient import TestClient
from design_subagent.main import app

client = TestClient(app)

def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}

def test_valid_genre():
    response = client.get("/design/fantasy")
    assert response.status_code == 200
    data = response.json()
    assert data["genre"] == "fantasy"
    assert "color_palette" in data
    assert "hud_layout" in data
    assert "typography" in data
    assert "asset_prompts" in data

def test_invalid_genre():
    response = client.get("/design/unknown")
    assert response.status_code == 404
    assert response.json()["detail"] == "Genre 'unknown' not found"

def test_list_genres():
    response = client.get("/genres")
    assert response.status_code == 200
    genres = response.json()["genres"]
    assert "fantasy" in genres
    assert "sci-fi" in genres

def test_rate_limit():
    # Reset the request log for this test
    from design_subagent.main import request_log
    request_log.clear()
    # Send 101 requests (limit is 100)
    for _ in range(101):
        response = client.get("/health")
    # The 101st should be 429
    assert response.status_code == 429