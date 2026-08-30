from datetime import datetime
from typing import List

from .models import ActiveEffect, PowerUp, PowerUpType
from .api import get_powerup, list_active_effects


def is_effect_active(effect: ActiveEffect) -> bool:
    """Check if an effect is still active."""
    return effect.active and effect.end_time > datetime.now()


def get_player_effectiveness(player_id: int) -> dict:
    """Compute a summary of active effects for a player."""
    effects = list_active_effects(player_id)
    active = [e for e in effects if is_effect_active(e)]
    total_speed = 1.0
    has_shield = False
    has_invincibility = False
    double_points = False

    for effect in active:
        powerup = get_powerup(effect.powerup_id)
        if not powerup:
            continue
        if powerup.type == PowerUpType.SPEED:
            total_speed *= powerup.effect_value
        elif powerup.type == PowerUpType.SHIELD:
            has_shield = True
        elif powerup.type == PowerUpType.INVINCIBILITY:
            has_invincibility = True
        elif powerup.type == PowerUpType.DOUBLE_POINTS:
            double_points = True

    return {
        "speed_multiplier": total_speed,
        "has_shield": has_shield,
        "has_invincibility": has_invincibility,
        "double_points": double_points,
        "active_effect_count": len(active),
    }