"""
Pydantic schemas for request/response validation.
"""
from pydantic import BaseModel, EmailStr, Field, ConfigDict
from typing import Optional, List, Any

# Auth
class UserCreate(BaseModel):
    username: str = Field(..., min_length=3, max_length=50)
    email: EmailStr
    password: str = Field(..., min_length=8)

class UserLogin(BaseModel):
    username: str
    password: str

class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"

class UserOut(BaseModel):
    id: int
    username: str
    email: EmailStr
    model_config = ConfigDict(from_attributes=True)

# Inventory
class ItemOut(BaseModel):
    id: int
    name: str
    description: Optional[str] = None
    item_type: str
    stats: Optional[dict] = None
    price: float
    max_stack: int

class InventoryItemOut(BaseModel):
    id: int
    item_id: int
    quantity: int
    equipped: bool
    item: ItemOut

class AddItemRequest(BaseModel):
    item_id: int
    quantity: int = Field(..., ge=1, le=999)

# Match
class MatchCreate(BaseModel):
    map_id: int
    max_players: int = Field(..., ge=2, le=8)

class MatchJoin(BaseModel):
    match_id: int

class MatchState(BaseModel):
    match_id: int
    players: List[int]
    status: str
    enemies: List[dict]

# Economy
class ShopItemOut(BaseModel):
    id: int
    name: str
    description: Optional[str] = None
    price: float

class PurchaseRequest(BaseModel):
    item_id: int
    quantity: int = Field(..., ge=1, le=100)