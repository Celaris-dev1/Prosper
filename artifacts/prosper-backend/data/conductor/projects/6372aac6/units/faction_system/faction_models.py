from sqlalchemy import Column, Integer, String, ForeignKey, Enum, JSON, DateTime
from sqlalchemy.orm import relationship
from persistence_layer import Base
import enum
import datetime

class FactionType(enum.Enum):
    NATION = "nation"
    GUILD = "guild"
    SQUAD = "squad"

class ReputationLevel(enum.Enum):
    HOSTILE = -2
    UNFRIENDLY = -1
    NEUTRAL = 0
    FRIENDLY = 1
    ALLIED = 2

class DiplomacyStatus(enum.Enum):
    WAR = "war"
    PEACE = "peace"
    ALLIANCE = "alliance"
    NON_AGGRESSION = "non_aggression"

class Faction(Base):
    __tablename__ = "factions"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, nullable=False)
    type = Column(Enum(FactionType), nullable=False)
    parent_id = Column(Integer, ForeignKey("factions.id"), nullable=True)
    members = Column(JSON, default=list)  # list of user ids
    reputation = Column(JSON, default=dict)  # faction_id -> ReputationLevel
    diplomacy = Column(JSON, default=dict)  # faction_id -> DiplomacyStatus
    territory_ids = Column(JSON, default=list)  # list of territory ids
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow)

    parent = relationship("Faction", remote_side=[id], backref="children")

class Territory(Base):
    __tablename__ = "territories"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    controlling_faction_id = Column(Integer, ForeignKey("factions.id"), nullable=True)
    contested_by = Column(JSON, default=list)  # list of faction ids
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow)