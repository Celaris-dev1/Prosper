from dataclasses import dataclass
from enum import Enum
from .config import WeaponConfig, DEFAULT_WEAPONS

class WeaponType(Enum):
    LASER = "laser"
    KINETIC = "kinetic"
    MISSILE = "missile"

@dataclass
class Weapon:
    weapon_type: WeaponType
    config: WeaponConfig
    last_fire_time: float = 0.0

    def __init__(self, weapon_type: WeaponType, config: WeaponConfig):
        self.weapon_type = weapon_type
        self.config = config
        self.last_fire_time = 0.0

    def can_fire(self, current_time: float) -> bool:
        return (current_time - self.last_fire_time) >= (1.0 / self.config.fire_rate)

    def fire(self, current_time: float) -> bool:
        if self.can_fire(current_time):
            self.last_fire_time = current_time
            return True
        return False

def create_weapon(weapon_type: WeaponType) -> Weapon:
    config = DEFAULT_WEAPONS.get(weapon_type.value)
    if config is None:
        raise ValueError(f"Unknown weapon type: {weapon_type}")
    return Weapon(weapon_type, config)