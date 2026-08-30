"""Movement logic for the snake."""

from typing import Optional, Tuple
from .state import SnakeState
from .growth import apply_growth


def _next_head(state: SnakeState) -> Optional[Tuple[int, int]]:
    """Compute the next head position based on current direction."""
    x, y = state.body[0]
    if state.direction == 'up':
        y -= 1
    elif state.direction == 'down':
        y += 1
    elif state.direction == 'left':
        x -= 1
    elif state.direction == 'right':
        x += 1
    else:
        return None
    return (x, y)


def _is_out_of_bounds(state: SnakeState, pos: Tuple[int, int]) -> bool:
    x, y = pos
    return x < 0 or x >= state.width or y < 0 or y >= state.height


def _update_direction(state: SnakeState) -> None:
    """Apply the next queued direction if any."""
    if state.direction_queue:
        new_dir = state.direction_queue.pop(0)
        # Safety: ignore if opposite of current direction (shouldn't happen due to queue validation)
        if not state._is_opposite(state.direction, new_dir):
            state.direction = new_dir


def move(state: SnakeState) -> bool:
    """
    Perform one movement tick.
    Returns True if the snake is still alive after the move.
    """
    if not state.alive:
        return False
    if not state.validate():
        state.alive = False
        return False

    _update_direction(state)

    new_head = _next_head(state)
    if new_head is None:
        state.alive = False
        return False

    if _is_out_of_bounds(state, new_head):
        state.alive = False
        return False

    # Insert new head
    state.body.insert(0, new_head)

    # Apply growth (may remove tail)
    apply_growth(state)

    # Check collision with body (head vs rest)
    head = state.body[0]
    if head in state.body[1:]:
        state.alive = False
        return False

    return True