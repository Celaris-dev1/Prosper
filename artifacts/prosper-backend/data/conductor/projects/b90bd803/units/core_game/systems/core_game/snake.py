"""
Snake class: manages the snake's body, direction, and movement.
"""
from .constants import DIRECTIONS, OPPOSITE_DIRECTIONS, INITIAL_SNAKE_LENGTH

class Snake:
    def __init__(self, start_x, start_y, start_direction='RIGHT'):
        """
        Initialize snake at given start position (head) with a specified direction.
        The body extends backwards from the head.
        """
        self.direction = start_direction
        self.body = []
        dx, dy = DIRECTIONS[start_direction]
        # Build initial body: head at start, tail extends opposite of direction
        for i in range(INITIAL_SNAKE_LENGTH):
            self.body.append((start_x - i * dx, start_y - i * dy))

    def head(self):
        """Return the head position (first element)."""
        return self.body[0]

    def set_direction(self, new_direction):
        """
        Change direction if not opposite of current direction.
        Prevents 180-degree reversal.
        """
        if new_direction in DIRECTIONS and new_direction != OPPOSITE_DIRECTIONS[self.direction]:
            self.direction = new_direction

    def move(self):
        """
        Move the snake one step in the current direction.
        Returns the new head position (before adding to body).
        """
        dx, dy = DIRECTIONS[self.direction]
        new_head = (self.head()[0] + dx, self.head()[1] + dy)
        # Insert new head, remove tail (growth handled separately)
        self.body.insert(0, new_head)
        self.body.pop()
        return new_head

    def grow(self):
        """
        Grow the snake by one segment. Should be called after eating food.
        The tail is not removed during the next move (or we add a copy here).
        """
        # To grow, we simply don't pop the tail on the next move.
        # We implement this by adding a duplicate of the current tail.
        tail = self.body[-1]
        self.body.append(tail)

    def check_self_collision(self):
        """Return True if the head collides with any other segment."""
        head = self.head()
        return head in self.body[1:]

    def contains(self, pos):
        """Return True if pos is occupied by the snake."""
        return pos in self.body