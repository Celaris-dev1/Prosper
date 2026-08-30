import pytest
from fastapi.testclient import TestClient
from app.main import app, register_limiter, login_limiter, refresh_limiter
from app.database import db

@pytest.fixture(autouse=True)
def reset_state():
    # Reset database
    db._users.clear()
    db._blacklist.clear()
    # Reset rate limiters
    register_limiter.requests.clear()
    login_limiter.requests.clear()
    refresh_limiter.requests.clear()
    yield

client = TestClient(app)

def test_register_success():
    response = client.post("/register", json={"username": "alice", "password": "password123"})
    assert response.status_code == 201
    data = response.json()
    assert "access_token" in data
    assert "refresh_token" in data
    assert data["token_type"] == "bearer"

def test_register_duplicate():
    client.post("/register", json={"username": "alice", "password": "password123"})
    response = client.post("/register", json={"username": "alice", "password": "password123"})
    assert response.status_code == 409

def test_login_success():
    client.post("/register", json={"username": "alice", "password": "password123"})
    response = client.post("/login", json={"username": "alice", "password": "password123"})
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert "refresh_token" in data

def test_login_wrong_password():
    client.post("/register", json={"username": "alice", "password": "password123"})
    response = client.post("/login", json={"username": "alice", "password": "wrongpassword"})
    assert response.status_code == 401

def test_refresh_success():
    reg = client.post("/register", json={"username": "alice", "password": "password123"}).json()
    refresh_token = reg["refresh_token"]
    response = client.post("/refresh", json={"refresh_token": refresh_token})
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert "refresh_token" in data

def test_refresh_invalid():
    response = client.post("/refresh", json={"refresh_token": "invalid"})
    assert response.status_code == 401

def test_logout_success():
    reg = client.post("/register", json={"username": "alice", "password": "password123"}).json()
    access_token = reg["access_token"]
    headers = {"Authorization": f"Bearer {access_token}"}
    response = client.post("/logout", headers=headers)
    assert response.status_code == 200
    assert response.json()["message"] == "Successfully logged out"

def test_logout_invalid_token():
    headers = {"Authorization": "Bearer invalid"}
    response = client.post("/logout", headers=headers)
    assert response.status_code == 401

def test_rate_limit_register():
    for i in range(5):
        response = client.post("/register", json={"username": f"user{i}", "password": "password123"})
        assert response.status_code == 201
    response = client.post("/register", json={"username": "user5", "password": "password123"})
    assert response.status_code == 429

def test_rate_limit_login():
    client.post("/register", json={"username": "alice", "password": "password123"})
    for _ in range(5):
        response = client.post("/login", json={"username": "alice", "password": "password123"})
        assert response.status_code == 200
    response = client.post("/login", json={"username": "alice", "password": "password123"})
    assert response.status_code == 429