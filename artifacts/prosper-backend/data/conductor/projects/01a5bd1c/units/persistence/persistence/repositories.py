from typing import Optional, List, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from . import models

class BaseRepository:
    def __init__(self, db: Session):
        self.db = db

    def commit(self):
        try:
            self.db.commit()
        except IntegrityError:
            self.db.rollback()
            raise

class PlayerRepository(BaseRepository):
    def create(self, username: str, password_hash: str, **kwargs) -> models.Player:
        player = models.Player(username=username, password_hash=password_hash, **kwargs)
        self.db.add(player)
        self.commit()
        self.db.refresh(player)
        return player

    def get(self, player_id: int) -> Optional[models.Player]:
        return self.db.query(models.Player).filter(models.Player.id == player_id).first()

    def get_by_username(self, username: str) -> Optional[models.Player]:
        return self.db.query(models.Player).filter(models.Player.username == username).first()

    def update(self, player_id: int, **kwargs) -> Optional[models.Player]:
        player = self.get(player_id)
        if not player:
            return None
        for key, value in kwargs.items():
            if hasattr(player, key):
                setattr(player, key, value)
        self.commit()
        self.db.refresh(player)
        return player

    def delete(self, player_id: int) -> bool:
        player = self.get(player_id)
        if not player:
            return False
        self.db.delete(player)
        self.commit()
        return True

    def list(self, skip: int = 0, limit: int = 100) -> List[models.Player]:
        return self.db.query(models.Player).offset(skip).limit(limit).all()

class FactionRepository(BaseRepository):
    def create(self, name: str, description: Optional[str] = None) -> models.Faction:
        faction = models.Faction(name=name, description=description)
        self.db.add(faction)
        self.commit()
        self.db.refresh(faction)
        return faction

    def get(self, faction_id: int) -> Optional[models.Faction]:
        return self.db.query(models.Faction).filter(models.Faction.id == faction_id).first()

    def get_by_name(self, name: str) -> Optional[models.Faction]:
        return self.db.query(models.Faction).filter(models.Faction.name == name).first()

    def update(self, faction_id: int, **kwargs) -> Optional[models.Faction]:
        faction = self.get(faction_id)
        if not faction:
            return None
        for key, value in kwargs.items():
            if hasattr(faction, key):
                setattr(faction, key, value)
        self.commit()
        self.db.refresh(faction)
        return faction

    def delete(self, faction_id: int) -> bool:
        faction = self.get(faction_id)
        if not faction:
            return False
        self.db.delete(faction)
        self.commit()
        return True

    def list(self, skip: int = 0, limit: int = 100) -> List[models.Faction]:
        return self.db.query(models.Faction).offset(skip).limit(limit).all()

class ItemRepository(BaseRepository):
    def create(self, name: str, item_type: str, description: Optional[str] = None,
               stats: Optional[Dict[str, Any]] = None, value: int = 0) -> models.Item:
        item = models.Item(name=name, item_type=item_type, description=description,
                           stats=stats or {}, value=value)
        self.db.add(item)
        self.commit()
        self.db.refresh(item)
        return item

    def get(self, item_id: int) -> Optional[models.Item]:
        return self.db.query(models.Item).filter(models.Item.id == item_id).first()

    def update(self, item_id: int, **kwargs) -> Optional[models.Item]:
        item = self.get(item_id)
        if not item:
            return None
        for key, value in kwargs.items():
            if hasattr(item, key):
                setattr(item, key, value)
        self.commit()
        self.db.refresh(item)
        return item

    def delete(self, item_id: int) -> bool:
        item = self.get(item_id)
        if not item:
            return False
        self.db.delete(item)
        self.commit()
        return True

    def list(self, skip: int = 0, limit: int = 100) -> List[models.Item]:
        return self.db.query(models.Item).offset(skip).limit(limit).all()

