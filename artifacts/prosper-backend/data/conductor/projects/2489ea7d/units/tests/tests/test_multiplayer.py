import requests
import pytest
import json
import websockets
import asyncio

BASE_URL = "http://localhost:8000/api"
WS_URL = "ws://localhost:8000/ws"

@pytest.fixture
def base_url():
    return BASE_URL

@pytest.fixture
def auth_token(base_url):
    username = "multiuser"
    password = "Testpass123!"
    requests.post(f"{base_url}/auth/register", json={"username": username, "password": password})
    resp = requests.post(f"{base_url}/auth/login", json={"username": username, "password": password})
    return resp.json()["access_token"]

def test_create_session(base_url, auth_token):
    headers = {"Authorization": f"Bearer {token}"}
    resp = requests.post(f"{base_url}/multiplayer/session", headers=headers)
    assert resp.status_code == 201
    data = resp.json()
    assert "session_id" in data
    assert "players" in data
    assert len(data["players"]) == 1

def test_join_session(base_url, auth_token):
    # Create a session
    headers = {"Authorization": f"Bearer {token}"}
    create_resp = requests.post(f"{base_url}/multiplayer/session", headers=headers)
    session_id = create_resp.json()["session_id"]
    # Join with another user
    username2 = "multiuser2"
    password2 = "Testpass123!"
    requests.post(f"{base_url}/auth/register", json={"username": username2, "password": password2})
    resp2 = requests.post(f"{base_url}/auth/login", json={"username": username2, "password": password2})
    token2 = resp2.json()["access_token"]
    headers2 = {"Authorization": f"Bearer {token2}"}
    join_resp = requests.post(f"{base_url}/multiplayer/session/{session_id}/join", headers=headers2)
    assert join_resp.status_code == 200
    data = join_resp.json()
    assert len(data["players"]) == 2

def test_leave_session(base_url, auth_token):
    # Create session
    headers = {"Authorization": f"Bearer {token}"}
    create_resp = requests.post(f"{base_url}/multiplayer/session", headers=headers)
    session_id = create_resp.json()["session_id"]
    leave_resp = requests.post(f"{base_url}/multiplayer/session/{session_id}/leave", headers=headers)
    assert leave_resp.status_code == 200
    data = leave_resp.json()
    assert len(data["players"]) == 0

def test_websocket_connection(base_url, auth_token):
    # Test WebSocket connection with token
    async def connect():
        async with websockets.connect(f"{WS_URL}?token={auth_token}") as ws:
            await ws.send(json.dumps({"type": "ping"}))
            response = await ws.recv()
            assert json.loads(response)["type"] == "pong"
    asyncio.run(connect())

def test_websocket_unauthorized():
    # Test WebSocket without token
    async def connect():
        with pytest.raises(websockets.exceptions.InvalidStatusCode):
            async with websockets.connect(WS_URL) as ws:
                pass
    asyncio.run(connect())