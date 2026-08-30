import pytest
from fastapi.testclient import TestClient
from main import app, chat_manager, _rate_limiter

client = TestClient(app)

@pytest.fixture(autouse=True)
def reset_state():
    _rate_limiter.clear()
    chat_manager.clear()
    yield

def test_send_message():
    response = client.post("/rooms/general/messages", json={"sender": "alice", "content": "hello"})
    assert response.status_code == 201
    data = response.json()
    assert data["sender"] == "alice"
    assert data["content"] == "hello"
    assert data["room"] == "general"
    assert "id" in data
    assert "timestamp" in data

def test_get_messages_empty():
    response = client.get("/rooms/empty/messages")
    assert response.status_code == 200
    data = response.json()
    assert data["messages"] == []
    assert data["next_before"] is None

def test_get_messages_after_send():
    client.post("/rooms/test/messages", json={"sender": "bob", "content": "hi"})
    response = client.get("/rooms/test/messages")
    assert response.status_code == 200
    data = response.json()
    assert len(data["messages"]) == 1
    assert data["messages"][0]["sender"] == "bob"

def test_validation_empty_content():
    response = client.post("/rooms/general/messages", json={"sender": "alice", "content": ""})
    assert response.status_code == 422

def test_rate_limit():
    for _ in range(101):
        client.post("/rooms/rate/messages", json={"sender": "x", "content": "y"})
    response = client.post("/rooms/rate/messages", json={"sender": "x", "content": "y"})
    assert response.status_code == 429