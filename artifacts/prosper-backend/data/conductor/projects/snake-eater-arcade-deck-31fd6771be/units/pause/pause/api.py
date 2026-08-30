"""FastAPI router for pause service endpoints."""

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status

from .models import PauseResponse, PauseStatus
from .services import PauseService

router = APIRouter(prefix="/pause", tags=["pause"])

# Dependency to get the singleton service instance
_service: PauseService | None = None


def get_service() -> PauseService:
    global _service
    if _service is None:
        _service = PauseService()
    return _service


@router.post("/{session_id}/pause", response_model=PauseResponse, status_code=status.HTTP_200_OK)
async def pause_session(
    session_id: UUID,
    service: PauseService = Depends(get_service),
) -> PauseResponse:
    """Pause a game session."""
    try:
        return service.pause(session_id)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/{session_id}/resume", response_model=PauseResponse, status_code=status.HTTP_200_OK)
async def resume_session(
    session_id: UUID,
    service: PauseService = Depends(get_service),
) -> PauseResponse:
    """Resume a paused game session."""
    try:
        return service.resume(session_id)
    except KeyError:
        raise HTTPException(status_code=404, detail="Session not found")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{session_id}/status", response_model=PauseStatus, status_code=status.HTTP_200_OK)
async def get_status(
    session_id: UUID,
    service: PauseService = Depends(get_service),
) -> PauseStatus:
    """Get the current pause status of a game session."""
    try:
        return service.get_status(session_id)
    except KeyError:
        raise HTTPException(status_code=404, detail="Session not found")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))