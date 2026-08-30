class ResultDisplay:
    """
    Formats and displays the final score and level reached.
    Handles missing data gracefully.
    """

    def __init__(self, score=None, level=None):
        self._score = score if score is not None else 0
        self._level = level if level is not None else 1

    def render(self):
        """
        Return a string representation of the game over screen.
        In a real game, this would draw to the screen.
        """
        lines = [
            "GAME OVER",
            f"Final Score: {self._score}",
            f"Level Reached: {self._level}",
            "Press R to restart, M for menu, or click to restart."
        ]
        return "\n".join(lines)