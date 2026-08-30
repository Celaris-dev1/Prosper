"""
Signal definitions for Balance Validator.
Uses a simple observer pattern (no external dependencies).
"""
from typing import Callable, Any

class Signal:
    def __init__(self):
        self._listeners = []

    def connect(self, listener: Callable[..., Any]) -> None:
        """Connect a listener to this signal."""
        if not callable(listener):
            raise ValueError("Listener must be callable")
        self._listeners.append(listener)

    def disconnect(self, listener: Callable[..., Any]) -> None:
        """Disconnect a listener."""
        if listener in self._listeners:
            self._listeners.remove(listener)

    def emit(self, *args: Any, **kwargs: Any) -> None:
        """Emit signal to all connected listeners."""
        for listener in self._listeners:
            listener(*args, **kwargs)

# Global signals
simulation_started = Signal()
simulation_progress = Signal()
simulation_completed = Signal()
dominant_strategy_detected = Signal()
ttk_outlier_detected = Signal()
progression_issue_detected = Signal()

class BalanceValidatorSignals:
    """Grouped signals for easy access."""
    def __init__(self):
        self.simulation_started = simulation_started
        self.simulation_progress = simulation_progress
        self.simulation_completed = simulation_completed
        self.dominant_strategy_detected = dominant_strategy_detected
        self.ttk_outlier_detected = ttk_outlier_detected
        self.progression_issue_detected = progression_issue_detected