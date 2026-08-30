"""Core combat logic."""

from __future__ import annotations

import random
from typing import Dict, List, Optional

from .models import (
    ActionType,
    CombatAction,
    CombatResult,
    CombatState,
    CombatStatus,
    Combatant,
)


def calculate_damage(attacker: Combatant, defender: Combatant, action: CombatAction) -> int:
    """
    Calculate damage dealt by an attack action.

    Formula: base = attacker.attack * random.uniform(0.9, 1.1)
             mitigation = defender.defense * 0.5
             damage = max(1, int(base - mitigation))
    """
    if action.type != ActionType.ATTACK:
        raise ValueError("calculate_damage only supports attack actions")
    if not attacker.is_alive():
        raise ValueError("attacker is not alive")
    if not defender.is_alive():
        raise ValueError("defender is not alive")

    base = attacker.attack * random.uniform(0.9, 1.1)
    mitigation = defender.defense * 0.5
    damage = max(1, int(base - mitigation))
    return damage


def resolve_action(state: CombatState, action: CombatAction) -> CombatResult:
    """
    Resolve a single action within the combat state.

    Returns a CombatResult with updated log and possibly finished status.
    The state is mutated in place.
    """
    if state.status != CombatStatus.ACTIVE:
        raise ValueError("combat is not active")

    actor = state.combatants.get(action.actor_id)
    if actor is None:
        raise ValueError(f"actor {action.actor_id} not found in combat")
    if not actor.is_alive():
        raise ValueError("actor is not alive")

    # Validate that it's the actor's turn
    if state.get_current_combatant().id != actor.id:
        raise ValueError("it is not this actor's turn")

    log_entry = f"{actor.name} uses {action.type.value}"

    if action.type == ActionType.ATTACK:
        target = state.combatants.get(action.target_id)
        if target is None:
            raise ValueError(f"target {action.target_id} not found in combat")
        if not target.is_alive():
            raise ValueError("target is not alive")
        damage = calculate_damage(actor, target, action)
        target.take_damage(damage)
        log_entry += f" on {target.name} for {damage} damage"
        if not target.is_alive():
            log_entry += f" — {target.name} is defeated!"
    elif action.type == ActionType.DEFEND:
        # Simple defense: reduce incoming damage by 50% for one turn
        # We'll just log it; actual mitigation is handled in damage calc if we add a flag.
        # For simplicity, we add a status effect.
        actor.status_effects.append("defending")
        log_entry += " — defense stance"
    elif action.type == ActionType.USE_ITEM:
        # Placeholder: heal 20 HP
        heal_amount = 20
        actor.heal(heal_amount)
        log_entry += f" — heals {heal_amount} HP"
    elif action.type == ActionType.FLEE:
        # Attempt to flee: 50% chance to end combat
        if random.random() < 0.5:
            state.status = CombatStatus.FINISHED
            log_entry += " — successfully fled"
        else:
            log_entry += " — failed to flee"
    else:
        raise ValueError(f"unsupported action type: {action.type}")

    state.log.append(log_entry)

    # Check win condition
    winner_id = check_win_condition(state)
    if winner_id is not None:
        state.status = CombatStatus.FINISHED
        state.log.append(f"{state.combatants[winner_id].name} wins the combat!")

    # Advance turn if combat still active
    if state.status == CombatStatus.ACTIVE:
        state.advance_turn()

    return CombatResult(
        combat_id=state.combat_id,
        winner_id=winner_id,
        log=state.log,
        finished=state.status == CombatStatus.FINISHED,
        state=state,
    )


def start_combat(combatants: List[Combatant]) -> CombatState:
    """
    Initialize a new combat with the given combatants.

    Turn order is determined by speed (descending), ties broken randomly.
    """
    if len(combatants) < 2:
        raise ValueError("combat requires at least two combatants")

    # Validate unique ids
    ids = [c.id for c in combatants]
    if len(ids) != len(set(ids)):
        raise ValueError("combatant ids must be unique")

    # Sort by speed descending, then random
    sorted_combatants = sorted(combatants, key=lambda c: (-c.speed, random.random()))
    turn_order = [c.id for c in sorted_combatants]

    combat_id = f"combat_{random.randint(1000, 9999)}"
    state = CombatState(
        combat_id=combat_id,
        combatants={c.id: c for c in combatants},
        turn_order=turn_order,
        current_turn_index=0,
        status=CombatStatus.ACTIVE,
        log=[f"Combat started with {len(combatants)} combatants."],
    )
    return state


def check_win_condition(state: CombatState) -> Optional[str]:
    """
    Return the id of the winning combatant if only one is alive, else None.
    """
    alive = [c for c in state.combatants.values() if c.is_alive()]
    if len(alive) == 1:
        return alive[0].id
    return None