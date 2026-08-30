import os
import pytest
from app import app, matchmaking_service, _rate_limit_store

# Set a test token
os.environ["MATCHMAKING_API_TOKEN"] = "test-token"

@pytest.fixture
def client():
    app.config["TESTING"] = True
    _rate_limit_store.clear()
    with app.test_client() as client:
        yield client

def test_join_success(client):
    response = client.post("/matchmaking/join",
                           json={"player_id": "player1", "faction": "red", "level": 10},
                           headers={"Authorization": "Bearer test-token"})
    assert response.status_code == 200
    data = response.get_json()
    assert "request_id" in data
    assert data["status"] == "matched"
    assert data["world_id"] in ["world-1", "world-2"]

def test_join_missing_auth(client):
    response = client.post("/matchmaking/join",
                           json={"player_id": "player1", "faction": "red", "level": 10})
    assert response.status_code == 401

def test_join_invalid_payload(client):
    response = client.post("/matchmaking/join",
                           json={"player_id": "", "faction": "green", "level": 200},
                           headers={"Authorization": "Bearer test-token"})
    assert response.status_code == 400

def test_status_success(client):
    # First join
    join_resp = client.post("/matchmaking/join",
                            json={"player_id": "player1", "faction": "red", "level": 10},
                            headers={"Authorization": "Bearer test-token"})
    request_id = join_resp.get_json()["request_id"]
    status_resp = client.get(f"/matchmaking/status/{request_id}",
                             headers={"Authorization": "Bearer test-token"})
    assert status_resp.status_code == 200
    data = status_resp.get_json()
    assert data["request_id"] == request_id
    assert data["status"] == "matched"

def test_status_not_found(client):
    response = client.get("/matchmaking/status/nonexistent",
                          headers={"Authorization": "Bearer test-token"})
    assert response.status_code == 404

def test_cancel_success(client):
    join_resp = client.post("/matchmaking/join",
                            json={"player_id": "player1", "faction": "red", "level": 10},
                            headers={"Authorization": "Bearer test-token"})
    request_id = join_resp.get_json()["request_id"]
    cancel_resp = client.post(f"/matchmaking/cancel/{request_id}",
                              headers={"Authorization": "Bearer test-token"})
    assert cancel_resp.status_code == 200
    assert cancel_resp.get_json()["status"] == "cancelled"

def test_cancel_not_found(client):
    response = client.post("/matchmaking/cancel/nonexistent",
                           headers={"Authorization": "Bearer test-token"})
    assert response.status_code == 404

def test_rate_limit(client):
    # Make 10 requests (the limit)
    for _ in range(10):
        client.post("/matchmaking/join",
                    json={"player_id": "player1", "faction": "red", "level": 10},
                    headers={"Authorization": "Bearer test-token"})
    # 11th should be rate limited
    response = client.post("/matchmaking/join",
                           json={"player_id": "player1", "faction": "red", "level": 10},
                           headers={"Authorization": "Bearer test-token"})
    assert response.status_code == 429