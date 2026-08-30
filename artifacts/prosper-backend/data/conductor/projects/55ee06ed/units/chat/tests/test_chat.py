"""Tests for the chat service."""
import pytest
from chat_service.app import create_app
from chat_service.models import Message
from chat_service.storage import MessageStore


@pytest.fixture
def client():
    app = create_app()
    app.config["TESTING"] = True
    with app.test_client() as client:
        yield client


def test_health(client):
    resp = client.get("/api/chat/health")
    assert resp.status_code == 200
    assert resp.get_json() == {"status": "ok"}


def test_create_message(client):
    resp = client.post("/api/chat/messages", json={
        "sender_id": "player1",
        "content": "Hello world",
        "channel": "global",
    })
    assert resp.status_code == 201
    data = resp.get_json()
    assert data["sender_id"] == "player1"
    assert data["content"] == "Hello world"
    assert data["channel"] == "global"
    assert "id" in data
    assert "timestamp" in data


def test_create_message_invalid(client):
    resp = client.post("/api/chat/messages", json={"sender_id": "", "content": "hi"})
    assert resp.status_code == 400
    assert "error" in resp.get_json()


def test_list_messages(client):
    # Create two messages
    client.post("/api/chat/messages", json={"sender_id": "a", "content": "first"})
    client.post("/api/chat/messages", json={"sender_id": "b", "content": "second"})
    resp = client.get("/api/chat/messages?channel=global&limit=10")
    assert resp.status_code == 200
    data = resp.get_json()
    assert len(data) == 2
    # Newest first
    assert data[0]["content"] == "second"


def test_list_messages_invalid_channel(client):
    resp = client.get("/api/chat/messages?channel=invalid")
    assert resp.status_code == 400


def test_delete_message(client):
    create_resp = client.post("/api/chat/messages", json={"sender_id": "a", "content": "temp"})
    msg_id = create_resp.get_json()["id"]
    resp = client.delete(f"/api/chat/messages/{msg_id}")
    assert resp.status_code == 200
    # Verify deletion
    resp2 = client.delete(f"/api/chat/messages/{msg_id}")
    assert resp2.status_code == 404


def test_rate_limit(client):
    # Send more than 30 requests quickly
    for _ in range(31):
        resp = client.get("/api/chat/health")
    assert resp.status_code == 429