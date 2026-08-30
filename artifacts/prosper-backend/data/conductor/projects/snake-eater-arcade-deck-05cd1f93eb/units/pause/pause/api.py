import os
from fastapi import APIRouter, HTTPException, Depends, Header
from slowapi import Limiter
from slowapi.util import get_remote_address
from .models import PauseRequest, PauseStatus
from .services import PauseService

router = APIRouter(prefix="/pause", tags=["pause"])
limiter = Limiter(key_func=get_remote_address)
service = PauseService()

def verify_api_key(x_api_key: str = Header(...)):
    expected = os.environ.get("PAUSE_API_KEY")
    if not expected or x_api_key != expected:
        raise HTTPException(status_code=401, detail="Invalid API key")

@router.post("", response_model=PauseStatus, dependencies=[Depends(verify_api_key)])
@limiter.limit("10/minute")
async def set_pause(request: PauseRequest):
    return service.set_pause(request.game_id, request.paused)

@router.get("/{game_id}", response_model=PauseStatus, dependencies=[Depends(verify_api_key)])
@limiter.limit("30/minute")
async def get_pause(game_id: str):
    status = service.get_pause(game_id)
    if status is None:
        raise HTTPException(status_code=404, detail="Pause state not found")
    return status

@router.delete("/{game_id}", status_code=204, dependencies=[Depends(verify_api_key)])
@limiter.limit("10/minute")
async def clear_pause(game_id: str):
    if not service.clear_pause(game_id):
        raise HTTPException(status_code=404, detail="Pause state not found")