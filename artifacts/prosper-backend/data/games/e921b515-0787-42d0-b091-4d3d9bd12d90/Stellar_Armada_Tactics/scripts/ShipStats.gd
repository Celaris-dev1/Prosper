class_name ShipStats
extends Resource

@export_group("Attributes")
@export var ship_name: String = "Frigate"
@export var max_health: float = 100.0
@export var speed: float = 200.0
@export var turn_speed: float = 3.0
@export var rotation_sensitivity: float = 0.1

@export_group("Combat")
@export var base_damage_multiplier: float = 1.0
@export var reload_time: float = 1.0

@export_group("Progression")
@export var xp_reward_base: int = 10
@export var cost_unlock: int = 0