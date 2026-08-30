import requests
import pytest

BASE_URL = "http://localhost:8000/api"

@pytest.fixture
def base_url():
    return BASE_URL

@pytest.fixture
def auth_token(base_url):
    username = "gameuser"
    password = "Testpass123!"
    requests.post(f"{base_url}/auth/register", json={"username": username, "password": password})
    resp = requests.post(f"{base_url}/auth/login", json={"username": username, "password": password})
    return resp.json()["access_token"]

def test_get_game_state(base_url, auth_token):
    headers = {"Authorization": f"Bearer {token}"}
    resp = requests.get(f"{base_url}/game/state", headers=headers)
    assert resp.status_code == 200
    data = resp.json()
    assert "level" in data
    assert "player_position" in data
    assert "coins" in data

def test_submit_action(base_url, auth_token):
    headers = {"Authorization": f"Bearer {token}"}
    action = {"action": "move", "direction": "right", "timestamp": 123456}
    resp = requests.post(f"{base_url}/game/action", json=action, headers=headers)
    assert resp.status_code == 200
    data = resp.json()
    assert "updated_state" in data

def test_action_invalid(base_url, auth_token):
    headers = {"Authorization": f"Bearer {token}"}
    action = {"action": "fly", "direction": "up"}  # invalid action
    resp = requests.post(f"{base_url}/game/action", json=action, headers=headers)
    assert resp.status_code == 400

def test_progression(base_url, auth_token):
    # Simulate collecting coins and defeating enemies to level up
    # This is a simplified test; we assume the game service handles progression
    headers = {"Authorization": f"Bearer {token}"}
    # Send multiple actions
    for _ in range(5):
        action = {"action": "collect_coin", "position": {"x": 10, "y": 20}}
        requests.post(f"{base_url}/game/action", json=action, headers=headers)
    resp = requests.get(f"{base_url}/game/state", headers=headers)
    data = resp.json()
    assert data["level"] >= 1
    assert data["coins"] >= 5