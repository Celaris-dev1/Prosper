import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.main import app
from app.database import Base, get_db
from app.dependencies import get_current_user

# Setup test database
SQLALCHEMY_DATABASE_URL = "sqlite:///./test_chat.db"
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base.metadata.create_all(bind=engine)

def override_get_db():
    try:
        db = TestingSessionLocal()
        yield db
    finally:
        db.close()

def override_get_current_user():
    return "test_user_123"

app.dependency_overrides[get_db] = override_get_db
app.dependency_overrides[get_current_user] = override_get_current_user

client = TestClient(app)

def test_send_message_global():
    response = client.post(
        "/chat/send",
        json={"channel_type": "global", "content": "Hello world"},
        headers={"Authorization": "Bearer testtoken"}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["content"] == "Hello world"
    assert data["channel_type"] == "global"
    assert data["user_id"] == "test_user_123"

def test_send_message_profanity_filter():
    response = client.post(
        "/chat/send",
        json={"channel_type": "global", "content": "This is a badword1 test"},
        headers={"Authorization": "Bearer testtoken"}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["content"] == "This is a ******* test"

def test_send_message_zone_requires_channel_id():
    response = client.post(
        "/chat/send",
        json={"channel_type": "zone", "content": "Hello zone"},
        headers={"Authorization": "Bearer testtoken"}
    )
    assert response.status_code == 400
    assert response.json()["detail"] == "channel_id required for zone/party"

def test_get_history():
    # Send a message first
    client.post(
        "/chat/send",
        json={"channel_type": "global", "content": "History test"},
        headers={"Authorization": "Bearer testtoken"}
    )
    response = client.get(
        "/chat/history",
        params={"channel_type": "global"},
        headers={"Authorization": "Bearer testtoken"}
    )
    assert response.status_code == 200
    data = response.json()
    assert len(data["messages"]) >= 1
    assert data["messages"][-1]["content"] == "History test"

def test_get_history_zone_without_channel_id():
    response = client.get(
        "/chat/history",
        params={"channel_type": "zone"},
        headers={"Authorization": "Bearer testtoken"}
    )
    assert response.status_code == 400

def test_auth_required():
    response = client.post(
        "/chat/send",
        json={"channel_type": "global", "content": "No auth"},
    )
    assert response.status_code == 401