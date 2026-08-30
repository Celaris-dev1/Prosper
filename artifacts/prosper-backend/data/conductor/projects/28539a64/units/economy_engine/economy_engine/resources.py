"""
Resource harvesting system: resource nodes, harvesting logic, and yield.
"""

from typing import Dict, List, Optional
from datetime import datetime, timedelta
import random
import uuid

from pydantic import BaseModel, Field, validator

from . import Database

# --- Pydantic models ---
class ResourceNodeCreate(BaseModel):
    node_type: str = Field(..., min_length=1, max_length=32)
    location: str = Field(..., min_length=1, max_length=128)
    capacity: int = Field(..., gt=0, le=100000)

class ResourceNode(BaseModel):
    id: str
    node_type: str
    location: str
    capacity: int
    remaining: int
    respawn_at: Optional[datetime] = None
    created_at: datetime

class HarvestRequest(BaseModel):
    node_id: str = Field(..., min_length=1, max_length=64)
    amount: int = Field(..., gt=0, le=1000)

class HarvestResult(BaseModel):
    harvest_id: str
    player_id: str
    node_id: str
    item_id: str
    quantity: int
    timestamp: datetime

# --- Resource engine ---
class ResourceHarvester:
    """Manages resource nodes and harvesting operations."""

    def __init__(self, db: Database):
        self.db = db
        self._node_key_prefix = "node:"
        self._harvest_key_prefix = "harvest:"

    def _node_key(self, node_id: str) -> str:
        return f"{self._node_key_prefix}{node_id}"

    def _harvest_key(self, harvest_id: str) -> str:
        return f"{self._harvest_key_prefix}{harvest_id}"

    def create_node(self, node_data: ResourceNodeCreate) -> ResourceNode:
        """Create a new resource node (admin only in real system)."""
        node_id = str(uuid.uuid4())
        node = ResourceNode(
            id=node_id,
            node_type=node_data.node_type,
            location=node_data.location,
            capacity=node_data.capacity,
            remaining=node_data.capacity,
            created_at=datetime.utcnow(),
        )
        self.db.set(self._node_key(node_id), node.dict())
        return node

    def list_nodes(self, node_type: Optional[str] = None) -> List[ResourceNode]:
        """List all resource nodes, optionally filtered by type."""
        nodes = self.db.query(self._node_key_prefix)
        result = []
        for n in nodes:
            # Check if respawned
            if n.get("respawn_at") and datetime.fromisoformat(n["respawn_at"]) <= datetime.utcnow():
                n["remaining"] = n["capacity"]
                n["respawn_at"] = None
                self.db.set(self._node_key(n["id"]), n)
            if node_type and n["node_type"] != node_type:
                continue
            result.append(ResourceNode(**n))
        return result

    def harvest(self, player_id: str, harvest_req: HarvestRequest) -> HarvestResult:
        """Harvest resources from a node."""
        node = self.db.get(self._node_key(harvest_req.node_id))
        if not node:
            raise ValueError("Node not found")

        # Check respawn
        if node.get("respawn_at") and datetime.fromisoformat(node["respawn_at"]) > datetime.utcnow():
            raise ValueError("Node is depleted and not yet respawned")

        if node["remaining"] < harvest_req.amount:
            raise ValueError("Not enough resources remaining")

        # Deduct
        node["remaining"] -= harvest_req.amount
        if node["remaining"] == 0:
            # Set respawn time (e.g., 5 minutes)
            node["respawn_at"] = (datetime.utcnow() + timedelta(minutes=5)).isoformat()
        self.db.set(self._node_key(node["id"]), node)

        # Create harvest record
        harvest_id = str(uuid.uuid4())
        result = HarvestResult(
            harvest_id=harvest_id,
            player_id=player_id,
            node_id=node["id"],
            item_id=node["node_type"],  # item type equals node type for simplicity
            quantity=harvest_req.amount,
            timestamp=datetime.utcnow(),
        )
        self.db.set(self._harvest_key(harvest_id), result.dict())
        return result

    def get_harvest_history(self, player_id: str) -> List[HarvestResult]:
        """Return harvest history for a player."""
        harvests = self.db.query(self._harvest_key_prefix)
        return [HarvestResult(**h) for h in harvests if h["player_id"] == player_id]