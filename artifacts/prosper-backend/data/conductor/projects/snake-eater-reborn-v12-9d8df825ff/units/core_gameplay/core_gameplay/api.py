from fastapi import APIRouter, HTTPException, Depends

from .models import GameState, MoveRequest
from .services import GameService

router = APIRouter(prefix="/games", tags=["games"])

# Dependency to get a singleton service instance
_service: GameService | None = None


def get_service() -> GameService:
    global _service
    if _service is None:
        _service = GameService()
    return _service


@router.post("", response_model=GameState, status_code=201)
def create_game(service: GameService = Depends(get_service)):
    """Create a new game."""
    return service.create_game()


@router.get("/{game_id}", response_model=GameState)
def get_game(game_id: str, service: GameService = Depends(get_service)):
    """Get current game state."""
    state = service.get_game(game_id)
    if not state:
        raise HTTPException(status_code=404, detail="Game not found")
    return state


@router.post("/{game_id}/move", response_model=GameState)
def move_snake(
    game_id: str,
    move: MoveRequest,
    service: GameService = Depends(get_service),
):
    """Move the snake in the given direction."""
    state = service.move(game_id, move.direction)
    if not state:
        raise HTTPException(status_code=404, detail="Game not found")
    return state


@router.delete("/{game_id}", status_code=204)
def delete_game(game_id: str, service: GameService = Depends(get_service)):
    """Delete a game."""
    if not service.delete_game(game_id):
        raise HTTPException(status_code=404, detail="Game not found")
    return None