import os
import sys
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

# Ensure the project root is in sys.path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database import Base, get_db  # noqa: E402
from app import app  # noqa: E402
from models import User  # noqa: E402

# Setup in-memory SQLite for tests
engine = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base.metadata.create_all(bind=engine)

def override_get_db():
    try:
        db = TestingSessionLocal()
        yield db
    finally:
        db.close()

app.dependency_overrides[get_db] = override_get_db

client = TestClient(app)

@pytest.fixture(autouse=True)
def clean_db():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield

def test_register_success():
    response = client.post("/auth/register", json={"username": "testuser", "password": "Password1"})
    assert response.status_code == 201
    data = response.json()
    assert "access_token" in data
    assert "refresh_token" in data

def test_register_duplicate_username():
    client.post("/auth/register", json={"username": "testuser", "password": "Password1"})
    response = client.post("/auth/register", json={"username": "testuser", "password": "Password2"})
    assert response.status_code == 400
    assert response.json()["detail"] == "Username already taken"

def test_register_weak_password():
    response = client.post("/auth/register", json={"username": "testuser", "password": "weak"})
    assert response.status_code == 422

def test_login_success():
    client.post("/auth/register", json={"username": "testuser", "password": "Password1"})
    response = client.post("/auth/login", json={"username": "testuser", "password": "Password1"})
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert "refresh_token" in data

def test_login_invalid_credentials():
    response = client.post("/auth/login", json={"username": "nonexistent", "password": "WrongPass1"})
    assert response.status_code == 401

def test_refresh_token():
    reg = client.post("/auth/register", json={"username": "testuser", "password": "Password1"})
    refresh_token = reg.json()["refresh_token"]
    response = client.post("/auth/refresh", json={"refresh_token": refresh_token})
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert "refresh_token" in data

def test_refresh_invalid_token():
    response = client.post("/auth/refresh", json={"refresh_token": "invalid.token.here"})
    assert response.status_code == 401

def test_logout_blacklists_access_token():
    reg = client.post("/auth/register", json={"username": "testuser", "password": "Password1"})
    access_token = reg.json()["access_token"]
    headers = {"Authorization": f"Bearer {access_token}"}
    # Access before logout
    me_before = client.get("/auth/me", headers=headers)
    assert me_before.status_code == 200
    # Logout
    logout_resp = client.post("/auth/logout", headers=headers)
    assert logout_resp.status_code == 204
    # Access after logout should fail
    me_after = client.get("/auth/me", headers=headers)
    assert me_after.status_code == 401

def test_me_requires_auth():
    response = client.get("/auth/me")
    assert response.status_code == 403  # No credentials provided

def test_me_with_valid_token():
    reg = client.post("/auth/register", json={"username": "testuser", "password": "Password1"})
    access_token = reg.json()["access_token"]
    headers = {"Authorization": f"Bearer {access_token}"}
    response = client.get("/auth/me", headers=headers)
    assert response.status_code == 200
    assert response.json()["username"] == "testuser"

def test_rate_limit_login():
    # Register a user
    client.post("/auth/register", json={"username": "testuser", "password": "Password1"})
    # Attempt 6 logins (limit is 5/minute)
    for _ in range(5):
        response = client.post("/auth/login", json={"username": "testuser", "password": "Password1"})
        assert response.status_code == 200
    response = client.post("/auth/login", json={"username": "testuser", "password": "Password1"})
    assert response.status_code == 429