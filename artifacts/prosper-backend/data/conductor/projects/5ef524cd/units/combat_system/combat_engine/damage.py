"""Damage model: applies damage to shield, then armor, then hull."""
from __future__ import annotations

from .models import ShipStats, DamageType, CombatEvent, CombatResult


class DamageModel:
    """Computes damage application order and resistance modifiers."""

    @staticmethod
    def apply_damage(
        target_stats: ShipStats,
        damage: float,
        damage_type: DamageType,
    ) -> tuple[float, float, float, float]:
        """
        Apply damage to target. Returns (shield_dmg, armor_dmg, hull_dmg, total_dealt).
        Order: shield -> armor -> hull.
        """
        if damage < 0:
            raise ValueError("Damage cannot be negative")

        # Validate stats
        target_stats.validate()

        # Resistance multipliers (1 - resist)
        shield_mult = 1.0 - target_stats.shield_resist.get(damage_type, 0.0)
        armor_mult = 1.0 - target_stats.armor_resist.get(damage_type, 0.0)
        hull_mult = 1.0 - target_stats.hull_resist.get(damage_type, 0.0)

        remaining = damage
        shield_dmg = 0.0
        armor_dmg = 0.0
        hull_dmg = 0.0

        # Shield
        if target_stats.shield > 0:
            shield_dmg = min(remaining, target_stats.shield)
            shield_dmg *= shield_mult  # apply resistance
            remaining -= shield_dmg
        else:
            shield_dmg = 0.0

        # Armor (if shield depleted)
        if remaining > 0 and target_stats.armor > 0:
            armor_dmg = min(remaining, target_stats.armor)
            armor_dmg *= armor_mult
            remaining -= armor_dmg
        else:
            armor_dmg = 0.0

        # Hull (if armor depleted)
        if remaining > 0 and target_stats.hull > 0:
            hull_dmg = min(remaining, target_stats.hull)
            hull_dmg *= hull_mult
            remaining -= hull_dmg
        else:
            hull_dmg = 0.0

        total_dealt = shield_dmg + armor_dmg + hull_dmg
        return shield_dmg, armor_dmg, hull_dmg, total_dealt

    @staticmethod
    def apply_to_ship(
        target_stats: ShipStats,
        damage: float,
        damage_type: DamageType,
    ) -> tuple[ShipStats, CombatResult]:
        """
        Apply damage to a copy of target_stats and return new stats and result.
        """
        shield_dmg, armor_dmg, hull_dmg, total_dealt = DamageModel.apply_damage(
            target_stats, damage, damage_type
        )

        # Build new stats (we don't mutate original)
        new_stats = ShipStats(
            hull=max(0.0, target_stats.hull - hull_dmg),
            shield=max(0.0, target_stats.shield - shield_dmg),
            armor=max(0.0, target_stats.armor - armor_dmg),
            shield_resist=target_stats.shield_resist,
            hull_resist=target_stats.hull_resist,
            armor_resist=target_stats.armor_resist,
        )

        # Create a dummy event for result (full event filled by caller)
        event = CombatEvent(
            weapon_id="",
            attacker_id="",
            target_id="",
            damage=total_dealt,
            damage_type=damage_type,
        )
        result = CombatResult(
            event=event,
            target_stats=new_stats,
            damage_dealt=total_dealt,
            shield_damage=shield_dmg,
            hull_damage=hull_dmg,
            armor_damage=armor_dmg,
            destroyed=new_stats.hull == 0,
        )
        return new_stats, result