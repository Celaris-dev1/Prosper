extends Area3D

## Piton: Interactive climbing anchor that can be placed/removed.
## Emits signals for piton state changes and validates placement.

signal piton_placed(position: Vector3)
signal piton_removed
signal piton_placement_failed(reason: String)

@export var max_pitons: int = 3
@export var placement_range: float = 2.0
@export var cooldown: float = 1.0

var is_placed: bool = false
var placed_position: Vector3 = Vector3.INF
var can_place: bool = true
var cooldown_timer: float = 0.0
var current_pitons: int = 0

@onready var player_controller: Node = get_node("/root/PlayerController")

func _ready() -> void:
	connect("body_entered", _on_body_entered)
	visible = false  # Hidden until placed

func _process(delta: float) -> void:
	if not can_place:
		cooldown_timer += delta
		if cooldown_timer >= cooldown:
			can_place = true
			cooldown_timer = 0.0

func _on_body_entered(body: Node3D) -> void:
	if body == player_controller and is_placed:
		_attempt_remove()

func attempt_place(target_position: Vector3) -> void:
	if not can_place:
		piton_placement_failed.emit("Cooldown active")
		return
	if current_pitons >= max_pitons:
		piton_placement_failed.emit("Max pitons reached")
		return
	if target_position.distance_to(player_controller.global_position) > placement_range:
		piton_placement_failed.emit("Out of range")
		return

	# Validate surface normal (optional: add raycast for surface check)
	var space_state: PhysicsDirectSpaceState3D = get_world_3d().direct_space_state
	var ray_origin: Vector3 = player_controller.global_position
	var ray_end: Vector3 = target_position
	var ray_query: PhysicsRayQueryParameters3D = PhysicsRayQueryParameters3D.new()
	ray_query.from = ray_origin
	ray_query.to = ray_end
	ray_query.collision_mask = 1  # Assume ledges are on layer 1

	var result: Dictionary = space_state.intersect_ray(ray_query)
	if not result:
		piton_placement_failed.emit("No valid surface")
		return

	_placed(target_position)

func _placed(position: Vector3) -> void:
	is_placed = true
	placed_position = position
	current_pitons += 1
	can_place = false
	global_position = position
	visible = true
	piton_placed.emit(position)

func _attempt_remove() -> void:
	if not is_placed:
		return

	is_placed = false
	current_pitons = max(0, current_pitons - 1)
	visible = false
	placed_position = Vector3.INF
	piton_removed.emit()

func force_remove() -> void:
	if is_placed:
		_attempt_remove()

func get_placed_position() -> Vector3:
	return placed_position

func is_active() -> bool:
	return is_placed