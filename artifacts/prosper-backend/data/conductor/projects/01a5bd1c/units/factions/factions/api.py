from __future__ import annotations

import time
from typing import Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Header, Request, status
from pydantic import BaseModel, Field

from .models import FactionStatus, FactionMemberRole
from .repository import FactionRepository
from .service import FactionService

router = APIRouter(prefix="/factions", tags=["factions"])

# ---- Dependencies ----

# Simple in-memory rate limiter (per client IP)
_rate_limit_store: Dict[str, List[float]] = {}
_RATE_LIMIT_MAX = 100  # requests per minute
_RATE_LIMIT_WINDOW = 60.0


def rate_limit(request: Request) -> None:
    client_ip = request.client.host if request.client else "unknown"
    now = time.time()
    timestamps = _rate_limit_store.get(client_ip, [])
    # Remove old timestamps
    timestamps = [t for t in timestamps if now - t < _RATE_LIMIT_WINDOW]
    if len(timestamps) >= _RATE_LIMIT_MAX:
        raise HTTPException(status_code=429, detail="Rate limit exceeded")
    timestamps.append(now)
    _rate_limit_store[client_ip] = timestamps


def verify_api_key(x_api_key: str = Header(..., alias="X-API-Key")) -> str:
    # In production, validate against a secure store. For prototype, accept any non-empty key.
    if not x_api_key:
        raise HTTPException(status_code=401, detail="Missing API key")
    return x_api_key


# ---- Pydantic models ----

class FactionCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    description: str = Field("", max_length=500)
    leader_user_id: Optional[str] = None


class FactionUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    description: Optional[str] = Field(None, max_length=500)
    status: Optional[FactionStatus] = None


class FactionResponse(BaseModel):
    id: str
    name: str
    description: str
    status: FactionStatus
    created_at: str
    updated_at: str


class MemberAdd(BaseModel):
    user_id: str = Field(..., min_length=1)
    role: FactionMemberRole = FactionMemberRole.MEMBER


class MemberRoleUpdate(BaseModel):
    role: FactionMemberRole


class MemberResponse(BaseModel):
    faction_id: str
    user_id: str
    role: FactionMemberRole
    joined_at: str


# ---- Repository/Service instantiation ----

_repo = FactionRepository()
_service = FactionService(_repo)


# ---- Endpoints ----

@router.post("", response_model=FactionResponse, status_code=status.HTTP_201_CREATED,
             dependencies=[Depends(rate_limit), Depends(verify_api_key)])
def create_faction(payload: FactionCreate) -> FactionResponse:
    try:
        faction = _service.create_faction(
            name=payload.name,
            description=payload.description,
            leader_user_id=payload.leader_user_id,
        )
        return FactionResponse(**faction.to_dict())
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("", response_model=List[FactionResponse],
            dependencies=[Depends(rate_limit), Depends(verify_api_key)])
def list_factions(status: Optional[FactionStatus] = None) -> List[FactionResponse]:
    factions = _service.list_factions(status)
    return [FactionResponse(**f.to_dict()) for f in factions]


@router.get("/{faction_id}", response_model=FactionResponse,
            dependencies=[Depends(rate_limit), Depends(verify_api_key)])
def get_faction(faction_id: str) -> FactionResponse:
    faction = _service.get_faction(faction_id)
    if faction is None:
        raise HTTPException(status_code=404, detail="Faction not found")
    return FactionResponse(**faction.to_dict())


@router.put("/{faction_id}", response_model=FactionResponse,
            dependencies=[Depends(rate_limit), Depends(verify_api_key)])
def update_faction(faction_id: str, payload: FactionUpdate) -> FactionResponse:
    try:
        faction = _service.update_faction(
            faction_id,
            name=payload.name,
            description=payload.description,
            status=payload.status,
        )
        return FactionResponse(**faction.to_dict())
    except KeyError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.delete("/{faction_id}", status_code=status.HTTP_204_NO_CONTENT,
               dependencies=[Depends(rate_limit), Depends(verify_api_key)])
def delete_faction(faction_id: str) -> None:
    try:
        _service.delete_faction(faction_id)
    except KeyError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/{faction_id}/members", response_model=MemberResponse, status_code=status.HTTP_201_CREATED,
             dependencies=[Depends(rate_limit), Depends(verify_api_key)])
def add_member(faction_id: str, payload: MemberAdd) -> MemberResponse:
    try:
        member = _service.add_member(faction_id, payload.user_id, payload.role)
        return MemberResponse(**member.to_dict())
    except KeyError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/{faction_id}/members", response_model=List[MemberResponse],
            dependencies=[Depends(rate_limit), Depends(verify_api_key)])
def list_members(faction_id: str) -> List[MemberResponse]:
    try:
        members = _service.list_members(faction_id)
        return [MemberResponse(**m.to_dict()) for m in members]
    except KeyError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.delete("/{faction_id}/members/{user_id}", status_code=status.HTTP_204_NO_CONTENT,
               dependencies=[Depends(rate_limit), Depends(verify_api_key)])
def remove_member(faction_id: str, user_id: str) -> None:
    try:
        _service.remove_member(faction_id, user_id)
    except KeyError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.put("/{faction_id}/members/{user_id}/role", response_model=MemberResponse,
            dependencies=[Depends(rate_limit), Depends(verify_api_key)])
def update_member_role(faction_id: str, user_id: str, payload: MemberRoleUpdate) -> MemberResponse:
    try:
        member = _service.update_member_role(faction_id, user_id, payload.role)
        return MemberResponse(**member.to_dict())
    except KeyError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))