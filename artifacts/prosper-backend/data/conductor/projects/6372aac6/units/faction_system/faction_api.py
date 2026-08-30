from fastapi import FastAPI, Depends, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from typing import List, Optional
from pydantic import BaseModel, Field
from .faction_models import Faction, Territory, FactionType, ReputationLevel, DiplomacyStatus
from .faction_service import FactionService
from persistence_layer import SessionLocal, engine, Base
from auth_server import get_current_user
import time
from collections import defaultdict

# Rate limiting middleware (simple in-memory)
class RateLimitMiddleware:
    def __init__(self, app, max_requests=100, window=60):
        self.app = app
        self.max_requests = max_requests
        self.window = window
        self.requests = defaultdict(list)

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        client = scope["client"][0]
        now = time.time()
        self.requests[client] = [t for t in self.requests[client] if t > now - self.window]
        if len(self.requests[client]) >= self.max_requests:
            response = JSONResponse(status_code=429, content={"detail": "Rate limit exceeded"})
            await response(scope, receive, send)
            return
        self.requests[client].append(now)
        await self.app(scope, receive, send)

# Pydantic schemas
class FactionCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=50)
    type: FactionType
    parent_id: Optional[int] = None

class FactionUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=50)
    type: Optional[FactionType] = None
    parent_id: Optional[int] = None

class FactionResponse(BaseModel):
    id: int
    name: str
    type: FactionType
    parent_id: Optional[int]
    members: List[int]
    reputation: dict
    diplomacy: dict
    territory_ids: List[int]

    class Config:
        orm_mode = True

class TerritoryCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=50)

class TerritoryResponse(BaseModel):
    id: int
    name: str
    controlling_faction_id: Optional[int]
    contested_by: List[int]

    class Config:
        orm_mode = True

class ReputationUpdate(BaseModel):
    level: ReputationLevel

class DiplomacyUpdate(BaseModel):
    status: DiplomacyStatus

# Dependency to get DB session
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# Create app
app = FastAPI(title="Faction System", version="1.0.0")
app.add_middleware(RateLimitMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Create tables on startup
@app.on_event("startup")
def on_startup():
    Base.metadata.create_all(bind=engine)

# Helper to get service
def get_service(db: Session = Depends(get_db)):
    return FactionService(db)

# Endpoints
@app.post("/factions", response_model=FactionResponse, dependencies=[Depends(get_current_user)])
def create_faction(faction: FactionCreate, service: FactionService = Depends(get_service)):
    return service.create_faction(faction.name, faction.type, faction.parent_id)

@app.get("/factions/{faction_id}", response_model=FactionResponse, dependencies=[Depends(get_current_user)])
def get_faction(faction_id: int, service: FactionService = Depends(get_service)):
    return service.get_faction(faction_id)

@app.put("/factions/{faction_id}", response_model=FactionResponse, dependencies=[Depends(get_current_user)])
def update_faction(faction_id: int, faction: FactionUpdate, service: FactionService = Depends(get_service)):
    return service.update_faction(faction_id, **faction.dict(exclude_unset=True))

@app.delete("/factions/{faction_id}", status_code=204, dependencies=[Depends(get_current_user)])
def delete_faction(faction_id: int, service: FactionService = Depends(get_service)):
    service.delete_faction(faction_id)

@app.post("/factions/{faction_id}/members", response_model=FactionResponse, dependencies=[Depends(get_current_user)])
def add_member(faction_id: int, user_id: int, service: FactionService = Depends(get_service)):
    return service.add_member(faction_id, user_id)

@app.delete("/factions/{faction_id}/members/{user_id}", response_model=FactionResponse, dependencies=[Depends(get_current_user)])
def remove_member(faction_id: int, user_id: int, service: FactionService = Depends(get_service)):
    return service.remove_member(faction_id, user_id)

@app.put("/factions/{faction_id}/reputation/{target_faction_id}", response_model=FactionResponse, dependencies=[Depends(get_current_user)])
def set_reputation(faction_id: int, target_faction_id: int, rep: ReputationUpdate, service: FactionService = Depends(get_service)):
    return service.set_reputation(faction_id, target_faction_id, rep.level)

@app.put("/factions/{faction_id}/diplomacy/{target_faction_id}", response_model=FactionResponse, dependencies=[Depends(get_current_user)])
def set_diplomacy(faction_id: int, target_faction_id: int, dip: DiplomacyUpdate, service: FactionService = Depends(get_service)):
    return service.set_diplomacy(faction_id, target_faction_id, dip.status)

@app.post("/territories", response_model=TerritoryResponse, dependencies=[Depends(get_current_user)])
def create_territory(territory: TerritoryCreate, service: FactionService = Depends(get_service)):
    db = service.db
    terr = Territory(name=territory.name)
    db.add(terr)
    db.commit()
    db.refresh(terr)
    return terr

@app.get("/territories/{territory_id}", response_model=TerritoryResponse, dependencies=[Depends(get_current_user)])
def get_territory(territory_id: int, service: FactionService = Depends(get_service)):
    terr = service.db.query(Territory).filter(Territory.id == territory_id).first()
    if not terr:
        raise HTTPException(status_code=404, detail="Territory not found")
    return terr

@app.put("/territories/{territory_id}/claim", response_model=TerritoryResponse, dependencies=[Depends(get_current_user)])
def claim_territory(territory_id: int, faction_id: int, service: FactionService = Depends(get_service)):
    return service.claim_territory(faction_id, territory_id)

@app.put("/territories/{territory_id}/contest", response_model=TerritoryResponse, dependencies=[Depends(get_current_user)])
def contest_territory(territory_id: int, faction_id: int, service: FactionService = Depends(get_service)):
    return service.contest_territory(faction_id, territory_id)

@app.put("/territories/{territory_id}/resolve", response_model=TerritoryResponse, dependencies=[Depends(get_current_user)])
def resolve_territory(territory_id: int, winner_faction_id: int, service: FactionService = Depends(get_service)):
    return service.resolve_territory_contest(territory_id, winner_faction_id)