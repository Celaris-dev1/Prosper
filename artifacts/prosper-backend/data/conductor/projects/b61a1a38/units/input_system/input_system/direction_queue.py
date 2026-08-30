# input_system/direction_queue.py
"""Direction queue for handling rapid successive turns."""

from collections import deque
from .constants import Direction, MAX_QUEUE_SIZE

class DirectionQueue:
    """A queue of directions that prevents 180-degree reversals."""

    def __init__(self, initial_direction: Direction = Direction.RIGHT):
        self._queue = deque()
        self._current_direction = initial_direction

    @property
    def current_direction(self) -> Direction:
        """The direction the snake is currently moving."""
        return self._current_direction

    def push(self, direction: Direction) -> bool:
        """
        Add a direction to the queue if it is valid.

        Valid means:
        - Not the same as the current direction.
        - Not the opposite of the current direction (180-degree reversal).
        - Not the same as the last queued direction (if any).

        Returns True if the direction was added, False otherwise.
        """
        if direction == Direction.NONE:
            return False

        # Check against current direction
        if direction == self._current_direction:
            return False

        # Check for 180-degree reversal
        if self._is_opposite(direction, self._current_direction):
            return False

        # Check against the last queued direction (if any)
        if self._queue:
            last = self._queue[-1]
            if direction == last:
                return False
            # Also prevent reversal relative to last queued
            if self._is_opposite(direction, last):
                return False

        # Enforce max size
        if len(self._queue) >= MAX_QUEUE_SIZE:
            # Drop the oldest (FIFO) to make room
            self._queue.popleft()

        self._queue.append(direction)
        return True

    def pop(self) -> Direction:
        """
        Pop the next direction from the queue.

        If the queue is empty, returns the current direction.
        Updates the current direction to the popped one.
        """
        if self._queue:
            self._current_direction = self._queue.popleft()
        return self._current_direction

    def peek(self) -> Direction:
        """Return the next direction without consuming it."""
        if self._queue:
            return self._queue[0]
        return self._current_direction

    def clear(self) -> None:
        """Clear all queued directions."""
        self._queue.clear()

    @staticmethod
    def _is_opposite(a: Direction, b: Direction) -> bool:
        """Check if two directions are opposite."""
        ax, ay = a.value
        bx, by = b.value
        return (ax == -bx and ay == -by) or (ax == bx and ay == by and ax == 0 and ay == 0)