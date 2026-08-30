import requests
import pytest

BASE_URL = "http://localhost:8000/api"

@pytest.fixture
def base_url():
    return BASE_URL

@pytest.fixture
def auth_token(base_url):
    # Register and login a test user
    username = "playeruser"
    password = "Testpass123!"
    requests.post(f"{base_url}/auth/register", json={"username": username, "password": password})
    resp = requests.post(f"{base_url}/auth/login", json={"username": username, "password": password})
    return resp.json()["access_token"]

def get_player_profile(base_url, token, player_id=None):
    headers = {"Authorization": f"Bearer {token}"}
    if player_id:
        resp = requests.get(f"{base_url}/player/{player_id}", headers=headers)
    else:
        resp = requests.get(f"{base_url}/player/profile", headers=headers)
    return resp

def update_player_profile(base_url, token, update_data):
    headers = {"Authorization": f"Bearer {token}"}
    resp = requests.put(f"{base_url}/player/profile", json=update_data, headers=headers)
    return resp

def test_get_profile(base_url, auth_token):
    resp = get_player_profile(base_url, auth_token)
    assert resp.status_code == 200
    data = resp.json()
    assert "username" in data
    assert "level" in data
    assert "coins" in data

def test_update_profile(base_url, auth_token):
    update_data = {"display_name": "NewName", "avatar": "avatar2.png"}
    resp = update_player_profile(base_url, auth_token, update_data)
    assert resp.status_code == 200
    data = resp.json()
    assert data["display_name"] == "NewName"

def test_idor_get_other_player(base_url, auth_token):
    # Create another player
    username2 = "otherplayer"
    password2 = "Testpass123!"
    requests.post(f"{base_url}/auth/register", json={"username": username2, "password": password2})
    resp2 = requests.post(f"{base_url}/auth/login", json={"username": username2, "password": password2})
    other_token = resp2.json()["access_token"]
    # Get other player's profile by ID (assuming we have ID)
    # First get own profile to see ID structure
    own_resp = get_player_profile(base_url, auth_token)
    own_data = own_resp.json()
    player_id = own_data.get("id")
    if player_id:
        resp = get_player_profile(base_url, auth_token, player_id=player_id)
        assert resp.status_code == 200  # Should be allowed? Actually we are accessing own ID, not other
        # Try to access other player's ID - we need to know other's ID
        # We'll get other player's profile using other token
        other_profile = get_player_profile(base_url, other_token)
        other_id = other_profile.json().get("id")
        if other_id:
            resp = get_player_profile(base_url, auth_token, player_id=other_id)
            assert resp.status_code == 403  # IDOR should be blocked
    else:
        pytest.skip("Player ID not found in response")

def test_update_profile_validation(base_url, auth_token):
    # Invalid data (e.g., empty display_name)
    update_data = {"display_name": ""}
    resp = update_player_profile(base_url, auth_token, update_data)
    assert resp.status_code == 400