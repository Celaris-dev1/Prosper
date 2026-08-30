extends Area2D

class_name Hitbox

## Generic hitbox component for entities (player, enemies, projectiles).
## Emits signals on collision and handles layer/mask configuration.

signal hit(entity: Node2D, damage_info: Dictionary)
signal overlap_started(entity: Node2D)
signal overlap_ended(entity: Node2D)

@export var damage: int = 1
@export var damage_type: CollisionConstants.DamageType = CollisionConstants.DamageType.ENVIRONMENT
@export var is_trigger: bool = false
@export var collision_layer: int = 0
@export var collision_mask: int = 0

var owner: Node2D
var _active: bool = true

func _ready() -> void:
	if owner == null:
		owner = get_parent()
	_update_collision_layers()

func _update_collision_layers() -> void:
	collision_layer = collision_layer
	collision_mask = collision_mask
	monitoring = _active
	monitorable = _active

func set_active(active: bool) -> void:
	_active = active
	monitoring = active
	monitorable = active

func _on_body_entered(body: Node2D) -> void:
	if not _active:
		return
	if body is Hitbox:
		body = body.owner
	emit_signal("overlap_started", body)
	_handle_collision(body)

func _on_body_exited(body: Node2D) -> void:
	if not _active:
		return
	if body is Hitbox:
		body = body.owner
	emit_signal("overlap_ended", body)

func _handle_collision(entity: Node2D) -> void:
	if entity == owner:
		return
	if not _should_collide_with(entity):
		return

	var damage_info: Dictionary = {
		"damage": damage,
		"damage_type": damage_type,
		"source": owner,
		"hitbox": self
	}
	emit_signal("hit", entity, damage_info)
	emit_signal("overlap_started", entity)

func _should_collide_with(entity: Node2D) -> bool:
	if entity is Hitbox:
		return false
	if entity is not Node2D:
		return false
	return true

func _enter_tree() -> void:
	await owner.ready
	_update_collision_layers()

func _exit_tree() -> void:
	pass