class InventoryRepository(BaseRepository):
    def add_item(self, player_id: int, item_id: int, quantity: int = 1) -> models.Inventory:
        # Check if entry exists
        entry = self.db.query(models.Inventory).filter(
            models.Inventory.player_id == player_id,
            models.Inventory.item_id == item_id
        ).first()
        if entry:
            entry.quantity += quantity
        else:
            entry = models.Inventory(player_id=player_id, item_id=item_id, quantity=quantity)
            self.db.add(entry)
        self.commit()
        self.db.refresh(entry)
        return entry

    def remove_item(self, player_id: int, item_id: int, quantity: int = 1) -> bool:
        entry = self.db.query(models.Inventory).filter(
            models.Inventory.player_id == player_id,
            models.Inventory.item_id == item_id
        ).first()
        if not entry:
            return False
        if entry.quantity < quantity:
            return False
        entry.quantity -= quantity
        if entry.quantity == 0:
            self.db.delete(entry)
        self.commit()
        return True

    def get_inventory(self, player_id: int) -> List[models.Inventory]:
        return self.db.query(models.Inventory).filter(models.Inventory.player_id == player_id).all()

    def get_item_quantity(self, player_id: int, item_id: int) -> int:
        entry = self.db.query(models.Inventory).filter(
            models.Inventory.player_id == player_id,
            models.Inventory.item_id == item_id
        ).first()
        return entry.quantity if entry else 0

class TradeRepository(BaseRepository):
    def create(self, from_player_id: int, to_player_id: int, item_id: Optional[int] = None,
               quantity: int = 0, gold: int = 0) -> models.Trade:
        trade = models.Trade(
            from_player_id=from_player_id,
            to_player_id=to_player_id,
            item_id=item_id,
            quantity=quantity,
            gold=gold
        )
        self.db.add(trade)
        self.commit()
        self.db.refresh(trade)
        return trade

    def get(self, trade_id: int) -> Optional[models.Trade]:
        return self.db.query(models.Trade).filter(models.Trade.id == trade_id).first()

    def update_status(self, trade_id: int, status: str) -> Optional[models.Trade]:
        trade = self.get(trade_id)
        if not trade:
            return None
        trade.status = status
        self.commit()
        self.db.refresh(trade)
        return trade

    def list_for_player(self, player_id: int, status: Optional[str] = None) -> List[models.Trade]:
        query = self.db.query(models.Trade).filter(
            (models.Trade.from_player_id == player_id) | (models.Trade.to_player_id == player_id)
        )
        if status:
            query = query.filter(models.Trade.status == status)
        return query.all()

class ChatMessageRepository(BaseRepository):
    def create(self, player_id: int, channel: str, message: str) -> models.ChatMessage:
        chat = models.ChatMessage(player_id=player_id, channel=channel, message=message)
        self.db.add(chat)
        self.commit()
        self.db.refresh(chat)
        return chat

    def list_recent(self, channel: Optional[str] = None, limit: int = 100) -> List[models.ChatMessage]:
        query = self.db.query(models.ChatMessage)
        if channel:
            query = query.filter(models.ChatMessage.channel == channel)
        return query.order_by(models.ChatMessage.created_at.desc()).limit(limit).all()

class CombatLogRepository(BaseRepository):
    def create(self, attacker_id: int, defender_id: int, damage: int) -> models.CombatLog:
        log = models.CombatLog(attacker_id=attacker_id, defender_id=defender_id, damage=damage)
        self.db.add(log)
        self.commit()
        self.db.refresh(log)
        return log

    def list_for_player(self, player_id: int, limit: int = 100) -> List[models.CombatLog]:
        return self.db.query(models.CombatLog).filter(
            (models.CombatLog.attacker_id == player_id) | (models.CombatLog.defender_id == player_id)
        ).order_by(models.CombatLog.timestamp.desc()).limit(limit).all()

class MatchmakingQueueRepository(BaseRepository):
    def create(self, player_id: int) -> models.MatchmakingQueue:
        entry = models.MatchmakingQueue(player_id=player_id)
        self.db.add(entry)
        self.commit()
        self.db.refresh(entry)
        return entry

    def get_waiting(self) -> List[models.MatchmakingQueue]:
        return self.db.query(models.MatchmakingQueue).filter(
            models.MatchmakingQueue.status == "waiting"
        ).all()

    def update_status(self, entry_id: int, status: str) -> Optional[models.MatchmakingQueue]:
        entry = self.db.query(models.MatchmakingQueue).filter(models.MatchmakingQueue.id == entry_id).first()
        if not entry:
            return None
        entry.status = status
        self.commit()
        self.db.refresh(entry)
        return entry

    def delete(self, entry_id: int) -> bool:
        entry = self.db.query(models.MatchmakingQueue).filter(models.MatchmakingQueue.id == entry_id).first()
        if not entry:
            return False
        self.db.delete(entry)
        self.commit()
        return True