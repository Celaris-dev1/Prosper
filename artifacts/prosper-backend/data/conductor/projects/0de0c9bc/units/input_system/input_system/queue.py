"""Direction queue for buffering input changes."""

from typing import List, Optional, Tuple

from .constants import MAX_QUEUE_SIZE, OPPOSITE


class DirectionQueue:
    """A bounded queue that stores pending direction changes.

    Ignores duplicate or opposite directions relative to the last queued item.
    """

    def __init__(self, max_size: int = MAX_QUEUE_SIZE) -> None:
        self.max_size = max_size
        self._queue: List[Tuple[int, int]] = []

    def push(self, direction: Tuple[int, int]) -> bool:
        """Add a direction to the queue if valid and not full.

        Returns True if the direction was added, False otherwise.
        """
        if len(self._queue) >= self.max_size:
            return False

        if self._queue:
            last = self._queue[-1]
            if direction == last or direction == OPPOSITE.get(last):
                return False

        self._queue.append(direction)
        return True

    def pop(self) -> Optional[Tuple[int, int]]:
        """Remove and return the oldest direction, or None if empty."""
        if self._queue:
            return self._queue.pop(0)
        return None

    def peek(self) -> Optional[Tuple[int, int]]:
        """Return the oldest direction without removing it, or None if empty."""
        if self._queue:
            return self._queue[0]
        return None

    def clear(self) -> None:
        """Remove all queued directions."""
        self._queue.clear()

    def __len__(self) -> int:
        return len(self._queue)

    def is_full(self) -> bool:
        return len(self._queue) >= self.max_size