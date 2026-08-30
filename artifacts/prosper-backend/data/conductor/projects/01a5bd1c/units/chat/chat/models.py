"""Data models for the chat service."""
from dataclasses import dataclass, field
from typing import Dict, List, Optional
import time


@dataclass
class User:
    """Represents a chat user."""
    username: str
    password_hash: str
    salt: str
    created_at: float = field(default_factory=time.time)


@dataclass
class Channel:
    """Represents a chat channel."""
    channel_id: str
    name: str
    created_by: str
    created_at: float = field(default_factory=time.time)
    messages: List["Message"] = field(default_factory=list)


@dataclass
class Message:
    """Represents a chat message."""
    message_id: str
    channel_id: str
    sender: str
    content: str
    timestamp: float = field(default_factory=time.time)


@dataclass
class Token:
    """Represents an authentication token."""
    token: str
    username: str
    expires_at: float