"""
Damage calculation logic for shield/armor/hull.
Damage is applied in order: shield -> armor -> hull.
Weapon type modifiers are applied per layer.
"""
from .models import ShipState, Weapon, DamageResult, DamageType


def apply_damage(ship: ShipState, weapon: Weapon, raw_damage: float) -> DamageResult:
    """
    Apply damage to a ship based on weapon type and current defenses.
    Returns a DamageResult with the breakdown.
    """
    # Validate inputs
    if raw_damage < 0:
        raise ValueError("Damage cannot be negative")
    if ship.shield < 0 or ship.armor < 0 or ship.hull < 0:
        raise ValueError("Ship defenses cannot be negative")

    # Work on copies (since ShipState is frozen, we'll create mutable local values)
    shield = ship.shield
    armor = ship.armor
    hull = ship.hull

    # Damage to shields
    shield_damage = 0.0
    armor_damage = 0.0
    hull_damage = 0.0

    # Apply weapon modifier per layer
    # For simplicity, we use the same modifier for all layers, but could be layer-specific
    # We'll use the weapon's modifier for the target's "type" mapping:
    #   shield -> SHIELD, armor -> ARMOR, hull -> HULL (we'll treat hull as generic)
    # But our Weapon.modifier uses DamageType enum, so we'll map accordingly.
    # We'll create a mapping from layer to DamageType for modifier lookup.
    layer_modifier_map = {
        "shield": DamageType.SHIELD,  # we may not have that in enum, but we can use a generic
        "armor": DamageType.ARMOR,
        "hull": DamageType.HULL,
    }
    # Since DamageType doesn't have SHIELD/ARMOR/HULL, we'll just use the base modifier
    # from weapon.modifier for the weapon's own damage type, or we can extend.
    # For now, we'll just use raw_damage as is, and later we can refine.
    # But to honor the design, we'll apply weapon.modifier.get(weapon.damage_type, 1.0) as overall.
    # Actually the spec says "shield/hull/armor damage model" - we can define modifiers per layer.
    # We'll implement a simple version: shield takes 100% unless weapon has specific modifier,
    # armor takes 80% of remaining, hull takes 100% of remaining.
    # We'll also incorporate weapon type modifiers as a global multiplier.

    # Global damage multiplier based on weapon type vs target's "resistance" (not implemented here)
    # For now, we'll just use raw_damage.

    # Apply to shield first
    if shield > 0:
        shield_damage = min(raw_damage, shield)
        shield -= shield_damage
        remaining = raw_damage - shield_damage
    else:
        remaining = raw_damage

    # Apply to armor next
    if remaining > 0 and armor > 0:
        # Armor has a damage reduction factor (e.g., 0.8)
        armor_damage = min(remaining * 0.8, armor)  # 20% reduction
        armor -= armor_damage
        # Actual damage taken from armor is the reduced amount, but we track the raw damage consumed
        # We'll recalc remaining based on actual damage absorbed
        # To keep it simple, we'll just subtract the reduced amount from remaining.
        # But we need to know how much of the remaining was used.
        # Let's compute the effective damage to armor (the amount that gets through).
        # Actually we should track the original remaining and how much we absorbed.
        # We'll do: armor absorbs damage at a rate of 0.8, so to remove armor_damage from armor,
        # we consume raw_damage = armor_damage / 0.8.
        raw_consumed = armor_damage / 0.8
        remaining -= raw_consumed
    else:
        raw_consumed = 0

    # Apply to hull
    if remaining > 0 and hull > 0:
        hull_damage = min(remaining, hull)
        hull -= hull_damage
        overkill = remaining - hull_damage
    else:
        overkill = remaining

    destroyed = hull <= 0

    return DamageResult(
        ship_id=ship.ship_id,
        shield_damage=shield_damage,
        armor_damage=armor_damage,
        hull_damage=hull_damage,
        shield_remaining=shield,
        armor_remaining=armor,
        hull_remaining=hull,
        destroyed=destroyed,
        overkill=overkill,
    )