import pytest
from fastapi.testclient import TestClient
from matchmaking_service.main import app
from matchmaking_service.redis_client import get_redis
import fakeredis

@pytest.fixture
def client(monkeypatch):
    fake_redis = fakeredis.FakeRedis(decode_responses=True)
    monkeypatch.setattr("matchmaking_service.redis_client._redis_client", fake_redis)
    # Also patch the matchmaker instance in main
    from matchmaking_service.matchmaker import Matchmaker
    app.dependency_overrides[get_redis] = lambda: fake_redis
    # Recreate matchmaker with fake redis
    import matchmaking_service.main as main
    main.matchmaker = Matchmaker(fake_redis)
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()

def test_join_queue(client):
    response = client.post(
        "/queue/join",
        json={"player_id": "player1", "region": "us-east", "elo": 1200},
        headers={"Authorization": "Bearer player1"}
    )
    assert response.status_code == 200
    assert response.json() == {"status": "joined"}

def test_join_queue_unauthorized(client):
    response = client.post(
        "/queue/join",
        json={"player_id": "player1", "region": "us-east", "elo": 1200}
    )
    assert response.status_code == 401

def test_join_queue_mismatch(client):
    response = client.post(
        "/queue/join",
        json={"player_id": "player2", "region": "us-east", "elo": 1200},
        headers={"Authorization": "Bearer player1"}
    )
    assert response.status_code == 403

def test_queue_status(client):
    client.post(
        "/queue/join",
        json={"player_id": "player1", "region": "us-east", "elo": 1200},
        headers={"Authorization": "Bearer player1"}
    )
    response = client.get("/queue/status/player1", headers={"Authorization": "Bearer player1"})
    assert response.status_code == 200
    assert response.json()["in_queue"] is True

def test_leave_queue(client):
    client.post(
        "/queue/join",
        json={"player_id": "player1", "region": "us-east", "elo": 1200},
        headers={"Authorization": "Bearer player1"}
    )
    response = client.post(
        "/queue/leave",
        json={"player_id": "player1"},
        headers={"Authorization": "Bearer player1"}
    )
    assert response.status_code == 200
    assert response.json() == {"status": "left"}

def test_get_match(client):
    # Manually create a match in redis
    from matchmaking_service.redis_client import get_redis
    r = get_redis()
    r.hset("match:test", mapping={
        "players": '["player1","player2"]',
        "region": "us-east",
        "status": "pending"
    })
    response = client.get("/match/test", headers={"Authorization": "Bearer player1"})
    assert response.status_code == 200
    assert response.json()["match_id"] == "test"
    assert "player1" in response.json()["players"]

def test_get_match_forbidden(client):
    from matchmaking_service.redis_client import get_redis
    r = get_redis()
    r.hset("match:test", mapping={
        "players": '["player1","player2"]',
        "region": "us-east",
        "status": "pending"
    })
    response = client.get("/match/test", headers={"Authorization": "Bearer player3"})
    assert response.status_code == 403