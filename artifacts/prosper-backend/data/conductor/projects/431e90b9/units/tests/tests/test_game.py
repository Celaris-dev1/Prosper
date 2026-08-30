"""
Integration tests for game service.
Run with: pytest tests/test_game.py -v
"""
import os
import requests
import pytest

AUTH_URL = os.getenv("AUTH_SERVICE_URL", "http://localhost:8001")
GAME_URL = os.getenv("GAME_SERVICE_URL", "http://localhost:8003")
TIMEOUT = 5


@pytest.fixture(scope="module")
def auth_token():
    """Create a user and return a valid token."""
    import uuid
    username = f"game_test_{uuid.uuid4().hex[:8]}"
    password = "StrongPass123!"
    requests.post(f"{AUTH_URL}/register", json={"username": username, "password": password}, timeout=TIMEOUT)
    resp = requests.post(f"{AUTH_URL}/login", json={"username": username, "password": password}, timeout=TIMEOUT)
    assert resp.status_code == 200
    return resp.json()["access_token"]


@pytest.fixture(scope="module")
def auth_headers(auth_token):
    return {"Authorization": f"Bearer {auth_token}"}


def test_start_level(auth_headers):
    """POST /level/start should return a level state."""
    resp = requests.post(f"{GAME_URL}/level/start", headers=auth_headers, json={"level_id": 1}, timeout=TIMEOUT)
    assert resp.status_code == 200
    data = resp.json()
    assert "level_id" in data
    assert "enemies" in data
    assert "coins" in data


def test_complete_level(auth_headers):
    """POST /level/complete should mark level complete."""
    # Start a level first
    start = requests.post(f"{GAME_URL}/level/start", headers=auth_headers, json={"level_id": 1}, timeout=TIMEOUT)
    assert start.status_code == 200
    level_id = start.json()["level_id"]
    resp = requests.post(
        f"{GAME_URL}/level/complete",
        headers=auth_headers,
        json={"level_id": level_id, "score": 100},
        timeout=TIMEOUT,
    )
    assert resp.status_code == 200
    assert resp.json()["completed"] is True


def test_defeat_enemy(auth_headers):
    """POST /enemy/defeat should update enemy state."""
    # Start a level to get enemies
    start = requests.post(f"{GAME_URL}/level/start", headers=auth_headers, json={"level_id": 1}, timeout=TIMEOUT)
    enemies = start.json()["enemies"]
    enemy_id = enemies[0]["id"]
    resp = requests.post(
        f"{GAME_URL}/enemy/defeat",
        headers=auth_headers,
        json={"enemy_id": enemy_id},
        timeout=TIMEOUT,
    )
    assert resp.status_code == 200
    assert resp.json()["defeated"] is True


def test_invalid_level_id(auth_headers):
    """Non-existent level should return 404."""
    resp = requests.post(f"{GAME_URL}/level/start", headers=auth_headers, json={"level_id": 9999}, timeout=TIMEOUT)
    assert resp.status_code == 404


def test_game_state_requires_auth():
    """Endpoint should require token."""
    resp = requests.post(f"{GAME_URL}/level/start", json={"level_id": 1}, timeout=TIMEOUT)
    assert resp.status_code in (401, 403)


# Usage example:
# pytest tests/test_game.py -v