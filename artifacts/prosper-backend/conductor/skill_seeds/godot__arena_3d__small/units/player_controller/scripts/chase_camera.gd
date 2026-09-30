extends Camera3D
# Follows the player from behind and above. Q / R turn it around the player.

const DISTANCE: float = 11.0
const HEIGHT: float = 7.5

var yaw: float = 0.0


func _ready() -> void:
	fov = 62.0
	current = true
	position = Vector3(0, HEIGHT, DISTANCE)


func _process(delta: float) -> void:
	if Input.is_physical_key_pressed(KEY_Q):
		yaw += delta * 2.0
	if Input.is_physical_key_pressed(KEY_R):
		yaw -= delta * 2.0
	var target_node: Node = get_tree().get_first_node_in_group("player")
	var focus: Vector3 = Vector3.ZERO
	if target_node is Node3D:
		focus = (target_node as Node3D).global_position
	var want: Vector3 = focus + Vector3(sin(yaw) * DISTANCE, HEIGHT, cos(yaw) * DISTANCE)
	global_position = global_position.lerp(want, minf(1.0, delta * 6.0))
	look_at(Vector3(focus.x, 1.2, focus.z), Vector3.UP)
