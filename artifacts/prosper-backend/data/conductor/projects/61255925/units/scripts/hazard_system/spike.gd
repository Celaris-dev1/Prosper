extends Area2D

signal activated
signal deactivated

@export var damage: int = 1
@export var is_active: bool = true

func _ready():
	if is_active:
		emit_signal("activated")
	else:
		emit_signal("deactivated")

func _on_body_entered(body: Node2D):
	if is_active and body.is_in_group("player"):
		body.take_damage(damage)

func set_active(active: bool):
	is_active = active
	if is_active:
		emit_signal("activated")
	else:
		emit_signal("deactivated")