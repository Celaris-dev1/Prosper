extends CanvasLayer

@onready var container = $Container
@onready var hp_bar = $Container/HP/Fill
@onready var shield_bar = $Container/Shield/Fill
@onready var energy_bar = $Container/Energy/Fill

var config: ConfigResource

func _ready():
	config = preload("res://addons/celaris_starborne/resources/Config.tres")

func update_bars(hp_val: float, max_hp: float, shield_val: float, max_shield: float, energy_val: float, max_energy: float):
	hp_bar.size.x = clamp(hp_val / max_hp, 0, 1)
	shield_bar.size.x = clamp(shield_val / max_shield, 0, 1)
	energy_bar.size.x = clamp(energy_val / max_energy, 0, 1)