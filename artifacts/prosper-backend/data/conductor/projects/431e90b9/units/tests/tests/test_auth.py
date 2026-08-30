"""
Integration tests for authentication service.
Run with: pytest tests/test_auth.py -v
Assumes services are running (e.g., via docker-compose).
"""
import os
import requests
import pytest

BASE_URL = os.getenv("AUTH_SERVICE_URL", "http://localhost:8001")
TIMEOUT = 5


def _register_user(username: str, password: str) -> requests.Response:
    """Helper to register a user."""
    return requests.post(
        f"{BASE_URL}/register",
        json={"username": username, "password": password},
        timeout=TIMEOUT,
    )


def _login_user(username: str, password: str) -> requests.Response:
    """Helper to login and get token."""
    return requests.post(
        f"{BASE_URL}/login",
        json={"username": username, "password": password},
        timeout=TIMEOUT,
    )


@pytest.fixture(scope="module")
def unique_user():
    """Generate a unique username for test isolation."""
    import uuid
    return f"test_user_{uuid.uuid4().hex[:8]}"


def test_register_success(unique_user):
    """Valid registration should return 201."""
    resp = _register_user(unique_user, "StrongPass123!")
    assert resp.status_code == 201
    data = resp.json()
    assert "id" in data
    assert data["username"] == unique_user


def test_register_duplicate(unique_user):
    """Registering same username twice should fail."""
    _register_user(unique_user, "StrongPass123!")
    resp = _register_user(unique_user, "AnotherPass1")
    assert resp.status_code == 409


def test_login_success(unique_user):
    """Valid login returns JWT token."""
    _register_user(unique_user, "StrongPass123!")
    resp = _login_user(unique_user, "StrongPass123!")
    assert resp.status_code == 200
    data = resp.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"


def test_login_wrong_password(unique_user):
    """Invalid password should return 401."""
    _register_user(unique_user, "StrongPass123!")
    resp = _login_user(unique_user, "WrongPass1")
    assert resp.status_code == 401


def test_login_missing_fields():
    """Missing fields should return 422."""
    resp = requests.post(f"{BASE_URL}/login", json={}, timeout=TIMEOUT)
    assert resp.status_code == 422


def test_sql_injection_in_login():
    """SQLi attempt should be rejected (no 500)."""
    payload = {"username": "' OR '1'='1", "password": "' OR '1'='1"}
    resp = requests.post(f"{BASE_URL}/login", json=payload, timeout=TIMEOUT)
    # Should not authenticate; likely 401 or 422
    assert resp.status_code in (401, 422)


def test_token_validation(unique_user):
    """Valid token should be accepted on /me."""
    _register_user(unique_user, "StrongPass123!")
    login_resp = _login_user(unique_user, "StrongPass123!")
    token = login_resp.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    resp = requests.get(f"{BASE_URL}/me", headers=headers, timeout=TIMEOUT)
    assert resp.status_code == 200
    assert resp.json()["username"] == unique_user


def test_token_invalid():
    """Invalid token should be rejected."""
    headers = {"Authorization": "Bearer invalid.token.here"}
    resp = requests.get(f"{BASE_URL}/me", headers=headers, timeout=TIMEOUT)
    assert resp.status_code == 401


# Usage example (run manually):
# pytest tests/test_auth.py -v