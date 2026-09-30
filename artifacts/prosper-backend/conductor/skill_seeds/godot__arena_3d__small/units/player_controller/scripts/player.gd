extends CharacterBody3D
class_name ArenaPlayer
# The player: WASD relative to the camera, E jumps, Space or click fires an auto-aimed bolt.

const SPEED: float = 9.0
const JUMP: float = 8.5
const GRAVITY: float = 24.0
const FIRE_COOLDOWN: float = 0.22
const BOLT_SPEED: float = 38.0

var vy: float = 0.0
var cool: float = 0.0
var hurt_t: float = 0.0
var health: int = 100
var active: bool = false
var facing: float = 0.0
var bolts: Array = []
var _bolt_mesh: SphereMesh
var _bolt_mat: StandardMaterial3D


func _ready() -> void:
	add_to_group("player")
	var body := MeshInstance3D.new()
	var cap := CapsuleMesh.new()
	cap.radius = 0.55
	cap.height = 1.9
	body.mesh = cap
	var mat := StandardMaterial3D.new()
	mat.albedo_color = Color(0.21, 0.88, 1.0)
	mat.emission_enabled = true
	mat.emission = Color(0.04, 0.42, 0.53)
	mat.metallic = 0.5
	mat.roughness = 0.3
	body.material_override = mat
	body.position = Vector3(0, 1.0, 0)
	add_child(body)
	var visor := MeshInstance3D.new()
	var vb := BoxMesh.new()
	vb.size = Vector3(0.7, 0.22, 0.3)
	visor.mesh = vb
	var vm := StandardMaterial3D.new()
	vm.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	visor.material_override = vm
	visor.position = Vector3(0, 1.45, 0.45)
	add_child(visor)
	_bolt_mesh = SphereMesh.new()
	_bolt_mesh.radius = 0.22
	_bolt_mesh.height = 0.44
	_bolt_mat = StandardMaterial3D.new()
	_bolt_mat.albedo_color = Color(1.0, 0.95, 0.48)
	_bolt_mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	visible = false
	Events.start_requested.connect(_on_start)


func _on_start() -> void:
	position = Vector3(0, 0, 8)
	vy = 0.0
	health = 100
	cool = 0.0
	hurt_t = 0.0
	active = true
	visible = true
	for b in bolts:
		if is_instance_valid(b["node"]):
			(b["node"] as Node).queue_free()
	bolts.clear()
	Events.set_health(health)


func hurt(n: int) -> void:
	if not active or hurt_t > 0.0:
		return
	health = maxi(0, health - n)
	hurt_t = 0.6
	Events.set_health(health)
	if health <= 0:
		active = false
		Events.player_died.emit(Events.score, Events.wave)


func _physics_process(delta: float) -> void:
	_move_bolts(delta)
	if not active:
		return
	var ix: float = 0.0
	var iz: float = 0.0
	if Input.is_physical_key_pressed(KEY_D) or Input.is_physical_key_pressed(KEY_RIGHT):
		ix += 1.0
	if Input.is_physical_key_pressed(KEY_A) or Input.is_physical_key_pressed(KEY_LEFT):
		ix -= 1.0
	if Input.is_physical_key_pressed(KEY_S) or Input.is_physical_key_pressed(KEY_DOWN):
		iz += 1.0
	if Input.is_physical_key_pressed(KEY_W) or Input.is_physical_key_pressed(KEY_UP):
		iz -= 1.0
	var cam: Camera3D = get_viewport().get_camera_3d()
	var yaw: float = cam.global_rotation.y if cam != null else 0.0
	var dir: Vector3 = Vector3(ix, 0.0, iz)
	if dir.length() > 0.0:
		dir = dir.normalized().rotated(Vector3.UP, yaw)
		position += dir * SPEED * delta
		facing = atan2(dir.x, dir.z)
	rotation.y = lerp_angle(rotation.y, facing, minf(1.0, delta * 14.0))
	if Input.is_physical_key_pressed(KEY_E) and position.y <= 0.001:
		vy = JUMP
	vy -= GRAVITY * delta
	position.y = maxf(0.0, position.y + vy * delta)
	if position.y == 0.0 and vy < 0.0:
		vy = 0.0
	position = Arena.resolve(position, 0.6)
	cool -= delta
	hurt_t -= delta
	if (Input.is_physical_key_pressed(KEY_SPACE) or Input.is_mouse_button_pressed(MOUSE_BUTTON_LEFT)) and cool <= 0.0:
		_fire()
		cool = FIRE_COOLDOWN


func _fire() -> void:
	var dir: Vector3 = Vector3(sin(rotation.y), 0.0, cos(rotation.y))
	var best: Node3D = null
	var best_d: float = 40.0
	for e in get_tree().get_nodes_in_group("enemy"):
		var d: float = (e as Node3D).global_position.distance_to(global_position)
		if d < best_d:
			best_d = d
			best = e as Node3D
	if best != null:
		dir = best.global_position - global_position
		dir.y = 0.0
		dir = dir.normalized()
		facing = atan2(dir.x, dir.z)
	var bolt := MeshInstance3D.new()
	bolt.mesh = _bolt_mesh
	bolt.material_override = _bolt_mat
	bolt.add_to_group("bolt")
	get_tree().current_scene.add_child(bolt)
	bolt.global_position = global_position + Vector3(0, 1.2, 0) + dir * 0.9
	bolts.append({"node": bolt, "dir": dir, "life": 1.4})


func _move_bolts(delta: float) -> void:
	for i in range(bolts.size() - 1, -1, -1):
		var b: Dictionary = bolts[i]
		var n: Node3D = b["node"] as Node3D
		if not is_instance_valid(n):
			bolts.remove_at(i)
			continue
		n.global_position += (b["dir"] as Vector3) * BOLT_SPEED * delta
		b["life"] = (b["life"] as float) - delta
		if (b["life"] as float) <= 0.0 or absf(n.global_position.x) > 31.0 or absf(n.global_position.z) > 31.0:
			n.queue_free()
			bolts.remove_at(i)
