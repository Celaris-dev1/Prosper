import os
os.environ["DATABASE_URL"] = "sqlite:///:memory:"

import pytest
from fastapi.testclient import TestClient

import database
from app import app


@pytest.fixture(autouse=True)
def setup_db():
    database.init_db()
    yield


client = TestClient(app)


def test_register_success():
    response = client.post(
        "/register", json={"username": "alice", "password": "password123"}
    )
    assert response.status_code == 201
    data = response.json()
    assert data["username"] == "alice"
    assert "id" in data


def test_register_duplicate():
    client.post("/register", json={"username": "bob", "password": "password123"})
    response = client.post(
        "/register", json={"username": "bob", "password": "password123"}
    )
    assert response.status_code == 409


def test_login_success():
    client.post("/register", json={"username": "carol", "password": "password123"})
    response = client.post(
        "/login", json={"username": "carol", "password": "password123"}
    )
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert "refresh_token" in data


def test_login_invalid():
    response = client.post(
        "/login", json={"username": "nonexistent", "password": "wrong"}
    )
    assert response.status_code == 401


def test_refresh_success():
    client.post("/register", json={"username": "dave", "password": "password123"})
    login_resp = client.post(
        "/login", json={"username": "dave", "password": "password123"}
    )
    refresh_token = login_resp.json()["refresh_token"]
    response = client.post("/refresh", json={"refresh_token": refresh_token})
    assert response.status_code == 200
    assert "access_token" in response.json()


def test_refresh_invalid():
    response = client.post("/refresh", json={"refresh_token": "invalid"})
    assert response.status_code == 401


def test_logout():
    client.post("/register", json={"username": "eve", "password": "password123"})
    login_resp = client.post(
        "/login", json={"username": "eve", "password": "password123"}
    )
    access_token = login_resp.json()["access_token"]
    response = client.post("/logout", json={"token": access_token})
    assert response.status_code == 200
