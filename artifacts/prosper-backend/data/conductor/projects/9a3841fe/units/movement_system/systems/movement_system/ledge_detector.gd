extends Node

## LedgeDetector: Raycast-based ledge detection for climbing mechanics.
## Emits signals when ledges are detected/undetected and validates grab angles.

signal ledge_detected(ledge_position: Vector3, normal: Vector3, distance: float)
signal ledge_undetected
signal invalid_grab_angle(angle: float)

@export var ray_length: float = 2.0
@export var max_grab_angle_deg: float = 45.0
@export var ray_origin_offset: Vector3 = Vector3(0.0, 0.0, -0.5)
@export var detection_layers: int = 1  # Collision layer mask for ledges

var ray_query: PhysicsRayQueryParameters3D = PhysicsRayQueryParameters3D.new()
var space_state: PhysicsDirectSpaceState3D
var last_ledge_position: Vector3 = Vector3.INF
var last_normal: Vector3 = Vector3.INF

func _ready() -> void:
	space_state = get_world_3d().direct_space_state
	_configure_ray_query()

func _configure_ray_query() -> void:
	ray_query.collide_with_areas = false
	ray_query.collide_with_bodies = true
	ray_query.collision_mask = detection_layers
	ray_query.exclude = [get_parent()]  # Exclude parent to avoid self-collision

func detect_ledge(from: Vector3, direction: Vector3) -> void:
	ray_query.from = from + ray_origin_offset
	ray_query.to = from + direction * ray_length
	ray_query.direction = direction

	var result: Dictionary = space_state.intersect_ray(ray_query)
	if result:
		_process_ledge_hit(result)
	else:
		_emit_ledge_undetected()

func _process_ledge_hit(result: Dictionary) -> void:
	var normal: Vector3 = result.get("normal", Vector3.UP)
	var position: Vector3 = result.get("position", Vector3.ZERO)
	var angle: float = rad_to_deg(normal.angle_to(Vector3.UP))

	if angle > max_grab_angle_deg:
		invalid_grab_angle.emit(angle)
		return

	if position != last_ledge_position or normal != last_normal:
		last_ledge_position = position
		last_normal = normal
		ledge_detected.emit(position, normal, result.get("distance", 0.0))

func _emit_ledge_undetected() -> void:
	if last_ledge_position != Vector3.INF:
		last_ledge_position = Vector3.INF
		last_normal = Vector3.INF
		ledge_undetected.emit()

func reset() -> void:
	last_ledge_position = Vector3.INF
	last_normal = Vector3.INF