from sqlalchemy import Column, String, Integer, DateTime, ForeignKey, Enum, UniqueConstraint
from sqlalchemy.orm import declarative_base, relationship
from sqlalchemy.dialects.postgresql import UUID
import uuid
from datetime import datetime

Base = declarative_base()

class FactionType(str, Enum):
    NATION = "nation"
    GUILD = "guild"
    SQUAD = "squad"

class MemberRole(str, Enum):
    LEADER = "leader"
    OFFICER = "officer"
    MEMBER = "member"

class DiplomacyStatus(str, Enum):
    ALLIANCE = "alliance"
    WAR = "war"
    NEUTRAL = "neutral"
    NON_AGGRESSION = "non_aggression"

class Faction(Base):
    __tablename__ = "factions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(100), nullable=False, unique=True)
    type = Column(Enum(FactionType), nullable=False)
    parent_id = Column(UUID(as_uuid=True), ForeignKey("factions.id"), nullable=True)
    leader_id = Column(String(50), nullable=False)  # player ID from auth server
    description = Column(String(500), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    parent = relationship("Faction", remote_side=[id], backref="children")
    members = relationship("FactionMember", back_populates="faction", cascade="all, delete-orphan")
    territories = relationship("Territory", back_populates="owner_faction", cascade="all, delete-orphan")

class FactionMember(Base):
    __tablename__ = "faction_members"
    __table_args__ = (UniqueConstraint("faction_id", "player_id", name="uq_faction_player"),)

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    faction_id = Column(UUID(as_uuid=True), ForeignKey("factions.id"), nullable=False)
    player_id = Column(String(50), nullable=False)
    role = Column(Enum(MemberRole), default=MemberRole.MEMBER, nullable=False)
    joined_at = Column(DateTime, default=datetime.utcnow)

    faction = relationship("Faction", back_populates="members")

class Reputation(Base):
    __tablename__ = "reputations"
    __table_args__ = (UniqueConstraint("faction_id", "player_id", name="uq_reputation_faction_player"),)

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    faction_id = Column(UUID(as_uuid=True), ForeignKey("factions.id"), nullable=False)
    player_id = Column(String(50), nullable=False)
    value = Column(Integer, default=0, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    faction = relationship("Faction")

class Diplomacy(Base):
    __tablename__ = "diplomacies"
    __table_args__ = (UniqueConstraint("faction_a_id", "faction_b_id", name="uq_diplomacy_pair"),)

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    faction_a_id = Column(UUID(as_uuid=True), ForeignKey("factions.id"), nullable=False)
    faction_b_id = Column(UUID(as_uuid=True), ForeignKey("factions.id"), nullable=False)
    status = Column(Enum(DiplomacyStatus), default=DiplomacyStatus.NEUTRAL, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    faction_a = relationship("Faction", foreign_keys=[faction_a_id])
    faction_b = relationship("Faction", foreign_keys=[faction_b_id])

class Territory(Base):
    __tablename__ = "territories"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(100), nullable=False, unique=True)
    faction_id = Column(UUID(as_uuid=True), ForeignKey("factions.id"), nullable=False)
    location = Column(String(200), nullable=False)  # e.g., "sector:1:2:3"
    claimed_at = Column(DateTime, default=datetime.utcnow)

    owner_faction = relationship("Faction", back_populates="territories")