from datetime import datetime, timedelta
from typing import List, Optional

from .models import PowerUp, PowerUpType, ActiveEffect

# In-memory storage for demonstration
_powerups: List[PowerUp] = []
_active_effects: List[ActiveEffect] = []


def register_powerup(name: str, type: PowerUpType, effect_value: float, duration_seconds: int) -> PowerUp:
    """Register a new power-up type."""
    powerup = PowerUp(
        id=len(_powerups) + 1,
        name=name,
        type=type,
        effect_value=effect_value,
        duration_seconds=duration_seconds,
    )
    _powerups.append(powerup)
    return powerup


def get_powerup(powerup_id: int) -> Optional[PowerUp]:
    """Retrieve a power-up by ID."""
    for p in _powerups:
        if p.id == powerup_id:
            return p
    return None


def apply_powerup(powerup_id: int, player_id: int) -> Optional[ActiveEffect]:
    """Apply a power-up to a player, creating an active effect."""
    powerup = get_powerup(powerup_id)
    if not powerup:
        return None

    now = datetime.now()
    effect = ActiveEffect(
        powerup_id=powerup.id,
        player_id=player_id,
        start_time=now,
        end_time=now + timedelta(seconds=powerup.duration_seconds),
    )
    _active_effects.append(effect)
    return effect


def list_active_effects(player_id: Optional[int] = None) -> List[ActiveEffect]:
    """List active effects, optionally filtered by player."""
    if player_id is None:
        return _active_effects
    return [e for e in _active_effects if e.player_id == player_id]