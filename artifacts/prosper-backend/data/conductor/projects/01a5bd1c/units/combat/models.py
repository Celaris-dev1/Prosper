from pydantic import BaseModel, Field

class PlayerState(BaseModel):
    player_id: str
    health: int = Field(ge=0, le=100)
    max_health: int = Field(default=100, ge=1)
    attack_power: int = Field(default=10, ge=0)
    defense: int = Field(default=5, ge=0)

class AttackRequest(BaseModel):
    attacker_id: str
    defender_id: str
    weapon_power: int = Field(default=0, ge=0)

class AttackResponse(BaseModel):
    attacker_id: str
    defender_id: str
    damage_dealt: int
    defender_health_after: int
    defender_alive: bool

class HealRequest(BaseModel):
    player_id: str
    heal_amount: int = Field(ge=1, le=100)

class HealResponse(BaseModel):
    player_id: str
    health_after: int