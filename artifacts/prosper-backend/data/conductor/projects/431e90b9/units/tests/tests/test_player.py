"""
Integration tests for player service.
Run with: pytest tests/test_player.py -v
"""
import os
import requests
import pytest

AUTH_URL = os.getenv("AUTH_SERVICE_URL", "http://localhost:8001")
PLAYER_URL = os.getenv("PLAYER_SERVICE_URL", "http://localhost:8002")
TIMEOUT = 5


@pytest.fixture(scope="module")
def auth_token():
    """Create a user and return a valid token."""
    import uuid
    username = f"player_test_{uuid.uuid4().hex[:8]}"
    password = "StrongPass123!"
    # Register
    requests.post(f"{AUTH_URL}/register", json={"username": username, "password": password}, timeout=TIMEOUT)
    # Login
    resp = requests.post(f"{AUTH_URL}/login", json={"username": username, "password": password}, timeout=TIMEOUT)
    assert resp.status_code == 200
    return resp.json()["access_token"]


@pytest.fixture(scope="module")
def auth_headers(auth_token):
    return {"Authorization": f"Bearer {auth_token}"}


def test_get_profile(auth_headers):
    """GET /profile should return player data."""
    resp = requests.get(f"{PLAYER_URL}/profile", headers=auth_headers, timeout=TIMEOUT)
    assert resp.status_code == 200
    data = resp.json()
    assert "id" in data
    assert "coins" in data
    assert "inventory" in data


def test_update_profile(auth_headers):
    """PUT /profile should update display name."""
    resp = requests.put(
        f"{PLAYER_URL}/profile",
        headers=auth_headers,
        json={"display_name": "NewName"},
        timeout=TIMEOUT,
    )
    assert resp.status_code == 200
    assert resp.json()["display_name"] == "NewName"


def test_add_coins(auth_headers):
    """POST /coins should add coins."""
    resp = requests.post(
        f"{PLAYER_URL}/coins",
        headers=auth_headers,
        json={"amount": 50},
        timeout=TIMEOUT,
    )
    assert resp.status_code == 200
    assert resp.json()["coins"] >= 50


def test_collect_coin(auth_headers):
    """POST /collect should increment coin count."""
    before = requests.get(f"{PLAYER_URL}/profile", headers=auth_headers, timeout=TIMEOUT).json()["coins"]
    resp = requests.post(f"{PLAYER_URL}/collect", headers=auth_headers, timeout=TIMEOUT)
    assert resp.status_code == 200
    after = resp.json()["coins"]
    assert after == before + 1


def test_add_item(auth_headers):
    """POST /inventory should add item."""
    resp = requests.post(
        f"{PLAYER_URL}/inventory",
        headers=auth_headers,
        json={"item": "sword"},
        timeout=TIMEOUT,
    )
    assert resp.status_code == 200
    assert "sword" in resp.json()["inventory"]


def test_idor_protection(auth_headers):
    """Trying to access another user's profile should be blocked."""
    # Create a second user
    import uuid
    victim_username = f"victim_{uuid.uuid4().hex[:8]}"
    requests.post(f"{AUTH_URL}/register", json={"username": victim_username, "password": "StrongPass123!"}, timeout=TIMEOUT)
    victim_login = requests.post(f"{AUTH_URL}/login", json={"username": victim_username, "password": "StrongPass123!"}, timeout=TIMEOUT)
    victim_token = victim_login.json()["access_token"]
    victim_headers = {"Authorization": f"Bearer {victim_token}"}
    victim_profile = requests.get(f"{PLAYER_URL}/profile", headers=victim_headers, timeout=TIMEOUT).json()
    victim_id = victim_profile["id"]

    # Try to access victim's profile with attacker's token (if endpoint allows ID parameter)
    # If endpoint is /profile/{id}, test that; otherwise assume /profile returns own data only.
    resp = requests.get(f"{PLAYER_URL}/profile/{victim_id}", headers=auth_headers, timeout=TIMEOUT)
    # Should be 403 or 404, not 200
    assert resp.status_code in (403, 404)


def test_sql_injection_in_player_data(auth_headers):
    """SQLi in query params should be rejected."""
    resp = requests.get(f"{PLAYER_URL}/profile?name=' OR '1'='1", headers=auth_headers, timeout=TIMEOUT)
    assert resp.status_code in (400, 422)


# Usage example:
# pytest tests/test_player.py -v