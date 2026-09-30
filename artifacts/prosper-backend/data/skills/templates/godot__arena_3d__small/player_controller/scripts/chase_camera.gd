extends Camera3D
# Follows the player from behind and above. Q / R turn it around the player. Hits and kills shake it.

const DISTANCE: float = 11.0
const HEIGHT: float = 6.6

var yaw: float = 0.0
var shake: float = 0.0
var _menu_orbit: bool = true


func _ready() -> void:
	fov = 52.0
	current = true
	position = Vector3(0, HEIGHT + 4.0, DISTANCE)
	Events.shake_requested.connect(func(a: float) -> void: shake = minf(1.2, shake + a))
	Events.start_requested.connect(func() -> void:
		_menu_orbit = false
		yaw = 0.0)
	Events.player_died.connect(func(_s: int, _w: int) -> void: _menu_orbit = true)
	Events.arena_cleared.connect(func(_s: int, _w: int) -> void: _menu_orbit = true)


func _process(delta: float) -> void:
	var focus: Vector3 = Vector3(0, 1.0, 0)
	var height: float = HEIGHT + 4.0
	if _menu_orbit:
		yaw += delta * 0.12          # the menu orbits the arena
	else:
		if Input.is_physical_key_pressed(KEY_Q):
			yaw += delta * 2.0
		if Input.is_physical_key_pressed(KEY_R):
			yaw -= delta * 2.0
		var target_node: Node = get_tree().get_first_node_in_group("player")
		if target_node is Node3D:
			focus = (target_node as Node3D).global_position
		height = HEIGHT
	var want: Vector3 = focus + Vector3(sin(yaw) * DISTANCE, height, cos(yaw) * DISTANCE)
	global_position = global_position.lerp(want, minf(1.0, delta * 6.0))
	look_at(Vector3(focus.x, 1.4, focus.z), Vector3.UP)
	shake = maxf(0.0, shake - delta * 2.6)
	h_offset = randf_range(-1.0, 1.0) * shake * 0.35
	v_offset = randf_range(-1.0, 1.0) * shake * 0.35
