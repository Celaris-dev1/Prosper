from __future__ import annotations

import enum
from datetime import datetime
from typing import Optional

from sqlalchemy import (
    Column,
    DateTime,
    Enum,
    Float,
    ForeignKey,
    Integer,
    String,
    UniqueConstraint,
    Index,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class FactionType(str, enum.Enum):
    NATION = "nation"
    GUILD = "guild"
    SQUAD = "squad"


class DiplomacyStatus(str, enum.Enum):
    ALLIED = "allied"
    NEUTRAL = "neutral"
    HOSTILE = "hostile"
    WAR = "war"


class Faction(Base):
    __tablename__ = "factions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False, unique=True, index=True)
    description: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    faction_type: Mapped[FactionType] = mapped_column(Enum(FactionType), nullable=False, default=FactionType.GUILD)
    parent_id: Mapped[Optional[int]] = mapped_column(ForeignKey("factions.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    parent: Mapped[Optional[Faction]] = relationship("Faction", remote_side=[id], back_populates="children")
    children: Mapped[list[Faction]] = relationship("Faction", back_populates="parent", cascade="all, delete-orphan")
    members: Mapped[list[FactionMember]] = relationship("FactionMember", back_populates="faction", cascade="all, delete-orphan")
    reputations: Mapped[list[Reputation]] = relationship("Reputation", foreign_keys="Reputation.faction_id", back_populates="faction", cascade="all, delete-orphan")
    diplomacy_out: Mapped[list[Diplomacy]] = relationship("Diplomacy", foreign_keys="Diplomacy.faction_id", back_populates="faction", cascade="all, delete-orphan")
    territories: Mapped[list[Territory]] = relationship("Territory", back_populates="faction", cascade="all, delete-orphan")

    def __repr__(self) -> str:
        return f"<Faction id={self.id} name={self.name!r}>"


class FactionMember(Base):
    __tablename__ = "faction_members"
    __table_args__ = (
        UniqueConstraint("faction_id", "user_id", name="uq_faction_member"),
        Index("ix_faction_member_user", "user_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    faction_id: Mapped[int] = mapped_column(ForeignKey("factions.id"), nullable=False)
    user_id: Mapped[int] = mapped_column(Integer, nullable=False)  # from auth_server
    role: Mapped[str] = mapped_column(String(20), nullable=False, default="member")  # leader, officer, member
    joined_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)

    faction: Mapped[Faction] = relationship("Faction", back_populates="members")

    def __repr__(self) -> str:
        return f"<FactionMember faction={self.faction_id} user={self.user_id} role={self.role!r}>"


class Reputation(Base):
    __tablename__ = "reputations"
    __table_args__ = (
        UniqueConstraint("faction_id", "other_faction_id", name="uq_reputation_pair"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    faction_id: Mapped[int] = mapped_column(ForeignKey("factions.id"), nullable=False)
    other_faction_id: Mapped[int] = mapped_column(ForeignKey("factions.id"), nullable=False)
    value: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    faction: Mapped[Faction] = relationship("Faction", foreign_keys=[faction_id], back_populates="reputations")
    other_faction: Mapped[Faction] = relationship("Faction", foreign_keys=[other_faction_id])

    def __repr__(self) -> str:
        return f"<Reputation {self.faction_id}->{self.other_faction_id}: {self.value}>"


class Diplomacy(Base):
    __tablename__ = "diplomacies"
    __table_args__ = (
        UniqueConstraint("faction_id", "other_faction_id", name="uq_diplomacy_pair"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    faction_id: Mapped[int] = mapped_column(ForeignKey("factions.id"), nullable=False)
    other_faction_id: Mapped[int] = mapped_column(ForeignKey("factions.id"), nullable=False)
    status: Mapped[DiplomacyStatus] = mapped_column(Enum(DiplomacyStatus), nullable=False, default=DiplomacyStatus.NEUTRAL)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    faction: Mapped[Faction] = relationship("Faction", foreign_keys=[faction_id], back_populates="diplomacy_out")
    other_faction: Mapped[Faction] = relationship("Faction", foreign_keys=[other_faction_id])

    def __repr__(self) -> str:
        return f"<Diplomacy {self.faction_id}->{self.other_faction_id}: {self.status}>"


class Territory(Base):
    __tablename__ = "territories"
    __table_args__ = (
        UniqueConstraint("system_id", "planet_id", name="uq_territory_location"),
        Index("ix_territory_system", "system_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    faction_id: Mapped[int] = mapped_column(ForeignKey("factions.id"), nullable=False)
    system_id: Mapped[int] = mapped_column(Integer, nullable=False)  # from world_server
    planet_id: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)  # optional planet
    claimed_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)

    faction: Mapped[Faction] = relationship("Faction", back_populates="territories")

    def __repr__(self) -> str:
        return f"<Territory faction={self.faction_id} system={self.system_id} planet={self.planet_id}>"