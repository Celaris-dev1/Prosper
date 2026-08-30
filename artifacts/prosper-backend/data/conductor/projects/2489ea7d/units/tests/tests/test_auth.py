import requests
import pytest

BASE_URL = "http://localhost:8000/api"

@pytest.fixture
def base_url():
    return BASE_URL

def register_user(base_url, username, password):
    resp = requests.post(f"{base_url}/auth/register", json={"username": username, "password": password})
    return resp

def login_user(base_url, username, password):
    resp = requests.post(f"{base_url}/auth/login", json={"username": username, "password": password})
    return resp

def test_register_success(base_url):
    resp = register_user(base_url, "testuser", "Testpass123!")
    assert resp.status_code == 201
    data = resp.json()
    assert "access_token" in data
    assert "refresh_token" in data

def test_register_duplicate(base_url):
    # First register
    register_user(base_url, "dupuser", "Testpass123!")
    resp = register_user(base_url, "dupuser", "Testpass123!")
    assert resp.status_code == 400

def test_login_success(base_url):
    register_user(base_url, "loginuser", "Testpass123!")
    resp = login_user(base_url, "loginuser", "Testpass123!")
    assert resp.status_code == 200
    data = resp.json()
    assert "access_token" in data

def test_login_invalid_credentials(base_url):
    resp = login_user(base_url, "nonexistent", "wrongpass")
    assert resp.status_code == 401

def test_token_validation(base_url):
    register_user(base_url, "tokenuser", "Testpass123!")
    login_resp = login_user(base_url, "tokenuser", "Testpass123!")
    token = login_resp.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    resp = requests.get(f"{base_url}/auth/me", headers=headers)
    assert resp.status_code == 200
    assert resp.json()["username"] == "tokenuser"

def test_token_missing(base_url):
    resp = requests.get(f"{base_url}/auth/me")
    assert resp.status_code == 401