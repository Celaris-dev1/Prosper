from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from .models import (
    Diplomacy,
    DiplomacyState,
    Faction,
    FactionType,
    Reputation,
    TerritoryControl,
)


class FactionService:
    def __init__(self, db: Session):
        self.db = db

    # --- Faction CRUD ---
    def create_faction(
        self,
        name: str,
        description: str | None,
        type: FactionType,
        parent_id: int | None = None,
    ) -> Faction:
        faction = Faction(
            name=name,
            description=description,
            type=type,
            parent_id=parent_id,
        )
        self.db.add(faction)
        self.db.commit()
        self.db.refresh(faction)
        return faction

    def get_faction(self, faction_id: int) -> Faction | None:
        return self.db.get(Faction, faction_id)

    def list_factions(self, type: FactionType | None = None) -> list[Faction]:
        stmt = select(Faction)
        if type:
            stmt = stmt.where(Faction.type == type)
        return list(self.db.scalars(stmt))

    def update_faction(
        self,
        faction_id: int,
        name: str | None = None,
        description: str | None = None,
        type: FactionType | None = None,
        parent_id: int | None = None,
    ) -> Faction | None:
        faction = self.get_faction(faction_id)
        if not faction:
            return None
        if name is not None:
            faction.name = name
        if description is not None:
            faction.description = description
        if type is not None:
            faction.type = type
        if parent_id is not None:
            faction.parent_id = parent_id
        self.db.commit()
        self.db.refresh(faction)
        return faction

    def delete_faction(self, faction_id: int) -> bool:
        faction = self.get_faction(faction_id)
        if not faction:
            return False
        self.db.delete(faction)
        self.db.commit()
        return True

    # --- Reputation ---
    def set_reputation(self, player_id: int, faction_id: int, value: int) -> Reputation:
        stmt = select(Reputation).where(
            Reputation.player_id == player_id,
            Reputation.faction_id == faction_id,
        )
        rep = self.db.scalar(stmt)
        if rep:
            rep.value = value
        else:
            rep = Reputation(player_id=player_id, faction_id=faction_id, value=value)
            self.db.add(rep)
        self.db.commit()
        self.db.refresh(rep)
        return rep

    def get_reputation(self, player_id: int, faction_id: int) -> int:
        stmt = select(Reputation).where(
            Reputation.player_id == player_id,
            Reputation.faction_id == faction_id,
        )
        rep = self.db.scalar(stmt)
        return rep.value if rep else 0

    # --- Diplomacy ---
    def set_diplomacy(
        self,
        source_faction_id: int,
        target_faction_id: int,
        state: DiplomacyState,
    ) -> Diplomacy:
        stmt = select(Diplomacy).where(
            Diplomacy.source_faction_id == source_faction_id,
            Diplomacy.target_faction_id == target_faction_id,
        )
        dip = self.db.scalar(stmt)
        if dip:
            dip.state = state
        else:
            dip = Diplomacy(
                source_faction_id=source_faction_id,
                target_faction_id=target_faction_id,
                state=state,
            )
            self.db.add(dip)
        self.db.commit()
        self.db.refresh(dip)
        return dip

    def get_diplomacy(
        self, source_faction_id: int, target_faction_id: int
    ) -> DiplomacyState | None:
        stmt = select(Diplomacy).where(
            Diplomacy.source_faction_id == source_faction_id,
            Diplomacy.target_faction_id == target_faction_id,
        )
        dip = self.db.scalar(stmt)
        return dip.state if dip else None

    # --- Territory ---
    def assign_territory(
        self, territory_id: int, faction_id: int, control_level: int = 0
    ) -> TerritoryControl:
        stmt = select(TerritoryControl).where(
            TerritoryControl.territory_id == territory_id,
            TerritoryControl.faction_id == faction_id,
        )
        tc = self.db.scalar(stmt)
        if tc:
            tc.control_level = control_level
        else:
            tc = TerritoryControl(
                territory_id=territory_id,
                faction_id=faction_id,
                control_level=control_level,
            )
            self.db.add(tc)
        self.db.commit()
        self.db.refresh(tc)
        return tc

    def get_territory_control(self, territory_id: int) -> TerritoryControl | None:
        stmt = select(TerritoryControl).where(
            TerritoryControl.territory_id == territory_id
        )
        return self.db.scalar(stmt)