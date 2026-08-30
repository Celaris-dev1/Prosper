extends Control

# Health Bar - Visual representation of player health

signal health_updated(new_health: int)

@export var current_health: int = 100:
    set(value):
        current_health = clamp(value, 0, max_health)
        update_health_bar()
        emit_signal("health_updated", current_health)

@export var max_health: int = 100:
    set(value):
        max_health = max(value, 1)
        update_health_bar()

@onready var health_bar: TextureProgressBar = $HealthBar

func _ready():
    if not health_bar:
        push_error("HealthBar TextureProgressBar not found")
        return
    update_health_bar()

func update_health_bar():
    if health_bar:
        health_bar.value = current_health
        health_bar.max_value = max_health