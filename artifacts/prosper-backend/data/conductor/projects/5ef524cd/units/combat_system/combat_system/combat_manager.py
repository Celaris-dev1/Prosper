"""CombatManager — orchestrates weapon fire, projectile update, and ship damage for a combat tick.

Part of the combat_system unit. Composes the Weapon / Projectile / ShipDefense modules
already present in this unit.
"""
import math
from typing import Dict, List, Optional, Tuple

from .weapons import Weapon, WeaponType, create_weapon
from .projectiles import Projectile
from .damage import ShipDefense

MODEL_BY_ID: Dict[int, ShipDefense] = {}


class CombatManager:
    """Tracks ships and projectiles, advancing the world by ticks."""

    def __init__(self):
        self.ships: Dict[int, ShipDefense] = {}
        self.projectiles: List[Projectile] = []
        self._next_proj_id = 1

    def register_ship(self, ship_id: int, defense: ShipDefense) -> None:
        self.ships[ship_id] = defense

    def remove_ship(self, ship_id: int) -> None:
        self.ships.pop(ship_id, None)

    def fire(
        self,
        ship_id: int,
        weapon: Weapon,
        target_position: Tuple[float, float, float],
        current_time: float,
        weapon_type: Optional[WeaponType] = None,
    ) -> Optional[Projectile]:
        if not weapon.can_fire(current_time):
            return None
        if not weapon.fire(current_time):
            return None
        pos = (0.0, 0.0, 0.0)
        cfg = getattr(weapon, "config", None)
        proj = Projectile(
            id=self._next_proj_id,
            owner_id=ship_id,
            weapon_type=weapon_type or weapon.weapon_type,
            position=pos,
            velocity=(cfg.projectile_speed, 0.0, 0.0) if cfg else (0.0, 0.0, 0.0),
            damage=cfg.damage if cfg else 0.0,
            range=cfg.range if cfg else 0.0,
        )
        self._next_proj_id += 1
        self.projectiles.append(proj)
        return proj

    def update(self, dt: float) -> List[int]:
        """Advance projectiles, apply hits. Returns ids of destroyed ships."""
        destroyed: List[int] = []
        for proj in list(self.projectiles):
            proj.update(dt)
            if not proj.active:
                continue
            for sid, defense in list(self.ships.items()):
                if proj.owner_id == sid:
                    continue
                if proj.check_collision((0.0, 0.0, 0.0), 10.0):
                    cfg = getattr(proj, "weapon_type", None)
                    defense.apply_damage(proj.damage)
                    if defense.is_destroyed():
                        destroyed.append(sid)
                    proj.active = False
        self.projectiles = [p for p in self.projectiles if p.active]
        for sid in destroyed:
            self.remove_ship(sid)
        return destroyed
