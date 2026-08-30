from sqlalchemy import Column, Integer, String, DateTime, Text, Enum
from sqlalchemy.sql import func
from .database import Base
import enum

class ChannelType(str, enum.Enum):
    GLOBAL = "global"
    ZONE = "zone"
    PARTY = "party"

class ChatMessage(Base):
    __tablename__ = "chat_messages"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(String, index=True)
    channel_type = Column(Enum(ChannelType), index=True)
    channel_id = Column(String, nullable=True)
    content = Column(Text)
    created_at = Column(DateTime(timezone=True), server_default=func.now())