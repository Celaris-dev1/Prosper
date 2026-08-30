"""Tests for the chat system core and API."""
import time

import pytest
from fastapi.testclient import TestClient

from .api import app
from .core import (
    ChannelType,
    ChatService,
    Message,
    MessageStore,
    ProfanityFilter,
    RateLimiter,
    RateLimitExceeded,
)


@pytest.fixture
def client():
    return TestClient(app)


@pytest.fixture
def chat_service():
    return ChatService()


# --- Profanity filter tests ---
def test_profanity_filter_replaces_bad_words():
    pf = ProfanityFilter(bad_words={"bad"})
    filtered, contains = pf.filter("This is a bad word")
    assert contains is True
    assert filtered == "This is a *** word"


def test_profanity_filter_no_bad_words():
    pf = ProfanityFilter(bad_words={"bad"})
    filtered, contains = pf.filter("This is clean")
    assert contains is False
    assert filtered == "This is clean"


# --- Rate limiter tests ---
def test_rate_limiter_allows_under_limit():
    rl = RateLimiter(max_messages=2, window_seconds=60)
    assert rl.is_allowed("user1", ChannelType.GLOBAL, None) is True
    rl.record("user1", ChannelType.GLOBAL, None)
    assert rl.is_allowed("user1", ChannelType.GLOBAL, None) is True
    rl.record("user1", ChannelType.GLOBAL, None)
    assert rl.is_allowed("user1", ChannelType.GLOBAL, None) is False


def test_rate_limiter_resets_after_window():
    rl = RateLimiter(max_messages=1, window_seconds=0.1)
    assert rl.is_allowed("user1", ChannelType.GLOBAL, None) is True
    rl.record("user1", ChannelType.GLOBAL, None)
    assert rl.is_allowed("user1", ChannelType.GLOBAL, None) is False
    time.sleep(0.2)
    assert rl.is_allowed("user1", ChannelType.GLOBAL, None) is True


# --- Message store tests ---
def test_message_store_add_and_get():
    store = MessageStore(max_history=2)
    msg1 = Message("1", ChannelType.GLOBAL, None, "u1", "hello", 100.0)
    msg2 = Message("2", ChannelType.GLOBAL, None, "u2", "world", 101.0)
    msg3 = Message("3", ChannelType.GLOBAL, None, "u3", "again", 102.0)
    store.add(msg1)
    store.add(msg2)
    store.add(msg3)
    history = store.get_history(ChannelType.GLOBAL, None, limit=10)
    assert len(history) == 2
    assert history[0].id == "2"
    assert history[1].id == "3"


# --- ChatService tests ---
def test_send_message_filters_profanity(chat_service):
    msg = chat_service.send_message("u1", ChannelType.GLOBAL, None, "badword1 here")
    assert msg.content == "******* here"
    assert msg.sender_id == "u1"


def test_send_message_rate_limit(chat_service):
    # Override rate limiter to allow only 1 message
    chat_service.rate_limiter = RateLimiter(max_messages=1, window_seconds=60)
    chat_service.send_message("u1", ChannelType.GLOBAL, None, "first")
    with pytest.raises(RateLimitExceeded):
        chat_service.send_message("u1", ChannelType.GLOBAL, None, "second")


def test_get_history_empty(chat_service):
    history = chat_service.get_history(ChannelType.ZONE, "zone1")
    assert history == []


# --- API tests ---
def test_send_message_endpoint(client):
    response = client.post(
        "/chat/send",
        json={"channel_type": "global", "content": "hello"},
        headers={"X-User-ID": "user1"},
    )
    assert response.status_code == 201
    data = response.json()
    assert data["content"] == "hello"
    assert data["sender_id"] == "user1"


def test_send_message_missing_auth(client):
    response = client.post(
        "/chat/send",
        json={"channel_type": "global", "content": "hello"},
    )
    assert response.status_code == 401


def test_send_message_invalid_channel_type(client):
    response = client.post(
        "/chat/send",
        json={"channel_type": "invalid", "content": "hello"},
        headers={"X-User-ID": "user1"},
    )
    assert response.status_code == 422


def test_history_endpoint(client):
    # Send a message first
    client.post(
        "/chat/send",
        json={"channel_type": "global", "content": "test"},
        headers={"X-User-ID": "user1"},
    )
    response = client.get(
        "/chat/history",
        params={"channel_type": "global"},
        headers={"X-User-ID": "user1"},
    )
    assert response.status_code == 200
    data = response.json()
    assert len(data["messages"]) == 1
    assert data["messages"][0]["content"] == "test"