import os
import sys
import pytest
from fastapi.testclient import TestClient

# Ensure the parent directory is in sys.path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import app

client = TestClient(app)

def test_register_success():
    response = client.post("/register", json={"username": "testuser", "password": "Password1"})
    assert response.status_code == 201
    data = response.json()
    assert "access_token" in data
    assert "refresh_token" in data

def test_register_duplicate():
    # Register once
    client.post("/register", json={"username": "dupuser", "password": "Password1"})
    response = client.post("/register", json={"username": "dupuser", "password": "Password1"})
    assert response.status_code == 409

def test_register_invalid_password():
    response = client.post("/register", json={"username": "badpass", "password": "short"})
    assert response.status_code == 422

def test_login_success():
    client.post("/register", json={"username": "loginuser", "password": "Password1"})
    response = client.post("/login", json={"username": "loginuser", "password": "Password1"})
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data

def test_login_wrong_password():
    client.post("/register", json={"username": "wrongpass", "password": "Password1"})
    response = client.post("/login", json={"username": "wrongpass", "password": "WrongPass1"})
    assert response.status_code == 401

def test_refresh_success():
    reg = client.post("/register", json={"username": "refreshuser", "password": "Password1"})
    refresh_token = reg.json()["refresh_token"]
    response = client.post("/refresh", json={"refresh_token": refresh_token})
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data

def test_refresh_invalid():
    response = client.post("/refresh", json={"refresh_token": "invalid"})
    assert response.status_code == 401

def test_logout_and_access():
    reg = client.post("/register", json={"username": "logoutuser", "password": "Password1"})
    access_token = reg.json()["access_token"]
    headers = {"Authorization": f"Bearer {access_token}"}
    # Access before logout
    response = client.get("/me", headers=headers)
    assert response.status_code == 200
    # Logout
    response = client.post("/logout", json={"access_token": access_token})
    assert response.status_code == 204
    # Access after logout should fail
    response = client.get("/me", headers=headers)
    assert response.status_code == 401

def test_rate_limit():
    # Use a unique username to avoid interference
    username = "ratelimituser"
    # Send 6 requests quickly (limit is 5 per minute)
    for i in range(5):
        response = client.post("/register", json={"username": f"{username}{i}", "password": "Password1"})
        assert response.status_code == 201
    # 6th should be rate limited
    response = client.post("/register", json={"username": f"{username}6", "password": "Password1"})
    assert response.status_code == 429