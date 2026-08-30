"""Damage model implementing the shield/armor/hull triad."""

from enum import Enum
from typing import Any, Dict

from .weapons import DamageType


class DefenseLayer(Enum):
    """The three defense layers of a ship."""
    SHIELD = "shield"
    ARMOR = "armor"
    HULL = "hull"


# Damage multipliers: [damage_type][defense_layer] = multiplier
DAMAGE_MULTIPLIERS = {
    DamageType.KINETIC: {
        DefenseLayer.SHIELD: 0.8,
        DefenseLayer.ARMOR: 1.2,
        DefenseLayer.HULL: 1.0,
    },
    DamageType.ENERGY: {
        DefenseLayer.SHIELD: 1.2,
        DefenseLayer.ARMOR: 0.8,
        DefenseLayer.HULL: 1.0,
    },
    DamageType.EXPLOSIVE: {
        DefenseLayer.SHIELD: 1.0,
        DefenseLayer.ARMOR: 1.0,
        DefenseLayer.HULL: 1.5,
    },
}


class Target:
    """A combat entity with shield, armor, and hull values."""

    def __init__(self, entity_id: str, shield: float, armor: float, hull: float) -> None:
        if shield < 0 or armor < 0 or hull < 0:
            raise ValueError("shield, armor, and hull must be non-negative")
        self.entity_id = entity_id
        self.shield = shield
        self.armor = armor
        self.hull = hull

    def is_alive(self) -> bool:
        """Return True if the target still has hull integrity."""
        return self.hull > 0

    def to_dict(self) -> Dict[str, Any]:
        """Serialize to a dictionary."""
        return {
            "entity_id": self.entity_id,
            "shield": self.shield,
            "armor": self.armor,
            "hull": self.hull,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Target":
        """Create a Target from a dictionary."""
        return cls(data["entity_id"], data["shield"], data["armor"], data["hull"])


class DamageReport:
    """Result of applying damage to a target."""

    def __init__(
        self,
        target_id: str,
        damage_type: DamageType,
        raw_damage: float,
        shield_damage: float,
        armor_damage: float,
        hull_damage: float,
        target_destroyed: bool,
    ) -> None:
        self.target_id = target_id
        self.damage_type = damage_type
        self.raw_damage = raw_damage
        self.shield_damage = shield_damage
        self.armor_damage = armor_damage
        self.hull_damage = hull_damage
        self.target_destroyed = target_destroyed

    def to_dict(self) -> Dict[str, Any]:
        """Serialize to a dictionary."""
        return {
            "target_id": self.target_id,
            "damage_type": self.damage_type.value,
            "raw_damage": self.raw_damage,
            "shield_damage": self.shield_damage,
            "armor_damage": self.armor_damage,
            "hull_damage": self.hull_damage,
            "target_destroyed": self.target_destroyed,
        }


def apply_damage(target: Target, raw_damage: float, damage_type: DamageType) -> DamageReport:
    """
    Apply damage to a target following the damage triad model.

    Damage is applied sequentially: shield -> armor -> hull.
    Each layer absorbs damage based on its multiplier, and excess damage carries over.
    """
    if raw_damage < 0:
        raise ValueError("raw_damage must be non-negative")
    if not isinstance(damage_type, DamageType):
        raise ValueError("damage_type must be a DamageType enum")

    shield_damage = 0.0
    armor_damage = 0.0
    hull_damage = 0.0
    remaining_damage = raw_damage

    # Shield layer
    if target.shield > 0 and remaining_damage > 0:
        multiplier = DAMAGE_MULTIPLIERS[damage_type][DefenseLayer.SHIELD]
        effective_damage = remaining_damage * multiplier
        absorbed = min(target.shield, effective_damage)
        shield_damage = absorbed
        target.shield -= absorbed
        if multiplier != 0:
            remaining_damage -= absorbed / multiplier
        else:
            # If multiplier is zero, all damage is absorbed (should not happen)
            remaining_damage = 0.0

    # Armor layer
    if target.armor > 0 and remaining_damage > 0:
        multiplier = DAMAGE_MULTIPLIERS[damage_type][DefenseLayer.ARMOR]
        effective_damage = remaining_damage * multiplier
        absorbed = min(target.armor, effective_damage)
        armor_damage = absorbed
        target.armor -= absorbed
        if multiplier != 0:
            remaining_damage -= absorbed / multiplier
        else:
            remaining_damage = 0.0

    # Hull layer
    if remaining_damage > 0:
        multiplier = DAMAGE_MULTIPLIERS[damage_type][DefenseLayer.HULL]
        effective_damage = remaining_damage * multiplier
        absorbed = min(target.hull, effective_damage)
        hull_damage = absorbed
        target.hull -= absorbed
        # No need to update remaining_damage; it's only used for reporting

    target_destroyed = not target.is_alive()
    return DamageReport(
        target_id=target.entity_id,
        damage_type=damage_type,
        raw_damage=raw_damage,
        shield_damage=shield_damage,
        armor_damage=armor_damage,
        hull_damage=hull_damage,
        target_destroyed=target_destroyed,
    )