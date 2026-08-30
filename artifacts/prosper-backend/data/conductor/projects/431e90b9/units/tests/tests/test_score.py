"""
Integration tests for score service.
Run with: pytest tests/test_score.py -v
"""
import os
import requests
import pytest

AUTH_URL = os.getenv("AUTH_SERVICE_URL", "http://localhost:8001")
SCORE_URL = os.getenv("SCORE_SERVICE_URL", "http://localhost:8004")
TIMEOUT = 5


@pytest.fixture(scope="module")
def auth_token():
    """Create a user and return a valid token."""
    import uuid
    username = f"score_test_{uuid.uuid4().hex[:8]}"
    password = "StrongPass123!"
    requests.post(f"{AUTH_URL}/register", json={"username": username, "password": password}, timeout=TIMEOUT)
    resp = requests.post(f"{AUTH_URL}/login", json={"username": username, "password": password}, timeout=TIMEOUT)
    assert resp.status_code == 200
    return resp.json()["access_token"]


@pytest.fixture(scope="module")
def auth_headers(auth_token):
    return {"Authorization": f"Bearer {auth_token}"}


def test_submit_score(auth_headers):
    """POST /score should accept a score."""
    resp = requests.post(
        f"{SCORE_URL}/score",
        headers=auth_headers,
        json={"level_id": 1, "score": 150},
        timeout=TIMEOUT,
    )
    assert resp.status_code == 201
    data = resp.json()
    assert "id" in data
    assert data["score"] == 150


def test_get_leaderboard(auth_headers):
    """GET /leaderboard should return top scores."""
    # Submit a score first
    requests.post(f"{SCORE_URL}/score", headers=auth_headers, json={"level_id": 1, "score": 200}, timeout=TIMEOUT)
    resp = requests.get(f"{SCORE_URL}/leaderboard", headers=auth_headers, params={"level_id": 1}, timeout=TIMEOUT)
    assert resp.status_code == 200
    data = resp.json()
    assert isinstance(data, list)
    assert len(data) > 0
    # Scores should be sorted descending
    scores = [entry["score"] for entry in data]
    assert scores == sorted(scores, reverse=True)


def test_score_validation(auth_headers):
    """Negative score should be rejected."""
    resp = requests.post(
        f"{SCORE_URL}/score",
        headers=auth_headers,
        json={"level_id": 1, "score": -10},
        timeout=TIMEOUT,
    )
    assert resp.status_code == 422


def test_score_requires_auth():
    """Score submission without token should fail."""
    resp = requests.post(f"{SCORE_URL}/score", json={"level_id": 1, "score": 100}, timeout=TIMEOUT)
    assert resp.status_code in (401, 403)


# Usage example:
# pytest tests/test_score.py -v