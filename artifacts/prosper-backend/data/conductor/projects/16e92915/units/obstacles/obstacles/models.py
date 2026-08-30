from dataclasses import dataclass

@dataclass(frozen=True)
class Obstacle:
    """
    Represents a single obstacle on the game board.
    """
    x: int
    y: int

    def __post_init__(self):
        if not isinstance(self.x, int) or not isinstance(self.y, int):
            raise TypeError("Obstacle coordinates must be integers.")
        if self.x < 0 or self.y < 0:
            raise ValueError("Obstacle coordinates must be non-negative.")

    def to_tuple(self) -> tuple[int, int]:
        """
        Returns the obstacle's position as an (x, y) tuple.
        """
        return (self.x, self.y)