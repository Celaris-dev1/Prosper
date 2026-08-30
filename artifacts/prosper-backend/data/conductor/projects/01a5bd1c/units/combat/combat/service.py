"""Service layer for managing combat instances."""

from __future__ import annotations

from typing import Dict, List, Optional

from .models import (
    ActionType,
    CombatAction,
    CombatResult,
    CombatState,
    CombatStatus,
    Combatant,
)
from .engine import resolve_action, start_combat


class CombatService:
    """High-level service for creating and managing combats."""

    def __init__(self) -> None:
        """Initialize an empty combat store."""
        self._combats: Dict[str, CombatState] = {}

    def create_combat(self, combatants: List[Combatant]) -> CombatState:
        """
        Create a new combat and store it.

        Raises ValueError if combatants are invalid.
        """
        state = start_combat(combatants)
        self._combats[state.combat_id] = state
        return state

    def get_combat(self, combat_id: str) -> Optional[CombatState]:
        """Retrieve a combat by ID, or None if not found."""
        return self._combats.get(combat_id)

    def perform_action(self, combat_id: str, action: CombatAction) -> CombatResult:
        """
        Perform an action in a combat.

        Raises ValueError if combat not found or action invalid.
        """
        state = self._combats.get(combat_id)
        if state is None:
            raise ValueError(f"combat {combat_id} not found")
        if state.status != CombatStatus.ACTIVE:
            raise ValueError("combat is not active")

        result = resolve_action(state, action)
        # If combat finished, remove it from store? Keep for history.
        return result

    def list_active_combats(self) -> List[CombatState]:
        """Return all active combats."""
        return [c for c in self._combats.values() if c.status == CombatStatus.ACTIVE]

    def end_combat(self, combat_id: str) -> None:
        """Force-end a combat (e.g., admin action)."""
        state = self._combats.get(combat_id)
        if state is None:
            raise ValueError(f"combat {combat_id} not found")
        state.status = CombatStatus.FINISHED
        state.log.append("Combat forcibly ended.")