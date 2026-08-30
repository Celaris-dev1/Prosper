import sqlite3
from enum import Enum
from pydantic import BaseModel
from datetime import datetime

DB_PATH = "chat.db"

class ChannelType(str, Enum):
    GLOBAL = "global"
    ZONE = "zone"
    PARTY = "party"

class Message(BaseModel):
    id: int
    user_id: str
    channel_type: ChannelType
    channel_id: str | None = None
    content: str
    created_at: datetime

def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT NOT NULL,
                channel_type TEXT NOT NULL,
                channel_id TEXT,
                content TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        conn.commit()