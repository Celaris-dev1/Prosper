"""A bounded queue for buffering direction changes."""
from collections import deque

class DirectionQueue:
    """FIFO queue that stores up to max_size directions."""

    def __init__(self, max_size=3):
        self._queue = deque()
        self._max_size = max_size

    def enqueue(self, direction):
        """Add a direction to the queue if there is space."""
        if len(self._queue) < self._max_size:
            self._queue.append(direction)

    def dequeue(self):
        """Remove and return the oldest direction, or None if empty."""
        if self._queue:
            return self._queue.popleft()
        return None

    def peek(self):
        """Return the oldest direction without removing it, or None if empty."""
        if self._queue:
            return self._queue[0]
        return None

    def clear(self):
        """Remove all queued directions."""
        self._queue.clear()

    def is_empty(self):
        """Return True if the queue has no directions."""
        return len(self._queue) == 0

    def __len__(self):
        return len(self._queue)