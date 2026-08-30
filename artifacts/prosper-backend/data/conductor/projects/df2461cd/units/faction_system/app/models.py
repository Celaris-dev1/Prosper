from sqlalchemy import Column, Integer, String, ForeignKey, Enum, Float, DateTime, Boolean
from sqlalchemy.orm import relationship, declarative_base
from sqlalchemy.sql import func
import enum

Base = declarative_base()

class FactionType(str, enum.Enum):
    NATION = "nation"
    GUILD = "guild"
    SQUAD = "squad"

class MemberRole(str, enum.Enum):
    LEADER = "leader"
    OFFICER = "officer"
    MEMBER = "member"

class DiplomacyStatus(str, enum.Enum):
    ALLIED = "allied"
    NEUTRAL = "neutral"
    HOSTILE = "hostile"

class Faction(Base):
    __tablename__ = "factions"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(64), unique=True, nullable=False, index=True)
    type = Column(Enum(FactionType), nullable=False)
    parent_id = Column(Integer, ForeignKey("factions.id"), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    parent = relationship("Faction", remote_side=[id], backref="children")
    members = relationship("Member", back_populates="faction", cascade="all, delete-orphan")
    diplomacy_relations = relationship("Diplomacy", back_populates="faction", foreign_keys="Diplomacy.faction_id")
    territories = relationship("Territory", back_populates="faction")

class Member(Base):
    __tablename__ = "members"
    id = Column(Integer, primary_key=True, index=True)
    faction_id = Column(Integer, ForeignKey("factions.id"), nullable=False)
    player_id = Column(Integer, nullable=False, index=True)  # from auth_server
    role = Column(Enum(MemberRole), default=MemberRole.MEMBER, nullable=False)
    joined_at = Column(DateTime(timezone=True), server_default=func.now())

    faction = relationship("Faction", back_populates="members")

class Diplomacy(Base):
    __tablename__ = "diplomacy"
    id = Column(Integer, primary_key=True, index=True)
    faction_id = Column(Integer, ForeignKey("factions.id"), nullable=False)
    other_faction_id = Column(Integer, ForeignKey("factions.id"), nullable=False)
    status = Column(Enum(DiplomacyStatus), default=DiplomacyStatus.NEUTRAL, nullable=False)
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    faction = relationship("Faction", foreign_keys=[faction_id], back_populates="diplomacy_relations")
    other_faction = relationship("Faction", foreign_keys=[other_faction_id])

class Territory(Base):
    __tablename__ = "territories"
    id = Column(Integer, primary_key=True, index=True)
    faction_id = Column(Integer, ForeignKey("factions.id"), nullable=False)
    system_name = Column(String(64), nullable=False, unique=True, index=True)
    claimed_at = Column(DateTime(timezone=True), server_default=func.now())

    faction = relationship("Faction", back_populates="territories")

class Reputation(Base):
    __tablename__ = "reputations"
    id = Column(Integer, primary_key=True, index=True)
    player_id = Column(Integer, nullable=False, index=True)
    faction_id = Column(Integer, ForeignKey("factions.id"), nullable=False)
    value = Column(Float, default=0.0, nullable=False)
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    faction = relationship("Faction")