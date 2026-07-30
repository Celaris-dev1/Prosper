class_name ShipStats extends Resource

@export_group("General")
@export var ship_name: String = "Frigate"
@export var ship_class: String = "Frigate"
@export var base_health: int = 100
@export var base_speed: float = 300.0
@export var boost_multiplier: float = 2.0

@export_group("Weapons")
@export var weapon_damage: int = 10
@export var fire_rate: float = 0.5
@export var projectile_count: int = 1

@export_group("Progression")
@export var upgrade_cost_base: int = 100
@export var cost_multiplier: float = 1.5

func get_max_health() -> int:
	return base_health

func get_movement_speed() -> float:
	return base_speed

func get_boost_speed() -> float:
	return base_speed * boost_multiplier

func get_weapon_stats() -> Dictionary:
	return {
		"damage": weapon_damage,
		"rate": fire_rate,
		"count": projectile_count
	}