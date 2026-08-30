"""Growth logic for the snake."""

from .state import SnakeState


def add_growth(state: SnakeState, amount: int = 1) -> None:
    """Increase the growth counter."""
    if amount < 0:
        raise ValueError("Growth amount must be non-negative")
    state.growth_counter += amount


def apply_growth(state: SnakeState) -> None:
    """
    Apply growth after a move.
    If growth_counter > 0, decrement it and keep the tail.
    Otherwise, remove the tail.
    """
    if state.growth_counter > 0:
        state.growth_counter -= 1
    else:
        # Remove tail
        if len(state.body) > 1:
            state.body.pop()
        # If body length is 1, we keep the head only (no tail to remove)