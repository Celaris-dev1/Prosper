extends Area2D

## PlayerCollision.gd - Handles collision detection and boundary checks for the player.
## Prevents out-of-bounds movement and manages collision layers.

signal collision_started(body: Node2D)
signal collision_ended(body: Node2D)
signal out_of_bounds

@export var bounds_rect: Rect2
@export var collision_mask: int = 1
@export var collision_layer: int = 1

func _ready() -> void:
	connect("body_entered", _on_body_entered)
	connect("body_exited", _on_body_exited)
	_process_mode = Node.PROCESS_MODE_ALWAYS

func _process(delta: float) -> void:
	var global_pos: Vector2 = global_position
	if not bounds_rect.has_point(global_pos):
		out_of_bounds.emit()
		# Clamp position to bounds
		global_position = bounds_rect.clamp_point(global_pos)

func _on_body_entered(body: Node2D) -> void:
	if body is Area2D or body is PhysicsBody2D:
		if collision_mask & body.collision_layer:
			collision_started.emit(body)

func _on_body_exited(body: Node2D) -> void:
	if body is Area2D or body is PhysicsBody2D:
		if collision_mask & body.collision_layer:
			collision_ended.emit(body)

func is_position_valid(global_pos: Vector2) -> bool:
	return bounds_rect.has_point(global_pos)