"""HTTP API for the pause service."""

from fastapi import APIRouter, Depends, status

from .models import PauseState
from .services import PauseService

router = APIRouter(prefix="/api/pause", tags=["pause"])

_service = PauseService()


def get_pause_service() -> PauseService:
    """Dependency provider for the shared PauseService instance."""
    return _service


@router.post("/pause", response_model=PauseState, status_code=status.HTTP_200_OK)
def pause_game(service: PauseService = Depends(get_pause_service)) -> PauseState:
    """Pause the game session."""
    return service.pause()


@router.post("/resume", response_model=PauseState, status_code=status.HTTP_200_OK)
def resume_game(service: PauseService = Depends(get_pause_service)) -> PauseState:
    """Resume the game session."""
    return service.resume()


@router.get("/status", response_model=PauseState, status_code=status.HTTP_200_OK)
def get_pause_status(service: PauseService = Depends(get_pause_service)) -> PauseState:
    """Return the current pause state."""
    return service.get_state()