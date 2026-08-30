from __future__ import annotations

from enum import Enum
from typing import Optional

from sqlalchemy import ForeignKey, String, Integer, Enum as SAEnum
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class FactionType(str, Enum):
    NATION = "nation"
    GUILD = "guild"
    SQUAD = "squad"


class DiplomacyState(str, Enum):
    ALLIED = "allied"
    NEUTRAL = "neutral"
    HOSTILE = "hostile"
    WAR = "war"


class Faction(Base):
    __tablename__ = "factions"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(100), unique=True, index=True)
    description: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    type: Mapped[FactionType] = mapped_column(SAEnum(FactionType), default=FactionType.GUILD)
    parent_id: Mapped[Optional[int]] = mapped_column(ForeignKey("factions.id"), nullable=True)

    parent: Mapped[Optional["Faction"]] = relationship(
        remote_side=[id], back_populates="children"
    )
    children: Mapped[list["Faction"]] = relationship(back_populates="parent")

    # Reputation entries where this faction is the target
    reputations: Mapped[list["Reputation"]] = relationship(
        back_populates="faction", foreign_keys="Reputation.faction_id"
    )
    # Diplomacy entries where this faction is the source
    diplomacy_out: Mapped[list["Diplomacy"]] = relationship(
        back_populates="source_faction", foreign_keys="Diplomacy.source_faction_id"
    )
    # Diplomacy entries where this faction is the target
    diplomacy_in: Mapped[list["Diplomacy"]] = relationship(
        back_populates="target_faction", foreign_keys="Diplomacy.target_faction_id"
    )
    # Territory controls
    territory_controls: Mapped[list["TerritoryControl"]] = relationship(
        back_populates="faction"
    )


class Reputation(Base):
    __tablename__ = "reputations"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    player_id: Mapped[int] = mapped_column(index=True)  # from auth_server
    faction_id: Mapped[int] = mapped_column(ForeignKey("factions.id"), index=True)
    value: Mapped[int] = mapped_column(Integer, default=0)

    faction: Mapped["Faction"] = relationship(back_populates="reputations")


class Diplomacy(Base):
    __tablename__ = "diplomacy"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    source_faction_id: Mapped[int] = mapped_column(ForeignKey("factions.id"), index=True)
    target_faction_id: Mapped[int] = mapped_column(ForeignKey("factions.id"), index=True)
    state: Mapped[DiplomacyState] = mapped_column(
        SAEnum(DiplomacyState), default=DiplomacyState.NEUTRAL
    )

    source_faction: Mapped["Faction"] = relationship(
        back_populates="diplomacy_out", foreign_keys=[source_faction_id]
    )
    target_faction: Mapped["Faction"] = relationship(
        back_populates="diplomacy_in", foreign_keys=[target_faction_id]
    )


class TerritoryControl(Base):
    __tablename__ = "territory_controls"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    territory_id: Mapped[int] = mapped_column(index=True)  # from world_server
    faction_id: Mapped[int] = mapped_column(ForeignKey("factions.id"), index=True)
    control_level: Mapped[int] = mapped_column(Integer, default=0)

    faction: Mapped["Faction"] = relationship(back_populates="territory_controls")