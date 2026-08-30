from sqlalchemy.orm import Session
from .faction_models import Faction, Territory, FactionType, ReputationLevel, DiplomacyStatus
from persistence_layer import SessionLocal
from fastapi import HTTPException
from typing import Optional, List

class FactionService:
    def __init__(self, db: Session):
        self.db = db

    def create_faction(self, name: str, type: FactionType, parent_id: Optional[int] = None) -> Faction:
        if self.db.query(Faction).filter(Faction.name == name).first():
            raise HTTPException(status_code=400, detail="Faction name already exists")
        faction = Faction(name=name, type=type, parent_id=parent_id)
        self.db.add(faction)
        self.db.commit()
        self.db.refresh(faction)
        return faction

    def get_faction(self, faction_id: int) -> Faction:
        faction = self.db.query(Faction).filter(Faction.id == faction_id).first()
        if not faction:
            raise HTTPException(status_code=404, detail="Faction not found")
        return faction

    def update_faction(self, faction_id: int, **kwargs) -> Faction:
        faction = self.get_faction(faction_id)
        for key, value in kwargs.items():
            if hasattr(faction, key):
                setattr(faction, key, value)
        self.db.commit()
        self.db.refresh(faction)
        return faction

    def delete_faction(self, faction_id: int) -> None:
        faction = self.get_faction(faction_id)
        self.db.delete(faction)
        self.db.commit()

    def add_member(self, faction_id: int, user_id: int) -> Faction:
        faction = self.get_faction(faction_id)
        if user_id in faction.members:
            raise HTTPException(status_code=400, detail="User already in faction")
        faction.members.append(user_id)
        self.db.commit()
        self.db.refresh(faction)
        return faction

    def remove_member(self, faction_id: int, user_id: int) -> Faction:
        faction = self.get_faction(faction_id)
        if user_id not in faction.members:
            raise HTTPException(status_code=404, detail="User not in faction")
        faction.members.remove(user_id)
        self.db.commit()
        self.db.refresh(faction)
        return faction

    def set_reputation(self, faction_id: int, target_faction_id: int, level: ReputationLevel) -> Faction:
        faction = self.get_faction(faction_id)
        target = self.get_faction(target_faction_id)
        faction.reputation[target_faction_id] = level.value
        self.db.commit()
        self.db.refresh(faction)
        return faction

    def set_diplomacy(self, faction_id: int, target_faction_id: int, status: DiplomacyStatus) -> Faction:
        faction = self.get_faction(faction_id)
        target = self.get_faction(target_faction_id)
        faction.diplomacy[target_faction_id] = status.value
        self.db.commit()
        self.db.refresh(faction)
        return faction

    def claim_territory(self, faction_id: int, territory_id: int) -> Territory:
        territory = self.db.query(Territory).filter(Territory.id == territory_id).first()
        if not territory:
            raise HTTPException(status_code=404, detail="Territory not found")
        faction = self.get_faction(faction_id)
        if territory.controlling_faction_id is not None:
            raise HTTPException(status_code=400, detail="Territory already controlled")
        territory.controlling_faction_id = faction_id
        faction.territory_ids.append(territory_id)
        self.db.commit()
        self.db.refresh(territory)
        return territory

    def contest_territory(self, faction_id: int, territory_id: int) -> Territory:
        territory = self.db.query(Territory).filter(Territory.id == territory_id).first()
        if not territory:
            raise HTTPException(status_code=404, detail="Territory not found")
        if territory.controlling_faction_id is None:
            raise HTTPException(status_code=400, detail="Territory not controlled")
        if faction_id not in territory.contested_by:
            territory.contested_by.append(faction_id)
            self.db.commit()
            self.db.refresh(territory)
        return territory

    def resolve_territory_contest(self, territory_id: int, winner_faction_id: int) -> Territory:
        territory = self.db.query(Territory).filter(Territory.id == territory_id).first()
        if not territory:
            raise HTTPException(status_code=404, detail="Territory not found")
        if winner_faction_id not in territory.contested_by:
            raise HTTPException(status_code=400, detail="Faction not contesting")
        # Remove from contested list
        territory.contested_by.remove(winner_faction_id)
        # Transfer control
        old_controller = territory.controlling_faction_id
        if old_controller:
            old_faction = self.get_faction(old_controller)
            if territory_id in old_faction.territory_ids:
                old_faction.territory_ids.remove(territory_id)
        territory.controlling_faction_id = winner_faction_id
        winner_faction = self.get_faction(winner_faction_id)
        winner_faction.territory_ids.append(territory_id)
        self.db.commit()
        self.db.refresh(territory)
        return territory