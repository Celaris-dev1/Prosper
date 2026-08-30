import requests
import pytest

BASE_URL = "http://localhost:8000/api"

@pytest.fixture
def base_url():
    return BASE_URL

@pytest.fixture
def auth_token(base_url):
    username = "scoreuser"
    password = "Testpass123!"
    requests.post(f"{base_url}/auth/register", json={"username": username, "password": password})
    resp = requests.post(f"{base_url}/auth/login", json={"username": username, "password": password})
    return resp.json()["access_token"]

def test_submit_score(base_url, auth_token):
    headers = {"Authorization": f"Bearer {token}"}
    score_data = {"game_id": "level1", "score": 100}
    resp = requests.post(f"{base_url}/score/submit", json=score_data, headers=headers)
    assert resp.status_code == 201
    data = resp.json()
    assert "score_id" in data

def test_leaderboard(base_url, auth_token):
    headers = {"Authorization": f"Bearer {token}"}
    resp = requests.get(f"{base_url}/score/leaderboard", headers=headers)
    assert resp.status_code == 200
    data = resp.json()
    assert "scores" in data
    assert len(data["scores"]) >= 1

def test_score_validation(base_url, auth_token):
    headers = {"Authorization": f"Bearer {token}"}
    invalid_score = {"game_id": "", "score": -10}
    resp = requests.post(f"{base_url}/score/submit", json=invalid_score, headers=headers)
    assert resp.status_code == 400

def test_score_ownership(base_url, auth_token):
    # Submit a score and verify it's associated with the user
    headers = {"Authorization": f"Bearer {token}"}
    score_data = {"game_id": "level1", "score": 200}
    resp = requests.post(f"{base_url}/score/submit", json=score_data, headers=headers)
    score_id = resp.json()["score_id"]
    # Try to access another user's score (IDOR)
    # Create another user
    username2 = "otherscore"
    password2 = "Testpass123!"
    requests.post(f"{base_url}/auth/register", json={"username": username2, "password": password2})
    resp2 = requests.post(f"{base_url}/auth/login", json={"username": username2, "password": password2})
    other_token = resp2.json()["access_token"]
    other_headers = {"Authorization": f"Bearer {other_token}"}
    # Try to update or delete that score? We'll check if endpoint exists.
    # For now, we just verify that score submission is tied to token.
    # We'll skip IDOR test for score if no update/delete endpoint.
    pytest.skip("Score ownership test skipped - no update/delete endpoint defined")