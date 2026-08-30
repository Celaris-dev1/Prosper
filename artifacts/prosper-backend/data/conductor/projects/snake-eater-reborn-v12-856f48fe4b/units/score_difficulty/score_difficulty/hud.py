"""HUD: formats and displays score, speed, and timer countdown."""

from typing import Dict, Union

from .score_manager import ScoreManager
from .timer import LevelTimer


class HUD:
    """Provides a formatted view of game state for display."""

    def __init__(self, score_manager: ScoreManager, timer: LevelTimer) -> None:
        """Initialize with references to score manager and timer."""
        self._score_manager = score_manager
        self._timer = timer

    def get_display(self) -> Dict[str, Union[int, float, str]]:
        """Return a dictionary with formatted display values."""
        state = self._score_manager.get_state()
        remaining = self._timer.get_remaining()
        return {
            "score": state["score"],
            "speed": state["speed"],
            "time_left": remaining,
            "time_left_formatted": self._format_time(remaining),
        }

    def render(self) -> str:
        """Return a human-readable string representation of the HUD."""
        d = self.get_display()
        return (
            f"Score: {d['score']} | Speed: {d['speed']:.2f} | "
            f"Time: {d['time_left_formatted']}"
        )

    @staticmethod
    def _format_time(seconds: float) -> str:
        """Format seconds as MM:SS."""
        seconds = max(0, int(seconds))
        minutes = seconds // 60
        secs = seconds % 60
        return f"{minutes:02d}:{secs:02d}"