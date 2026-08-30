from typing import Any, Dict, Callable
from .models import PowerupType

# Define type hints for effect functions
# An effect function takes a target object (e.g., game state, snake) and
# a duration, and applies the effect. It might return a cleanup function
# or modify the target directly.
EffectFunction = Callable[[Any, float], None]

def _apply_slow_down(target: Any, duration: float):
    """
    Applies a slow-down effect to the target.
    Assumes target has a 'speed_multiplier' attribute.
    """
    if hasattr(target, 'speed_multiplier'):
        # Example: Reduce speed by 50%
        target.speed_multiplier *= 0.5
        # In a real game, you'd also need a mechanism to revert this after 'duration'
        # For simplicity, this example just applies it.
        print(f"Applied SLOW_DOWN to {target.__class__.__name__} for {duration}s. New speed multiplier: {target.speed_multiplier}")
    else:
        print(f"Warning: Target {target.__class__.__name__} does not support speed_multiplier for SLOW_DOWN effect.")

def _apply_shield(target: Any, duration: float):
    """
    Applies a shield (invincibility) effect to the target.
    Assumes target has an 'is_invincible' attribute and 'invincible_until' timestamp.
    """
    if hasattr(target, 'is_invincible') and hasattr(target, 'invincible_until'):
        import time
        target.is_invincible = True
        target.invincible_until = time.time() + duration
        print(f"Applied SHIELD to {target.__class__.__name__} for {duration}s. Invincible until: {target.invincible_until}")
    else:
        print(f"Warning: Target {target.__class__.__name__} does not support invincibility for SHIELD effect.")

def _apply_score_boost(target: Any, duration: float):
    """
    Applies a score boost effect to the target.
    Assumes target has a 'score_multiplier' attribute.
    """
    if hasattr(target, 'score_multiplier'):
        target.score_multiplier *= 2.0 # Example: Double score
        print(f"Applied SCORE_BOOST to {target.__class__.__name__} for {duration}s. New score multiplier: {target.score_multiplier}")
    else:
        print(f"Warning: Target {target.__class__.__name__} does not support score_multiplier for SCORE_BOOST effect.")

def _apply_grow_food(target: Any, duration: float):
    """
    Applies an effect to grow more food.
    Assumes target has a method like 'spawn_extra_food'.
    Duration might not be directly used here, as it's an instant effect.
    """
    if hasattr(target, 'spawn_extra_food') and callable(target.spawn_extra_food):
        target.spawn_extra_food(count=2) # Example: Spawn 2 extra food items
        print(f"Applied GROW_FOOD to {target.__class__.__name__}. Spawned extra food.")
    else:
        print(f"Warning: Target {target.__class__.__name__} does not support 'spawn_extra_food' for GROW_FOOD effect.")

def _apply_speed_boost(target: Any, duration: float):
    """
    Applies a speed boost effect to the target.
    Assumes target has a 'speed_multiplier' attribute.
    """
    if hasattr(target, 'speed_multiplier'):
        target.speed_multiplier *= 1.5 # Example: Increase speed by 50%
        print(f"Applied SPEED_BOOST to {target.__class__.__name__} for {duration}s. New speed multiplier: {target.speed_multiplier}")
    else:
        print(f"Warning: Target {target.__class__.__name__} does not support speed_multiplier for SPEED_BOOST effect.")


# Mapping of PowerupType to its corresponding effect function
_POWERUP_EFFECTS: Dict[PowerupType, EffectFunction] = {
    PowerupType.SLOW_DOWN: _apply_slow_down,
    PowerupType.SHIELD: _apply_shield,
    PowerupType.SCORE_BOOST: _apply_score_boost,
    PowerupType.GROW_FOOD: _apply_grow_food,
    PowerupType.SPEED_BOOST: _apply_speed_boost,
}

def apply_powerup_effect(powerup_type: PowerupType, target: Any, duration: float = 0.0):
    """
    Applies the effect of a given power-up type to a target object.

    Args:
        powerup_type: The type of power-up to apply.
        target: The object to which the power-up effect should be applied
                (e.g., a snake object, a game state object).
        duration: The duration for which the effect should last, in seconds.
                  Defaults to 0.0 for instant or indefinite effects.
    """
    if not isinstance(powerup_type, PowerupType):
        raise ValueError("powerup_type must be an instance of PowerupType Enum.")
    if not isinstance(duration, (int, float)) or duration < 0:
        raise ValueError("duration must be a non-negative number.")

    effect_func = _POWERUP_EFFECTS.get(powerup_type)
    if effect_func:
        effect_func(target, duration)
    else:
        print(f"Warning: No effect defined for powerup type: {powerup_type.value}")